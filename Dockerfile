# Library Management System v6 -- container image (final, deployable)
#
# Slim Python base, non-root runtime user, and a layer order that keeps
# rebuilds fast: dependencies are installed before the application code
# is copied in, so `pip install` is only re-run when requirements.txt
# actually changes.

FROM python:3.12-slim

WORKDIR /app

# System deps for bcrypt's C extension wheel resolution on slim images.
RUN apt-get update \
    && apt-get install -y --no-install-recommends gcc \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# data/ and logs/ are created at runtime by the app (init_db /
# setup_logging); declaring them here means they exist with the right
# ownership even before the first request.
RUN mkdir -p data logs \
    && useradd --create-home appuser \
    && chown -R appuser:appuser /app
USER appuser

ENV FLASK_RUN_HOST=0.0.0.0 \
    FLASK_ENV=production \
    PYTHONUNBUFFERED=1 \
    PORT=5000

EXPOSE 5000

# JWT_SECRET_KEY is required at runtime and intentionally NOT set here
# -- pass it via `docker run -e`, docker-compose, or the hosting
# platform's dashboard so the real secret never lives in the image
# (see .env.example / README "Docker" and "Deployment" sections).
#
# Runs under gunicorn in production (not the Flask dev server). Render
# / Railway / Fly.io all inject $PORT at runtime; gunicorn binds to it
# via the shell form of CMD so the env var is expanded.
CMD gunicorn -w 2 -b 0.0.0.0:$PORT --access-logfile - --error-logfile - "run:app"
