from flask import Flask, jsonify
from sqlalchemy import text
from .routes.admin import admin_bp
from .config import Config
from .extensions import db, migrate, login_manager, csrf
from .models import User
from .routes.auth import auth_bp
from .routes.products import products_bp
from .routes.categories import categories_bp
from .routes.inventory import inventory_bp
from .routes.orders import orders_bp
def create_app():

    app = Flask(__name__)

    app.config.from_object(Config)

    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    csrf.init_app(app)

    @login_manager.user_loader
    def load_user(user_id):
        try:
            return db.session.get(User, int(user_id))
        except (ValueError, TypeError):
            return None

    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(products_bp)
    app.register_blueprint(categories_bp)
    app.register_blueprint(inventory_bp)
    app.register_blueprint(orders_bp)
    @app.route("/health")
    def health():
        try:
            db.session.execute(text("SELECT 1"))

            return jsonify({
                "status": "healthy",
                "database": "connected",
                "application": "CloudOps Inventory"
            }), 200

        except Exception:
            app.logger.exception("Database health check failed")

            return jsonify({
                "status": "unhealthy",
                "database": "disconnected"
            }), 503

    return app