"""DB 접근 함수 패키지.

기능별 모듈에서 직접 import한다: `from database.posts import get_post`, `from database.schema import init_db`.
여기서 이름을 다시 내보내지 않는다. 그러면 `database.xxx` 하나를 import할 때 모든 모듈이 같이 불려 오고,
`database.DB_PATH`처럼 바꿔도 실제 연결에 반영되지 않는 복사본이 생기기 때문이다.
"""
