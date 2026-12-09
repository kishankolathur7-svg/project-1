from backend import create_app

app = create_app()

if __name__ == "__main__":
    app.run(debug=True, port=5000)
    
    
    print("==================================")
    print("  FOODIE'S RESTAURANT BACKEND")
    print("===================================")
    print("Starting Flask server...")
    print("Server URL: http://127.0.0.1:5000")
    print("Health Check: http://127.0.0.1:5000/api/health")
    print("===================================")

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=True
    )
