ARG DEPS_IMAGE=10.1.124.102:30002/asset_mgmt/frontend-deps:v1
ARG NGINX_IMAGE=10.1.124.102:30002/asset_mgmt/nginx:alpine-v1

FROM ${DEPS_IMAGE} AS builder
WORKDIR /app
COPY frontend/ .
# Fail clearly if package-lock.json changed since the deps image was built
RUN tr -d '\r' < package-lock.json | sha256sum | cmp -s - /deps-lock.sha256 || \
    (echo "ERROR: frontend/package-lock.json changed - rebuild frontend-deps base image" && exit 1)
RUN npm run build

FROM ${NGINX_IMAGE}
COPY dkb/frontend-nginx.conf /etc/nginx/nginx.conf
COPY --from=builder /app/dist /usr/share/nginx/html
EXPOSE 8080
EXPOSE 8443
CMD ["nginx", "-g", "daemon off;"]

# Rebuild: corrected Authentik client ID (dkbv0.1.5)
