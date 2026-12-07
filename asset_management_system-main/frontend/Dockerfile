# Build stage
FROM node:24-alpine AS builder
WORKDIR /app
COPY frontend/package*.json ./
RUN npm install
COPY frontend/ .
RUN npm run build

# Serve stage
FROM nginx:alpine

# Use a non-root user for security (optional but recommended)
# USER 101

# Copy custom nginx config that listens on port 8080
COPY frontend/nginx/nginx.conf /etc/nginx/nginx.conf

# Copy build output
COPY --from=builder /app/dist /usr/share/nginx/html

# Expose non-privileged port
EXPOSE 8080
EXPOSE 8443

# Start nginx
CMD ["nginx", "-g", "daemon off;"]
