# =============================================================================
# AMS User Guide — Multi-stage build
#
# Stage 1 (builder): Install MkDocs plugins, build the static site
# Stage 2 (serve):   Serve the pre-built static HTML with nginx
#
# docker-compose runs MkDocs in dev "serve" mode with a bind-mount for live
# reload.  In Kubernetes there is no bind-mount, so we bake the docs into the
# image and serve the built artefacts — no live reload needed in production.
# =============================================================================

# ── Stage 1 — Build ──────────────────────────────────────────────────────────
FROM squidfunk/mkdocs-material AS builder

WORKDIR /docs

# Install extra plugins declared in requirements.txt
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy source files and build the static site
COPY mkdocs.yml .
COPY docs/ docs/

RUN mkdocs build --site-dir /site

# ── Stage 2 — Serve ──────────────────────────────────────────────────────────
FROM nginx:alpine

# Copy the pre-built static site
COPY --from=builder /site /usr/share/nginx/html

# Replace the default nginx config with our non-root, K8s-ready version.
# Key properties of nginx.conf:
#   pid /run/nginx.pid       → writable via emptyDir volume mount at /run
#   /var/cache/nginx/*       → writable via emptyDir volume mount
#   no 'user' directive      → master process already runs as nginx (UID 101)
#   gzip_types has no text/html → avoids duplicate MIME type warning
COPY nginx.conf /etc/nginx/nginx.conf

# Pre-create cache subdirs so nginx doesn't have to on first request.
# chown is needed because the emptyDir mount replaces /var/cache/nginx at
# runtime — nginx (UID 101) must be able to write into it.
RUN mkdir -p /var/cache/nginx/client_temp \
             /var/cache/nginx/proxy_temp \
             /var/cache/nginx/fastcgi_temp \
             /var/cache/nginx/uwsgi_temp \
             /var/cache/nginx/scgi_temp \
    && chown -R nginx:nginx /var/cache/nginx

EXPOSE 8080

# Run as nginx user (UID 101) — matches securityContext.runAsUser in the pod
USER nginx
