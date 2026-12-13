from backend import create_app

app = create_app()

if __name__ == "__main__":
    print("==================================")
    print("  FOODIE'S RESTAURANT BACKEND")
    print("==================================")
    print("Starting Flask server...")
    print(f"Server URL: http://{app.config['HOST']}:{app.config['PORT']}")
    print(f"Health Check: http://{app.config['HOST']}:{app.config['PORT']}/api/health")
    print("==================================")

    app.run(
        host=app.config["HOST"],
        port=app.config["PORT"],
        debug=app.config["DEBUG"],
    )
