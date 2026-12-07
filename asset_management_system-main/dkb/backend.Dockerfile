ARG BASE_IMAGE=10.1.124.102:30002/asset_mgmt/backend-base:3.12-v2
FROM ${BASE_IMAGE}

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV DJANGO_SETTINGS_MODULE=settings.production

WORKDIR /app

# Verify all requirements are already in the base image (no internet needed).
# If this fails, rebuild the base image with a new tag.
COPY backend/requirements.txt /app/
RUN pip install --no-index -r requirements.txt

COPY Infrastructure /app/Infrastructure
COPY backend /app/
RUN mkdir -p /app/terraform

EXPOSE 8000

COPY backend/docker/run.sh /app/docker/run.sh
RUN chmod +x /app/docker/run.sh
