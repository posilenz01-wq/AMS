# Build stage
FROM node:24-alpine AS builder
WORKDIR /app
COPY admin_frontend/package*.json ./
RUN npm install
COPY admin_frontend/ .
RUN npm run build

# Serve stage
FROM nginx:alpine

# Use a non-root user for security (optional but recommended)
# USER 101

# Copy custom nginx config that listens on port 8001
COPY admin_frontend/nginx/nginx.conf /etc/nginx/nginx.conf


# Copy build output
COPY --from=builder /app/dist /usr/share/nginx/html

# Expose non-privileged port
EXPOSE 8001
EXPOSE 8443
EXPOSE 8080

# Start nginx
CMD ["nginx", "-g", "daemon off;"]
