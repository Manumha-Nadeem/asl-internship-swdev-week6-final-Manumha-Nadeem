"""
Entry point. Run with: python run.py

Local dev: python run.py                 (Flask dev server, debug on)
Production: gunicorn -w 2 -b 0.0.0.0:$PORT "run:app"
            (used by the Dockerfile / hosting platform; debug is never
            enabled outside local development)
"""
import os

from dotenv import load_dotenv
load_dotenv()

from api.app import create_app

app = create_app()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    debug = os.environ.get("FLASK_ENV", "development") == "development"
    app.run(host="0.0.0.0", port=port, debug=debug)
