from pathlib import Path

from flask import Flask, jsonify, redirect, send_from_directory
from flask_cors import CORS
from sqlalchemy import text

from backend.config import Config
from database.database import engine, init_db


PROJECT_ROOT = Path(__file__).resolve().parent.parent


def create_app():

    app = Flask(__name__)
    app.config.from_object(Config)
    app.json.sort_keys = False

    init_db(app)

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
                    "http://127.0.0.1:5501",
                ],
                "methods": [
                    "GET", "POST", "PUT",
                    "PATCH", "DELETE", "OPTIONS"
                ],
                "allow_headers": [
                    "Content-Type",
                    "Authorization"
                ],
            }
        }
    )

    from backend.routes.auth_routes import auth_bp
    from backend.routes.menu_routes import menu_bp
    from backend.routes.cart_routes import cart_bp
    from backend.routes.order_routes import order_bp
    from backend.routes.payment_routes import payment_bp
    from backend.routes.reservation_routes import reservation_bp
    from backend.routes.admin_routes import admin_bp

    for blueprint in (
        auth_bp,
        menu_bp,
        cart_bp,
        order_bp,
        payment_bp,
        reservation_bp,
        admin_bp,
    ):
        app.register_blueprint(blueprint)

    @app.get("/")
    def home():
        return redirect("/templates/index.html")

    @app.get("/templates/<path:filename>")
    def serve_templates(filename):
        return send_from_directory(
            str(PROJECT_ROOT / "templates"),
            filename
        )

    @app.get("/admin/")
    def admin_home():
        return redirect("/admin/login.html")

    @app.get("/admin/customers.html")
    def admin_customers():
        return redirect("/admin/manage-users.html")

    @app.get("/admin/<path:filename>")
    def serve_admin(filename):
        return send_from_directory(
            str(PROJECT_ROOT / "admin"),
            filename
        )

    @app.get("/css/<path:filename>")
    def serve_css(filename):
        return send_from_directory(
            str(PROJECT_ROOT / "css"),
            filename
        )

    @app.get("/js/<path:filename>")
    def serve_js(filename):
        response = send_from_directory(
            str(PROJECT_ROOT / "js"),
            filename
        )

        if app.debug:
            response.headers["Cache-Control"] = "no-store"

        return response

    @app.get("/frontend/templates/admin/<path:filename>")
    def legacy_admin(filename):
        return redirect("/admin/" + filename)

    @app.get("/frontend/templates/<path:filename>")
    def legacy_customer(filename):
        return redirect("/templates/" + filename)

    @app.get("/api/health")
    def health_check():
        try:
            with engine.connect() as connection:
                connection.execute(text("SELECT 1"))

            return jsonify(
                success=True,
                message="Backend and database are connected.",
                status="healthy",
                database="connected",
            ), 200

        except Exception:
            app.logger.exception("Database health check failed")

            return jsonify(
                success=False,
                message="Database connection failed.",
                status="unhealthy",
                database="disconnected",
            ), 503

    def json_error(message, status):
        return jsonify(success=False, message=message), status

    @app.errorhandler(400)
    def bad_request(error):
        return json_error("Bad request.", 400)

    @app.errorhandler(401)
    def unauthorized(error):
        return json_error("Authentication required.", 401)

    @app.errorhandler(403)
    def forbidden(error):
        return json_error("Access forbidden.", 403)

    @app.errorhandler(404)
    def not_found(error):
        return json_error("Page or API endpoint not found.", 404)

    @app.errorhandler(405)
    def method_not_allowed(error):
        return json_error("HTTP method not allowed.", 405)

    @app.errorhandler(413)
    def request_too_large(error):
        return json_error("Request is too large.", 413)

    @app.errorhandler(500)
    def internal_error(error):
        return json_error("Internal server error.", 500)

    return app