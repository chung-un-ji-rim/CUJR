"""앱 설정값 (관리자 설정)"""
from database.core import get_db


def get_setting(key, default):
    with get_db() as conn:
        row = conn.execute("SELECT value FROM app_settings WHERE key = ?", (key,)).fetchone()
    return row["value"] if row else default


def set_app_setting(key, value):
    with get_db() as conn:
        conn.execute("INSERT INTO app_settings(key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value", (key, str(value)))


def get_recognition_threshold():
    with get_db() as conn:
        row = conn.execute("SELECT value FROM app_settings WHERE key = 'recognition_threshold'").fetchone()
    return float(row["value"]) if row else 0.5
