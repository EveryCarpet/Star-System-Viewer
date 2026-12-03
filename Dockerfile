# Base digest resolved by the local Linux rehearsal; review updates deliberately.
FROM python:3.12-slim@sha256:f77ac9e44ae96ef2c90b8053ea08c31f8be030f824196b0ae4db6d462c84e51f
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PYTHONPATH=/app/backend
WORKDIR /app
COPY LICENSE NOTICE LICENSING.md THIRD_PARTY_NOTICES.md /app/
COPY backend/requirements-pilot.txt /app/requirements-pilot.txt
RUN pip install --no-cache-dir -r requirements-pilot.txt \
    && groupadd --gid 10001 ssv && useradd --uid 10001 --gid ssv --create-home ssv \
    && mkdir -p /var/data && chown ssv:ssv /var/data
COPY backend/app /app/backend/app
COPY public/assets /app/public/assets
USER 10001:10001
# Reject missing runtime assets AND accidental raw/private files in public assets.
RUN python -m app.release_checks --strict-package
ENV SSV_PUBLIC_MODE=1 SSV_USAGE_ENABLED=0 \
    SOL_SYSTEM_VIEWER_DB_PATH=/var/data/ssv.sqlite3 \
    SOL_SYSTEM_VIEWER_DE440S_PATH=/var/data/de440s.bsp \
    SQLITE_TMPDIR=/var/data
EXPOSE 8001
HEALTHCHECK --interval=30s --timeout=5s --start-period=30s \
    CMD python -c "import os,urllib.request; urllib.request.urlopen('http://127.0.0.1:'+os.getenv('PORT','8001')+'/ready',timeout=4)"
CMD ["python", "-m", "app.pilot_ops", "serve", "--host", "0.0.0.0"]
