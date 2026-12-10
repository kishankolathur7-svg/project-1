
"""
Foodie's Restaurant Website
Backend Application Initialization
"""

from flask import Flask, jsonify
from flask_cors import CORS

from backend.config import Config


# Application factory
def create_app():

    # 1. Initialize Flask application
    app = Flask(__name__)


    # 2. Load application configuration
    app.config.from_object(Config)

    app.json.sort_keys = False


    # 3. Configure CORS
    CORS(
        app,
        resources={
            r"/api/*": {
                "origins": [
                    "http://localhost:5500",
                    "http://127.0.0.1:5500",
                    "http://localhost:5501",
                    "http://127.0.0.1:5501"
                ],
                "methods": [
                    "GET",
                    "POST",
                    "PUT",
                    "PATCH",
                    "DELETE",
                    "OPTIONS"
                ],
                "allow_headers": [
                    "Content-Type",
                    "Authorization"
                ]
            }
        }
    )


    # 4. Import all route blueprints

    from backend.routes.auth_routes import auth_bp
    from backend.routes.menu_routes import menu_bp
    from backend.routes.cart_routes import cart_bp
    from backend.routes.order_routes import order_bp
    from backend.routes.payment_routes import payment_bp
    from backend.routes.reservation_routes import reservation_bp
    from backend.routes.admin_routes import admin_bp


    # 5. Register all route blueprints

    app.register_blueprint(auth_bp)

    app.register_blueprint(menu_bp)

    app.register_blueprint(cart_bp)

    app.register_blueprint(order_bp)

    app.register_blueprint(payment_bp)

    app.register_blueprint(reservation_bp)

    app.register_blueprint(admin_bp)


    # 6. Backend home endpoint

    @app.route("/", methods=["GET"])
    def home():

        return jsonify({
            "success": True,
            "application": "Foodie's Restaurant",
            "message": "Welcome to Foodie's Backend API",
            "version": "1.0.0"
        }), 200


    # 7. Health check endpoint

    @app.route("/api/health", methods=["GET"])
    def health_check():

        return jsonify({
            "success": True,
            "message": "Foodie's backend is running!",
            "status": "healthy"
        }), 200


    # 8. Error handlers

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


    # 9. Return initialized Flask application

    return app
