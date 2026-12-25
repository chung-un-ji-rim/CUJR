"""게시글과 태그"""
import json
import re

from database.core import now, get_db
from database.profile_images import profile_image_sql
from database.recognition import in_window_sql, is_recognition_open, is_recognized, is_response_open

# 목록은 본문을 두 줄 미리보기로만 쓰므로 앞부분만 보낸다 (서식 기호와 이미지 태그가 빠질 것을 감안한 여유)
LIST_CONTENT_LENGTH = 500


def create_post(title, content, topic, source_info, tags, author_hash, is_notice=False, sensitive_types=None, topics=None, post_type=""):
    timestamp = now()

    with get_db() as conn:
        draft = conn.execute("""
            SELECT id FROM posts WHERE author_hash = ? AND is_temporary = 1
        """, (author_hash,)).fetchone()

        if draft:
            # 임시저장 행을 정식 게시로 전환: created_at도 게시 시각으로 확정
            post_id = draft["id"]
            conn.execute("""
                UPDATE posts
                SET title = ?, content = ?, topic = ?, source_info = ?, created_at = ?, updated_at = ?,
                    is_notice = ?, sensitive_types = ?, topics = ?, post_type = ?, is_temporary = 0
                WHERE id = ?
            """, (title, content, topic, source_info, timestamp, timestamp, is_notice,
                   json.dumps(sensitive_types or []), json.dumps(topics or [topic]), post_type, post_id))
        else:
            cursor = conn.execute("""
                INSERT INTO posts
                (title, content, topic, source_info, created_at, updated_at, author_hash, is_notice, sensitive_types, topics, post_type)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (title, content, topic, source_info, timestamp, timestamp, author_hash, is_notice,
                   json.dumps(sensitive_types or []), json.dumps(topics or [topic]), post_type))
            post_id = cursor.lastrowid

        conn.execute("DELETE FROM post_tags WHERE post_id = ?", (post_id,))
        normalized_tags = list(dict.fromkeys(tag.strip().lower() for tag in tags if tag and tag.strip()))[:10]

        for tag in normalized_tags:
            conn.execute("INSERT OR IGNORE INTO tags (name, created_at) VALUES (?, ?)", (tag, now()))
            row = conn.execute("SELECT id FROM tags WHERE name = ?", (tag,)).fetchone()
            if row:
                conn.execute("INSERT OR IGNORE INTO post_tags (post_id, tag_id) VALUES (?, ?)", (post_id, row["id"]))

        return post_id


def replace_post_tags(post_id, tags):
    tags = list(dict.fromkeys(tag.strip().lower() for tag in tags if tag and tag.strip()))[:10]

    with get_db() as conn:
        conn.execute("DELETE FROM post_tags WHERE post_id = ?", (post_id,))

        for tag in tags:
            conn.execute("INSERT OR IGNORE INTO tags (name, created_at) VALUES (?, ?)", (tag, now()))
            row = conn.execute("SELECT id FROM tags WHERE name = ?", (tag,)).fetchone()
            if row:
                conn.execute("INSERT OR IGNORE INTO post_tags (post_id, tag_id) VALUES (?, ?)", (post_id, row["id"]))


def get_post_tags(post_id):
    with get_db() as conn:
        rows = conn.execute("""
            SELECT t.name
            FROM post_tags pt
            JOIN tags t ON t.id = pt.tag_id
            WHERE pt.post_id = ?
            ORDER BY pt.tag_id
        """, (post_id,)).fetchall()
    return [row["name"] for row in rows]


def _decode_post(post, tags):
    post["tags"] = tags
    for field in ("sensitive_types", "topics"):
        try: post[field] = json.loads(post.get(field) or "[]")
        except (TypeError, json.JSONDecodeError): post[field] = []
    post["journal_recognized"] = is_recognized(post["unrecognized_count"], post.pop("window_read_count"))
    post["recognition_open"] = is_recognition_open(post["created_at"])
    post["response_open"] = is_response_open(post["created_at"])
    return post


# 검색할 때 본문에서 뺄 것: 이미지, 링크 주소, HTML 태그 (화면에 글자로 보이지 않는 부분)
_IMAGE = re.compile(r"!\[[^\[\]]*\]\([^()]*\)")
_LINK = re.compile(r"\[([^\[\]]*)\]\([^()]*\)")
_HTML_TAG = re.compile(r"</?[A-Za-z][^<>]*>")

SEARCH_FIELDS = {
    "title": "p.title LIKE ? ESCAPE '\\'",
    "tag": """EXISTS (SELECT 1 FROM post_tags st JOIN tags t ON t.id = st.tag_id
              WHERE st.post_id = p.id AND t.name LIKE ? ESCAPE '\\')""",
    # 화면에 보이는 이름으로 찾는다. 공지는 쓴 사람 대신 '공지'로 보인다
    "author": """CASE WHEN p.is_notice = 1 THEN '공지' ELSE (
                SELECT COALESCE(NULLIF(su.name, ''), substr(su.email, 1, instr(su.email, '@') - 1))
                FROM users su WHERE su.user_hash = p.author_hash) END LIKE ? ESCAPE '\\'""",
    "content": "searchable_text(p.content) LIKE ? ESCAPE '\\'",
}


def _searchable_text(content):
    return _HTML_TAG.sub("", _LINK.sub(r"\1", _IMAGE.sub("", content or "")))


def _search_conditions(search, field):
    """띄어쓴 낱말이 모두 들어 있는 글을 찾는 (조건 목록, 값 목록). #낱말은 이름이 똑같은 태그만 찾는다."""
    where, params = [], []
    for word in search.split():
        exact_tag = word.startswith("#") and len(word) > 1
        if exact_tag:
            word = word[1:]
        pattern = re.sub(r"([\\%_])", r"\\\1", word)
        if exact_tag:
            conditions = [SEARCH_FIELDS["tag"]]
        else:
            pattern = f"%{pattern}%"
            conditions = [SEARCH_FIELDS[field]] if field else list(SEARCH_FIELDS.values())
        where.append(f"({' OR '.join(conditions)})")
        params += [pattern] * len(conditions)
    return where, params


def find_post_rows(limit, offset, viewer_hash, hidden_types=(), topic=None, day=None, author_hash=None, search="", search_field=None,
                   columns="p.id", join="", join_params=(), order="p.created_at DESC, p.id DESC"):
    """조건에 맞는 글의 한 페이지와 전체 개수를 돌려준다: (rows, total_count)

    거르기와 자르기를 DB에서 끝내서, 글이 늘어도 화면에 보일 글만 읽는다.
    columns·join·order는 코드에 적은 SQL만 넣고 사용자 입력은 넣지 말 것.
    """
    where = ["p.is_temporary = 0", "EXISTS (SELECT 1 FROM users u WHERE u.user_hash = p.author_hash)"]
    params = list(join_params)
    if hidden_types:  # 회원이 숨긴 민감 유형. 본인 글은 숨기지 않는다
        where.append(f"""(p.author_hash = ? OR NOT EXISTS (
            SELECT 1 FROM json_each(CASE WHEN json_valid(p.sensitive_types) THEN p.sensitive_types ELSE '[]' END)
            WHERE value IN ({", ".join("?" * len(hidden_types))})
        ))""")
        params += [viewer_hash, *hidden_types]
    if author_hash:
        where.append("p.author_hash = ?")
        params.append(author_hash)
    if topic:
        where.append("p.topic = ?")
        params.append(topic)
    if day:  # 한국 날짜 (core.local_date와 같은 기준)
        where.append("date(p.created_at, '+9 hours') = ?")
        params.append(day)
    if search:
        search_where, search_params = _search_conditions(search, search_field)
        where += search_where
        params += search_params
    source = f"FROM posts p {join} WHERE {' AND '.join(where)}"

    with get_db() as conn:
        if search:
            conn.create_function("searchable_text", 1, _searchable_text, deterministic=True)
        total_count = conn.execute(f"SELECT COUNT(*) {source}", params).fetchone()[0]
        rows = conn.execute(
            f"SELECT {columns} {source} ORDER BY {order} LIMIT ? OFFSET ?", (*params, limit, offset)
        ).fetchall()
    return rows, total_count


def get_post_summaries(post_ids):
    """목록에 보여줄 글 정보를 {글 번호: 글}로 돌려준다. 본문은 앞부분만 담는다."""
    post_ids = list(dict.fromkeys(post_ids))
    if not post_ids:
        return {}
    marks = ", ".join("?" * len(post_ids))

    with get_db() as conn:
        rows = conn.execute(f"""
            SELECT p.id, p.title, substr(p.content, 1, {LIST_CONTENT_LENGTH}) AS content, p.topic, p.source_info,
                   p.report_blocked, p.is_notice, p.sensitive_types, p.topics, p.post_type,
                   p.created_at, p.updated_at, p.author_hash, u.email AS author_email,
                   CASE WHEN p.is_notice = 1 THEN '공지' ELSE u.name END AS author_name,
                   {profile_image_sql("u")} AS author_image,
                   (SELECT COUNT(*) FROM comments c WHERE c.post_id = p.id) AS comment_count,
                   (SELECT COUNT(*) FROM post_reads pr WHERE pr.post_id = p.id) AS read_count,
                   (SELECT COUNT(*) FROM post_reads wr WHERE wr.post_id = p.id AND {in_window_sql("wr", "p")}) AS window_read_count,
                   (SELECT COUNT(*) FROM recommendations ur WHERE ur.post_id = p.id AND {in_window_sql("ur", "p")}) AS unrecognized_count,
                   (SELECT COUNT(*) FROM ratings r WHERE r.post_id = p.id) AS rating_count,
                   (SELECT COALESCE(AVG(r.score) / 2.0, 0) FROM ratings r WHERE r.post_id = p.id) AS rating_average,
                   (SELECT COUNT(*) FROM recommendations rc WHERE rc.post_id = p.id) AS recommendation_count
            FROM posts p
            JOIN users u ON u.user_hash = p.author_hash
            WHERE p.id IN ({marks}) AND p.is_temporary = 0
        """, post_ids).fetchall()
        tag_rows = conn.execute(f"""
            SELECT pt.post_id, t.name
            FROM post_tags pt
            JOIN tags t ON t.id = pt.tag_id
            WHERE pt.post_id IN ({marks})
            ORDER BY pt.tag_id
        """, post_ids).fetchall()

    tags = {}
    for row in tag_rows:
        tags.setdefault(row["post_id"], []).append(row["name"])
    return {row["id"]: _decode_post(dict(row), tags.get(row["id"], [])) for row in rows}


def find_posts(limit, offset, viewer_hash, **filters):
    """글 목록 한 페이지: (posts, total_count). 조건은 find_post_rows 참고."""
    rows, total_count = find_post_rows(limit, offset, viewer_hash, **filters)
    posts = get_post_summaries(row["id"] for row in rows)
    return [posts[row["id"]] for row in rows if row["id"] in posts], total_count


def get_post(post_id):
    with get_db() as conn:
        row = conn.execute(f"""
            SELECT p.id, p.title, p.content, p.topic, p.source_info,
                   p.report_count, p.report_blocked, p.is_notice, p.sensitive_types, p.topics, p.post_type,
                   p.created_at, p.updated_at, p.author_hash,
                   u.email AS author_email,
                   CASE WHEN p.is_notice = 1 THEN '공지' ELSE u.name END AS author_name,
                   {profile_image_sql("u")} AS author_image,
                   (SELECT COUNT(*) FROM post_reads pr WHERE pr.post_id = p.id) AS read_count,
                   (SELECT COUNT(*) FROM post_reads wr WHERE wr.post_id = p.id AND {in_window_sql("wr", "p")}) AS window_read_count,
                   (SELECT COUNT(*) FROM recommendations ur WHERE ur.post_id = p.id AND {in_window_sql("ur", "p")}) AS unrecognized_count,
                   (SELECT COUNT(*) FROM ratings r WHERE r.post_id = p.id) AS rating_count,
                   (SELECT COALESCE(AVG(r.score) / 2.0, 0) FROM ratings r WHERE r.post_id = p.id) AS rating_average,
                   (SELECT COUNT(*) FROM recommendations rc WHERE rc.post_id = p.id) AS recommendation_count
            FROM posts p
            JOIN users u ON u.user_hash = p.author_hash
            WHERE p.id = ? AND p.is_temporary = 0
        """, (post_id,)).fetchone()

    if not row:
        return None

    post = dict(row)
    _decode_post(post, get_post_tags(post_id))
    return post


def update_post(post_id, title, content, topic, source_info, tags, is_notice=False, sensitive_types=None, topics=None, post_type=""):
    with get_db() as conn:
        cursor = conn.execute("""
            UPDATE posts
            SET title = ?, content = ?, topic = ?, source_info = ?, updated_at = ?, is_notice = ?, sensitive_types = ?, topics = ?,
                post_type = ?
            WHERE id = ?
        """, (title, content, topic, source_info, now(), is_notice, json.dumps(sensitive_types or []), json.dumps(topics or [topic]),
              post_type, post_id))

        conn.execute("DELETE FROM post_tags WHERE post_id = ?", (post_id,))
        normalized_tags = list(dict.fromkeys(tag.strip().lower() for tag in tags if tag and tag.strip()))[:10]

        for tag in normalized_tags:
            conn.execute("INSERT OR IGNORE INTO tags (name, created_at) VALUES (?, ?)", (tag, now()))
            row = conn.execute("SELECT id FROM tags WHERE name = ?", (tag,)).fetchone()
            if row:
                conn.execute("INSERT OR IGNORE INTO post_tags (post_id, tag_id) VALUES (?, ?)", (post_id, row["id"]))

    return cursor.rowcount > 0


def delete_post(post_id):
    with get_db() as conn:
        cursor = conn.execute("DELETE FROM posts WHERE id = ?", (post_id,))

    return cursor.rowcount > 0
