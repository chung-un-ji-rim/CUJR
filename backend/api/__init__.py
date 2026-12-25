"""기능별 API 블루프린트. app.py에서 register_api(app)로 한 번에 등록한다."""
from api.auth import auth_bp
from api.account import account_bp
from api.admin import admin_bp
from api.posts import posts_bp
from api.drafts import drafts_bp
from api.comments import comments_bp
from api.evaluations import evaluations_bp
from api.bookmarks import bookmarks_bp
from api.appendages import appendages_bp
from api.reports import reports_bp
from api.curator import curator_bp
from api.images import images_bp
from api.profiles import profiles_bp
from api.inventory import inventory_bp

BLUEPRINTS = (
    auth_bp,
    account_bp,
    admin_bp,
    posts_bp,
    drafts_bp,
    comments_bp,
    evaluations_bp,
    bookmarks_bp,
    appendages_bp,
    reports_bp,
    curator_bp,
    images_bp,
    profiles_bp,
    inventory_bp,
)


def register_api(app):
    for blueprint in BLUEPRINTS:
        app.register_blueprint(blueprint)
