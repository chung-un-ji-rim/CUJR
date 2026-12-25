"""일지 인정과 리스폰스 작성 기간 규칙 (기능 명세서 1.1, 1.2). 기준을 바꿀 때는 이 파일만 고치면 된다.

미인정 = 글 작성 후 1주 동안 미인정을 누른 회원이 3명 이상이고, 읽은 회원의 30% 이상.
1주가 지나면 더 집계하지 않고 버튼도 막아서 그때의 판정이 그대로 유지된다.
"""
from datetime import datetime, timedelta, timezone

MIN_UNRECOGNIZED = 3
UNRECOGNIZED_PERCENT = 30
WINDOW_DAYS = 7
# 글 작성 후 이 기간이 지나면 리스폰스를 새로 쓸 수 없다
RESPONSE_WINDOW_DAYS = 7


def in_window_sql(row, post):
    """row(별칭)가 글 작성 후 1주 안에 생겼는지 확인하는 SQL 조건. 별칭만 넣고 사용자 입력은 넣지 말 것."""
    return f"julianday({row}.created_at) < julianday({post}.created_at) + {WINDOW_DAYS}"


def _is_within(post_created_at, days):
    created = datetime.fromisoformat(post_created_at)
    if created.tzinfo is None:
        created = created.replace(tzinfo=timezone.utc)
    return datetime.now(timezone.utc) < created + timedelta(days=days)


def is_recognition_open(post_created_at):
    """아직 미인정을 누르거나 취소할 수 있는 기간인지"""
    return _is_within(post_created_at, WINDOW_DAYS)


def is_response_open(post_created_at):
    """아직 리스폰스를 새로 쓸 수 있는 기간인지"""
    return _is_within(post_created_at, RESPONSE_WINDOW_DAYS)


def is_recognized(unrecognized_count, read_count):
    """집계 기간 안의 수를 넣는다. 소수 오차가 없도록 정수로 비교한다."""
    return unrecognized_count < MIN_UNRECOGNIZED or unrecognized_count * 100 < read_count * UNRECOGNIZED_PERCENT
