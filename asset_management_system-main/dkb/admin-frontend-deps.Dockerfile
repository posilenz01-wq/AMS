FROM node:24-alpine
WORKDIR /app
COPY admin_frontend/package*.json ./
RUN npm install && \
    tr -d '\r' < package-lock.json | sha256sum > /deps-lock.sha256
