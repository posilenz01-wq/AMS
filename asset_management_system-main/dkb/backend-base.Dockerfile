FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# System packages + Terraform
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
        curl iputils-ping net-tools ca-certificates apt-transport-https \
        gnupg wget unzip lsb-release poppler-utils libmagic1 && \
    TERRAFORM_VERSION="1.6.6" && \
    wget -O /tmp/terraform.zip "https://releases.hashicorp.com/terraform/${TERRAFORM_VERSION}/terraform_${TERRAFORM_VERSION}_linux_amd64.zip" && \
    unzip /tmp/terraform.zip -d /usr/local/bin/ && \
    rm /tmp/terraform.zip && \
    terraform --version && \
    apt-get clean && rm -rf /var/lib/apt/lists/*

# Python dependencies
COPY backend/requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt && \
    pip install --no-cache-dir \
        azure-mgmt-resource \
        azure-mgmt-rdbms \
        azure-identity \
        azure-keyvault-secrets
