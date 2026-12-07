# Use Python 3.12 as the base image
FROM python:3.12-slim

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV DJANGO_SETTINGS_MODULE=settings.production

# Set work directory
WORKDIR /app

# Install system dependencies
# RUN apt-get update && apt-get install -y --no-install-recommends \
#    build-essential \
#    libpq-dev \
#    && apt-get clean \
#    && rm -rf /var/lib/apt/lists/*

# Install system dependencies, debugging tools, and Terraform
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
        curl \
        iputils-ping \
        net-tools \
        ca-certificates \
        apt-transport-https \
        gnupg \
        wget \
        unzip \
        lsb-release \
        poppler-utils \
        libmagic1 && \
    # Install Terraform using direct binary download (more reliable)
    TERRAFORM_VERSION="1.6.6" && \
    wget -O terraform.zip "https://releases.hashicorp.com/terraform/${TERRAFORM_VERSION}/terraform_${TERRAFORM_VERSION}_linux_amd64.zip" && \
    unzip terraform.zip && \
    mv terraform /usr/local/bin/ && \
    rm terraform.zip && \
    # Verify Terraform installation
    terraform --version && \
    apt-get clean && \
    rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY backend/requirements.txt /app/
#RUN pip install --no-cache-dir -r requirements.txt
RUN pip install -r requirements.txt

# Install additional Azure dependencies for tenant provisioning
RUN pip install --no-cache-dir \
    azure-mgmt-resource \
    azure-mgmt-rdbms \
    azure-identity \
    azure-keyvault-secrets

# Copy Infrastructure files from parent directory for tenant provisioning
COPY Infrastructure /app/Infrastructure

# Copy project
COPY backend /app/

# Create necessary directories for Terraform
RUN mkdir -p /app/terraform

# Expose port 8000 to the outside world
EXPOSE 8000

# Collect static files
#RUN python manage.py collectstatic --noinput

# Install netcat for database connection check
# RUN apt-get update && apt-get install -y netcat-openbsd

RUN apt-get update && apt-get install -y curl && apt-get clean

# Copy run script
COPY backend/docker/run.sh /app/docker/run.sh
RUN chmod +x /app/docker/run.sh

# Set the entrypoint to the run script
#ENTRYPOINT ["/app/docker/run.sh"]
