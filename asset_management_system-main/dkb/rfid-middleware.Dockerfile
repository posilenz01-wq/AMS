ARG BASE_IMAGE=10.1.124.102:30002/asset_mgmt/rfid-base:v1
FROM ${BASE_IMAGE}

WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app

# Verify all requirements are already in the base image (no internet needed)
COPY requirements.txt .
RUN pip install --no-index -r requirements.txt

COPY . .
RUN adduser --disabled-password --gecos "" appuser
RUN chown -R appuser:appuser /app
USER appuser
CMD ["python", "src/app.py"]
