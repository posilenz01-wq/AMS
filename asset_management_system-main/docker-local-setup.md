# Local Docker Setup for Asset Management System

This document provides instructions for setting up the Asset Management System locally using Docker.

## Prerequisites

- Docker and Docker Compose installed on your machine
- Git (to clone the repository)

## Configuration Files

The following files are used for the local Docker setup:

1. `docker-compose.admin.yml` - The Docker Compose configuration for local development
2. `backend/Dockerfile.local` - The Dockerfile for the backend service in local development
3. `frontend/Dockerfile.local` - The Dockerfile for the frontend service in local development
4. `Dockerfile` - The Dockerfile for the documentation service

## Environment Files

The following environment files are required:

1. `backend/.env_docker` - Environment variables for the backend service
2. `frontend/.env_docker` - Environment variables for the frontend service

## Starting the Services

To start all services, run the following command from the project root directory:

```bash
docker-compose -f docker-compose.admin.yml up
```

To start specific services, specify them at the end of the command:

```bash
docker-compose -f docker-compose.admin.yml up backend frontend
```

To start services in detached mode (in the background), add the `-d` flag:

```bash
docker-compose -f docker-compose.admin.yml up -d
```

## Accessing the Services

Once the services are running, you can access them at the following URLs:

- Backend API: http://localhost:8000
- Frontend: http://localhost:3000
- Documentation: http://localhost:8001

## Stopping the Services

To stop all services, run:

```bash
docker-compose -f docker-compose.admin.yml down
```

To stop and remove all containers, networks, and volumes, run:

```bash
docker-compose -f docker-compose.admin.yml down -v
```

## Rebuilding the Services

If you make changes to the Dockerfiles or need to rebuild the images, run:

```bash
docker-compose -f docker-compose.admin.yml build
```

To rebuild a specific service:

```bash
docker-compose -f docker-compose.admin.yml build frontend
```

## Viewing Logs

To view the logs of all services:

```bash
docker-compose -f docker-compose.admin.yml logs
```

To view the logs of a specific service:

```bash
docker-compose -f docker-compose.admin.yml logs backend
```

To follow the logs (continuous output):

```bash
docker-compose -f docker-compose.admin.yml logs -f
```

## Running Commands in Containers

To run a command in a running container:

```bash
docker-compose -f docker-compose.admin.yml exec backend python manage.py shell
```

To run a command in a new container:

```bash
docker-compose -f docker-compose.admin.yml run --rm backend python manage.py migrate