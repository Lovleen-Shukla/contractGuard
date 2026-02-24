"""ContractGuard — Flask application entry point."""

from app import create_app

app = create_app()

if __name__ == "__main__":
    print("🛡️  ContractGuard starting...")
    print("   Backend API:  http://localhost:5000")
    print("   Dashboard:    http://localhost:5173")
    print("   Demo drift:   POST http://localhost:5000/api/cg/demo/trigger-drift")
    app.run(debug=True, port=5000)
