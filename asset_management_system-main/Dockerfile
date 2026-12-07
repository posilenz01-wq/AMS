# Use Python 3.10 as the base image
FROM python:3.12-slim

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Set work directory
WORKDIR /docs

# Install system dependencies
#RUN apt-get update && apt-get install -y --no-install-recommends \
#    build-essential \
#    && apt-get clean \
#   && rm -rf /var/lib/apt/lists/*

# Copy requirements file
COPY requirements.txt /docs/

# Install Python dependencies
#RUN pip install --no-cache-dir -r requirements.txt
RUN pip install -r requirements.txt

# Copy project files
COPY mkdocs.yml /docs/
COPY docs/ /docs/docs/

# Expose port for MkDocs server
EXPOSE 8000

# Command to run MkDocs server
CMD ["mkdocs", "serve", "--dev-addr=0.0.0.0:8000"]