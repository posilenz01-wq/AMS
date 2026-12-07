#!/bin/bash

# Exit on any error
set -e

# Print commands for debugging
set -x

# This image is shared by two Deployments (protocol split for WebSocket support):
#   SERVER_ROLE=web (default) — gunicorn serves WSGI HTTP/API traffic, exactly as today.
#   SERVER_ROLE=ws            — daphne serves the ASGI app (asgi.py), the only server
#                               that understands the ws/notifications/ and
#                               ws/rfid-scans/ WebSocket routes. Deploy as a SEPARATE
#                               Deployment/Service, with the ingress routing /ws/* to
#                               it and everything else to the web role.
# Both roles read the same Redis-backed CHANNEL_LAYERS (settings/channels.py /
# settings/production.py), so a notification pushed from a web-role request or a
# Celery task reaches clients connected to the ws-role pods via Redis pub/sub — no
# direct coupling between the two roles is required. WS_TRANSPORT must stay "redis"
# (the default) in any multi-pod/multi-role deployment; WS_TRANSPORT=memory only
# works within a single process and would silently break cross-pod delivery.
SERVER_ROLE="${SERVER_ROLE:-web}"

# Migrations / static collection / admin bootstrap are owned by the web role only —
# the ws role is a second Deployment on the same image and must not race the web
# role's first-boot initialization (or re-run it on every ws pod/replica start).
if [ "$SERVER_ROLE" = "web" ]; then
  echo "Waiting for database to be ready..."
  while ! nc -z db 5432; do
    sleep 1
  done

  echo "Database is up and running"

  # Path for first-time initialization marker
  INIT_MARKER="/app/first_init.marker"

  # Check if this is the first initialization
  if [ ! -f "$INIT_MARKER" ]; then
    echo "First-time database initialization"

    # Apply all migrations
    python manage.py migrate

    # Collect static files
    python manage.py collectstatic --noinput

    # Temporarily disable exit on error for admin initialization
    set +e
    # Initialize admin user only on first run
    python scripts/initialize_admin.py
    # Capture the exit status
    ADMIN_INIT_STATUS=$?
    # Re-enable exit on error
    set -e

    # Log the admin initialization status
    if [ $ADMIN_INIT_STATUS -eq 0 ]; then
      echo "Admin initialization successful"
    else
      echo "Admin initialization failed (continuing anyway)"
    fi

    # Create marker file to prevent re-initialization
    touch "$INIT_MARKER"
  else
    echo "Subsequent database initialization"
  fi
fi

# Start the server for this pod's role.
if [ "$SERVER_ROLE" = "ws" ]; then
  daphne -b 0.0.0.0 -p 8000 asset_management_system.asgi:application
else
  gunicorn asset_management_system.wsgi:application --bind 0.0.0.0:8000 --workers "${GUNICORN_WORKERS:-3}"
fi
