# NGINX Ingress Controller for Asset Management System

This directory contains the configuration and installation scripts for the NGINX Ingress Controller used in the Asset Management System.

## Overview

The NGINX Ingress Controller is responsible for routing external traffic to the frontend and backend services within the Kubernetes cluster. It provides:

- SSL/TLS termination
- Load balancing
- Path-based routing
- Request rewriting for API endpoints

## Files

- [`install-ingress-controller.sh`](install-ingress-controller.sh) - Installation and management script
- [`ingress-nginx-values.yaml`](ingress-nginx-values.yaml) - Helm values for advanced configuration
- [`ingress-production.yaml`](ingress-production.yaml) - Production ingress resources
- [`ingress-development.yaml`](ingress-development.yaml) - Development ingress resources
- [`ingress-staging.yaml`](ingress-staging.yaml) - Staging ingress resources

## Quick Start

### Install NGINX Ingress Controller

```bash
# Using the installation script (recommended)
./install-ingress-controller.sh install

# Or using direct kubectl command
kubectl apply -f https://raw.githubusercontent.com/kubernetes/ingress-nginx/controller-v1.3.0/deploy/static/provider/cloud/deploy.yaml
```

### Verify Installation

```bash
# Using the script
./install-ingress-controller.sh verify

# Or manually
kubectl get pods -n ingress-nginx
kubectl get services -n ingress-nginx
kubectl get ingressclass
```

## Installation Methods

### Method 1: Installation Script (Recommended)

The [`install-ingress-controller.sh`](install-ingress-controller.sh) script provides a comprehensive way to manage the ingress controller:

```bash
# Install with default settings
./install-ingress-controller.sh install

# Install specific version
INGRESS_NGINX_VERSION=controller-v1.4.0 ./install-ingress-controller.sh install

# Install for specific cloud provider
CLOUD_PROVIDER=azure ./install-ingress-controller.sh install

# Verify installation
./install-ingress-controller.sh verify

# Uninstall
./install-ingress-controller.sh uninstall
```

### Method 2: Helm Installation (Advanced)

For advanced configurations, you can use Helm with the provided values file:

```bash
# Add the ingress-nginx repository
helm repo add ingress-nginx https://kubernetes.github.io/ingress-nginx
helm repo update

# Install using Helm with custom values
helm install ingress-nginx ingress-nginx/ingress-nginx \
  -f ingress-nginx-values.yaml \
  -n ingress-nginx \
  --create-namespace
```

### Method 3: Direct kubectl (CI/CD)

For automated deployments or CI/CD pipelines:

```bash
kubectl apply -f https://raw.githubusercontent.com/kubernetes/ingress-nginx/controller-v1.3.0/deploy/static/provider/cloud/deploy.yaml
kubectl wait --for=condition=available deployment/ingress-nginx-controller -n ingress-nginx --timeout=300s
```

## Configuration

### Environment Variables

The installation script supports the following environment variables:

- `INGRESS_NGINX_VERSION`: Version to install (default: controller-v1.3.0)
- `CLOUD_PROVIDER`: Cloud provider type (default: cloud)
  - Options: `cloud`, `baremetal`, `aws`, `gce`, `azure`

### Cloud Provider Configurations

#### Generic Cloud (Default)
```bash
./install-ingress-controller.sh install
```

#### Azure
```bash
CLOUD_PROVIDER=azure ./install-ingress-controller.sh install
```

#### AWS
```bash
CLOUD_PROVIDER=aws ./install-ingress-controller.sh install
```

#### Google Cloud
```bash
CLOUD_PROVIDER=gce ./install-ingress-controller.sh install
```

#### Bare Metal
```bash
CLOUD_PROVIDER=baremetal ./install-ingress-controller.sh install
```

## Ingress Resources

### Production Ingress

The production ingress configuration ([`ingress-production.yaml`](ingress-production.yaml)) includes:

- SSL redirect enabled
- TLS termination with Let's Encrypt
- Path-based routing for frontend and backend
- Request rewriting for API endpoints

### Development Ingress

The development ingress configuration ([`ingress-development.yaml`](ingress-development.yaml)) provides:

- Basic HTTP routing
- Optional SSL configuration
- Simplified configuration for development

## Troubleshooting

### Common Issues

#### 1. Ingress Controller Not Ready

```bash
# Check pod status
kubectl get pods -n ingress-nginx

# Check logs
kubectl logs -n ingress-nginx deployment/ingress-nginx-controller

# Check events
kubectl get events -n ingress-nginx --sort-by='.lastTimestamp'
```

#### 2. LoadBalancer Service Pending

```bash
# Check service status
kubectl get svc -n ingress-nginx

# Describe service for events
kubectl describe svc ingress-nginx-controller -n ingress-nginx

# For cloud providers, verify:
# - Proper IAM permissions
# - Available load balancer quota
# - Network configuration
```

#### 3. SSL/TLS Certificate Issues

```bash
# Check ingress resource
kubectl describe ingress frontend-ingress -n production

kubectl create secret tls assetmgmt-tls   --cert=./tls.crt   --key=./tls.key   -n production --dry-run=client -o yaml | kubectl apply -f –
# Check TLS secret
kubectl get secret assetmgmt-tls -n production

# If using cert-manager, check certificate status
kubectl get certificates -n production
```

#### 4. Routing Problems

```bash
# Test ingress controller directly
kubectl port-forward -n ingress-nginx svc/ingress-nginx-controller 8080:80

# Check ingress class
kubectl get ingressclass

# Verify ingress annotations
kubectl get ingress -n production -o yaml
```

### Health Checks

```bash
# Check overall ingress controller health
kubectl get pods -n ingress-nginx -l app.kubernetes.io/name=ingress-nginx

# Check all ingress resources
kubectl get ingress --all-namespaces

# Test external connectivity (replace with your domain)
curl -H "Host: assetmgmt.duckdns.org" http://EXTERNAL-IP/
```

## Maintenance

### Regular Tasks

1. **Monitor Logs**: Check ingress controller logs for errors
   ```bash
   kubectl logs -n ingress-nginx deployment/ingress-nginx-controller --tail=100
   ```

2. **Check External IP**: Ensure LoadBalancer external IP is stable
   ```bash
   kubectl get svc ingress-nginx-controller -n ingress-nginx
   ```

3. **SSL Certificate Renewal**: Monitor certificate expiration
   ```bash
   kubectl get certificates -n production
   ```

### Updates

To update the ingress controller to a newer version:

```bash
# Update to specific version
INGRESS_NGINX_VERSION=controller-v1.4.0 ./install-ingress-controller.sh install

# Verify the update
./install-ingress-controller.sh verify
```

## Integration with Deployment Script

The main deployment script ([`../deploy-unified.sh`](../deploy-unified.sh)) automatically handles ingress controller installation:

```bash
# Automatic ingress controller installation
./deploy-unified.sh production deploy

# Skip ingress controller installation
SKIP_INGRESS_INSTALL=true ./deploy-unified.sh production deploy
```

## Security Considerations

1. **Network Policies**: Ensure proper network policies are in place
2. **SSL/TLS**: Always use HTTPS in production environments
3. **Access Control**: Implement proper RBAC for ingress resources
4. **Rate Limiting**: Configure rate limiting for production workloads

## Support

For issues related to the NGINX Ingress Controller:

1. Check the [official documentation](https://kubernetes.github.io/ingress-nginx/)
2. Review the troubleshooting section above
3. Check the main [DevOps Infrastructure Guide](../../../docs/devops/DevOps-Infrastructure-Guide.md)
4. Contact the DevOps team with detailed error information

---

*Last Updated: January 2024*