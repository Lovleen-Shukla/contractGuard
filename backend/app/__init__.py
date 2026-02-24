"""
ContractGuard Flask Application Factory.

Design decisions:
- App factory pattern for testability (no global app instance)
- All extensions initialized here, passed to services as parameters
- Middleware registered last so it wraps all routes
"""

import os
from flask import Flask
from flask_cors import CORS
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


def create_app(config_overrides: dict = None) -> Flask:
    app = Flask(__name__)

    # --- Configuration ---
    app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get(
        "DATABASE_URL", "sqlite:///contractguard.db"
    )
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    app.config["OPENAPI_SPEC_PATH"] = os.path.join(
        os.path.dirname(__file__), "..", "openapi.yaml"
    )
    # Routes prefixed with /api/cg/ are ContractGuard internals — skip validation
    app.config["CG_SKIP_PREFIXES"] = ["/api/cg/"]

    if config_overrides:
        app.config.update(config_overrides)

    # --- Extensions ---
    db.init_app(app)
    CORS(app, resources={r"/api/*": {"origins": "*"}})

    # --- Database setup ---
    with app.app_context():
        from app.models.db_models import RequestLog, DriftEvent, AlertRule, AlertTrigger  # noqa
        db.create_all()

    # --- Routes ---
    from app.routes.sample_api import sample_bp
    from app.routes.contractguard_api import cg_bp

    app.register_blueprint(sample_bp)
    app.register_blueprint(cg_bp)

    # --- Middleware (registered last — wraps all routes) ---
    from app.middleware.validator import ResponseValidatorMiddleware
    app.wsgi_app = ResponseValidatorMiddleware(app.wsgi_app, app)

    return app
