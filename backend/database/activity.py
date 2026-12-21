"""활동 기록 (잔디)"""
import json
from datetime import date

from database.core import get_db, local_date, local_today
from database.evaluations import is_post_recognized


def get_activity(user_hash):
    with get_db() as conn:
        posts = conn.execute("SELECT id, created_at, topic, topics FROM posts WHERE author_hash = ? AND is_temporary = 0 ORDER BY created_at", (user_hash,)).fetchall()
        responses = conn.execute("""
            SELECT a.created_at, a.recognized, p.topic, p.topics
            FROM appendages a JOIN posts p ON p.id = a.post_id
            WHERE a.author_hash = ? AND a.recognized = 1
            ORDER BY a.created_at
        """, (user_hash,)).fetchall()
    days = {}
    for row in posts:
        if not is_post_recognized(row["id"]):
            continue
        day = local_date(row["created_at"])
        days.setdefault(day, {"journals": 0, "responses": 0, "topics": set()})
        days[day]["journals"] += 1
        days[day]["topics"].update(json.loads(row["topics"] or "[]") or [row["topic"]])
    for row in responses:
        day = local_date(row["created_at"])
        days.setdefault(day, {"journals": 0, "responses": 0, "topics": set()})
        days[day]["responses"] += 1
        days[day]["topics"].update(json.loads(row["topics"] or "[]") or [row["topic"]])
    weeks = {}
    for day, value in days.items():
        week = date.fromisoformat(day).isocalendar()[:2]
        weeks.setdefault(week, {"journals": 0, "responses": 0, "topics": set()})
        weeks[week]["journals"] += value["journals"]
        weeks[week]["responses"] += value["responses"]
        weeks[week]["topics"].update(value["topics"])
    result = []
    for day, value in sorted(days.items()):
        week = date.fromisoformat(day).isocalendar()[:2]
        summary = weeks[week]
        week_status = "pending"
        if week < local_today().isocalendar()[:2]:
            week_status = "complete" if summary["journals"] >= 3 and summary["responses"] >= 7 and len(summary["topics"]) >= 3 else "incomplete"
        result.append({"date": day, "journals": value["journals"], "responses": value["responses"], "topics": sorted(value["topics"]), "week_status": week_status})
    return result
