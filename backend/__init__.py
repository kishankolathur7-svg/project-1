
"""
Foodie's Restaurant Website
Backend Application Initialization
"""

import os
from flask import Flask, jsonify, send_from_directory
from flask_cors import CORS
from sqlalchemy import text

from backend.config import Config
from database.database import engine, init_db


def create_app():

    app = Flask(__name__)

    app.config.from_object(Config)
    app.json.sort_keys = False
    init_db(app)

    project_root = os.path.abspath(
        os.path.join(os.path.dirname(__file__), "..")
    )

    # Configure CORS
    CORS(
        app,
        resources={
            r"/api/*": {
                "origins": [
                    "http://localhost:5000",
                    "http://127.0.0.1:5000",
                    "http://localhost:5500",
                    "http://127.0.0.1:5500",
                    "http://localhost:5501",
                    "http://127.0.0.1:5501"
                ],
                "methods": [
                    "GET", "POST", "PUT", "PATCH",
                    "DELETE", "OPTIONS"
                ],
                "allow_headers": [
                    "Content-Type", "Authorization"
                ]
            }
        }
    )

    # Import route blueprints
    from backend.routes.auth_routes import auth_bp
    from backend.routes.menu_routes import menu_bp
    from backend.routes.cart_routes import cart_bp
    from backend.routes.order_routes import order_bp
    from backend.routes.payment_routes import payment_bp
    from backend.routes.reservation_routes import reservation_bp
    from backend.routes.admin_routes import admin_bp

    # Register blueprints
    app.register_blueprint(auth_bp)
    app.register_blueprint(menu_bp)
    app.register_blueprint(cart_bp)
    app.register_blueprint(order_bp)
    app.register_blueprint(payment_bp)
    app.register_blueprint(reservation_bp)
    app.register_blueprint(admin_bp)

    # Home endpoint
    @app.route("/", methods=["GET"])
    def home():
        return jsonify({
            "success": True,
            "application": "Foodie's Restaurant",
            "message": "Welcome to Foodie's Backend API",
            "version": "1.0.0"
        }), 200

    # Serve existing frontend pages & static assets directly when accessed via Flask
    @app.route("/templates/<path:filename>", methods=["GET"])
    def serve_templates(filename):
        return send_from_directory(os.path.join(project_root, "templates"), filename)

    @app.route("/admin/<path:filename>", methods=["GET"])
    def serve_admin(filename):
        return send_from_directory(os.path.join(project_root, "admin"), filename)

    @app.route("/css/<path:filename>", methods=["GET"])
    def serve_css(filename):
        return send_from_directory(os.path.join(project_root, "css"), filename)

    @app.route("/js/<path:filename>", methods=["GET"])
    def serve_js(filename):
        return send_from_directory(os.path.join(project_root, "js"), filename)

    # Database health check
    @app.route("/api/health", methods=["GET"])
    def health_check():
        try:
            with engine.connect() as connection:
                connection.execute(text("SELECT 1"))

            return jsonify({
                "success": True,
                "message": "Backend and database are connected!",
                "status": "healthy",
                "database": "connected"
            }), 200

        except Exception:
            app.logger.exception("Database connection failed")

            return jsonify({
                "success": False,
                "message": "Database connection failed.",
                "status": "unhealthy",
                "database": "disconnected"
            }), 503

    # Error handlers
    @app.errorhandler(400)
    def bad_request(error):
        return jsonify({
            "success": False,
            "message": "Bad request."
        }), 400

    @app.errorhandler(401)
    def unauthorized(error):
        return jsonify({
            "success": False,
            "message": "Authentication required."
        }), 401

    @app.errorhandler(403)
    def forbidden(error):
        return jsonify({
            "success": False,
            "message": "Access forbidden."
        }), 403

    @app.errorhandler(404)
    def not_found(error):
        return jsonify({
            "success": False,
            "message": "API endpoint not found."
        }), 404

    @app.errorhandler(405)
    def method_not_allowed(error):
        return jsonify({
            "success": False,
            "message": "HTTP method not allowed."
        }), 405

    @app.errorhandler(500)
    def internal_server_error(error):
        return jsonify({
            "success": False,
            "message": "Internal server error."
        }), 500

    return app
