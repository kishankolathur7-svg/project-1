from flask import Flask,jsonify
from flask_cors import CORS

def create_app():
    app = Flask(__name__)
    app.config["JSON_SORT_KEYS"] = False
    CORS(app, resources={r"/api/*": {
        "origins": [
            "http://localhost:5500",
            "http://127.0.0.1:5500",
            "http://localhost:5501",
            "http://127.0.0.1:5501",
            "http://localhost:5000",
        ]
    }
                         }
         )

    @app.route("/api/health", methods=["GET"])
    def health_check():
        return jsonify({"status": "healthy"}), 200

    @app.route("/api/hello", methods=["GET"])
    def hello():
        return jsonify({"message": "Hello, World!"}), 200

    @app.errorhandler(404)
    def not_found(error):
        return jsonify({"error": "Not found error"}), 404

    @app.errorhandler(500)
    def internal_error(error):
        return jsonify({"error": "Internal server has an error"}), 500

    return app