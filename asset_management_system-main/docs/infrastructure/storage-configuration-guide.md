# Azure Storage Configuration Guide

## Overview

This guide explains how to configure environment-separated Azure Storage for the Asset Management System. The infrastructure uses separate storage accounts for development and production environments, provisioned via Terraform and configured through Kubernetes secrets.

## Architecture

### Storage Accounts

- **Development**: `stassetmgmtdevelopment<suffix>`
- **Production**: `stassetmgmtproduction<suffix>`

Each storage account is provisioned by Terraform in the respective environment and contains:
- **assets** container: Private storage for asset files
- **assets-public** container: Public storage for publicly accessible files

### Configuration Flow

```
Terraform Provision → Terraform Outputs → Kubernetes Secrets → Backend Environment Variables
```

## Prerequisites

1. Terraform infrastructure deployed (see [`Infrastructure/IaC/terraform/README.md`](../../Infrastructure/IaC/terraform/README.md))
2. Access to Azure subscription with appropriate permissions
3. `kubectl` configured for your AKS cluster
4. `terraform` CLI installed

## Step-by-Step Configuration

### Step 1: Provision Storage with Terraform

Navigate to the Terraform directory and apply the infrastructure:

```bash
cd Infrastructure/IaC/terraform

# For development environment
terraform workspace select development
terraform apply -var-file="terraform.tfvars.development"

# For production environment
terraform workspace select production
terraform apply -var-file="terraform.tfvars.production"
```

### Step 2: Retrieve Storage Credentials

After Terraform successfully provisions the storage accounts, retrieve the credentials:

#### Development Environment

```bash
# Get storage account name
terraform output -raw storage_account_name_development

# Get storage account key
terraform output -raw storage_account_key_development
```

#### Production Environment

```bash
# Get storage account name
terraform output -raw storage_account_name_production

# Get storage account key
terraform output -raw storage_account_key_production
```

**Important**: Store these credentials securely. Never commit them to version control.

### Step 3: Encode Credentials for Kubernetes

Kubernetes secrets require base64-encoded values. Encode your credentials:

```bash
# Encode storage account name
echo -n "your-storage-account-name" | base64

# Encode storage account key
echo -n "your-storage-account-key" | base64
```

### Step 4: Update Kubernetes Secrets

#### Development Environment

Edit [`Infrastructure/IaC/kubernetes/secrets/secrets-development.yaml`](../../Infrastructure/IaC/kubernetes/secrets/secrets-development.yaml):

```yaml
apiVersion: v1
kind: Secret
metadata:
  name: storage-secret
  namespace: development
type: Opaque
data:
  # Replace with your base64-encoded values
  account-name: "<BASE64_ENCODED_STORAGE_ACCOUNT_NAME>"
  account-key: "<BASE64_ENCODED_STORAGE_ACCOUNT_KEY>"
stringData:
  default-container: "assets"
  public-container: "assets-public"
```

#### Production Environment

Edit [`Infrastructure/IaC/kubernetes/secrets/secrets-production.yaml`](../../Infrastructure/IaC/kubernetes/secrets/secrets-production.yaml):

```yaml
apiVersion: v1
kind: Secret
metadata:
  name: storage-secret
  namespace: production
type: Opaque
data:
  # Replace with your base64-encoded values
  account-name: "<BASE64_ENCODED_STORAGE_ACCOUNT_NAME>"
  account-key: "<BASE64_ENCODED_STORAGE_ACCOUNT_KEY>"
stringData:
  default-container: "assets"
  public-container: "assets-public"
```

### Step 5: Apply Kubernetes Secrets

Apply the updated secrets to your cluster:

```bash
# Development environment
kubectl apply -f Infrastructure/IaC/kubernetes/secrets/secrets-development.yaml

# Production environment
kubectl apply -f Infrastructure/IaC/kubernetes/secrets/secrets-production.yaml
```

### Step 6: Verify Secret Creation

Verify the secrets were created successfully:

```bash
# Development
kubectl get secret storage-secret -n development
kubectl describe secret storage-secret -n development

# Production
kubectl get secret storage-secret -n production
kubectl describe secret storage-secret -n production
```

### Step 7: Restart Backend Pods

Restart the backend deployment to pick up the new configuration:

```bash
# Development
kubectl rollout restart deployment/backend-deployment -n development

# Production
kubectl rollout restart deployment/backend-deployment -n production
```

### Step 8: Verify Configuration

Check that the backend pods are running and have the correct environment variables:

```bash
# Development
kubectl get pods -n development -l app=asset-mgmt-backend
kubectl logs -n development -l app=asset-mgmt-backend --tail=50

# Production
kubectl get pods -n production -l app=asset-mgmt-backend
kubectl logs -n production -l app=asset-mgmt-backend --tail=50
```

Look for log messages indicating successful Azure Storage configuration:
```
Azure Storage configured for account: stassetmgmtdevelopment<suffix>
Default container: assets
Public container: assets-public
```

## Backend Configuration

The backend reads storage configuration from environment variables set by Kubernetes secrets. See [`backend/settings/azure_storage.py`](../../backend/settings/azure_storage.py) for implementation details.

### Environment Variables

The following environment variables are automatically set from Kubernetes secrets:

| Variable | Source | Description |
|----------|--------|-------------|
| `AZURE_STORAGE_ACCOUNT_NAME` | `storage-secret.account-name` | Storage account name |
| `AZURE_STORAGE_ACCOUNT_KEY` | `storage-secret.account-key` | Storage account access key |
| `AZURE_DEFAULT_CONTAINER` | `storage-secret.default-container` | Default container name |
| `AZURE_PUBLIC_CONTAINER` | `storage-secret.public-container` | Public container name |

### Validation

The backend includes validation to ensure all required configuration is present:

```python
def get_required_env(var_name, default=None):
    """Get required environment variable with validation."""
    value = os.getenv(var_name, default)
    if value is None:
        raise ImproperlyConfigured(
            f"Missing required environment variable: {var_name}"
        )
    return value
```

## Security Best Practices

### Current Implementation

✅ **Implemented**:
- Separate storage accounts per environment
- Credentials stored in Kubernetes secrets (not in code)
- Base64 encoding for secret values
- No hardcoded credentials in application code
- Environment variable-based configuration

### Recommended Enhancements

🔒 **Azure Key Vault Integration** (Recommended):

For production-grade security, integrate Azure Key Vault:

1. **Store secrets in Azure Key Vault**:
   ```bash
   az keyvault secret set --vault-name <vault-name> \
     --name storage-account-name-production \
     --value "<storage-account-name>"
   
   az keyvault secret set --vault-name <vault-name> \
     --name storage-account-key-production \
     --value "<storage-account-key>"
   ```

2. **Use Azure Key Vault CSI Driver**:
   - Install the CSI driver in your AKS cluster
   - Configure SecretProviderClass to sync secrets from Key Vault
   - Mount secrets as volumes in pods

3. **Enable Managed Identity**:
   - Use Azure Managed Identity for AKS
   - Grant Key Vault access to the managed identity
   - Eliminate need for service principal credentials

Example SecretProviderClass:
```yaml
apiVersion: secrets-store.csi.x-k8s.io/v1
kind: SecretProviderClass
metadata:
  name: azure-storage-secrets
  namespace: production
spec:
  provider: azure
  parameters:
    usePodIdentity: "true"
    keyvaultName: "<your-keyvault-name>"
    objects: |
      array:
        - |
          objectName: storage-account-name-production
          objectType: secret
        - |
          objectName: storage-account-key-production
          objectType: secret
```

### Access Control

- **Principle of Least Privilege**: Grant only necessary permissions
- **RBAC**: Use Kubernetes RBAC to control secret access
- **Audit Logging**: Enable Azure Storage audit logging
- **Rotation**: Regularly rotate storage account keys

## Troubleshooting

### Issue: Backend fails to start with "Missing required environment variable"

**Cause**: Storage secrets not properly configured or applied.

**Solution**:
1. Verify secrets exist:
   ```bash
   kubectl get secret storage-secret -n <namespace>
   ```
2. Check secret contents (keys only, not values):
   ```bash
   kubectl describe secret storage-secret -n <namespace>
   ```
3. Verify deployment references correct secret:
   ```bash
   kubectl get deployment backend-deployment -n <namespace> -o yaml | grep -A 10 "AZURE_STORAGE"
   ```

### Issue: "Access Denied" errors when accessing storage

**Cause**: Invalid storage account key or insufficient permissions.

**Solution**:
1. Verify storage account key is correct:
   ```bash
   terraform output -raw storage_account_key_<environment>
   ```
2. Re-encode and update the secret
3. Restart backend pods

### Issue: Files uploaded to wrong storage account

**Cause**: Environment mismatch or incorrect secret configuration.

**Solution**:
1. Check which storage account is configured:
   ```bash
   kubectl exec -n <namespace> deployment/backend-deployment -- \
     env | grep AZURE_STORAGE_ACCOUNT_NAME
   ```
2. Verify it matches the expected environment
3. Check Terraform outputs to confirm correct account name

### Issue: Cannot connect to storage account

**Cause**: Network connectivity or firewall rules.

**Solution**:
1. Verify AKS cluster can reach Azure Storage:
   ```bash
   kubectl run -it --rm debug --image=curlimages/curl --restart=Never -- \
     curl -I https://<storage-account-name>.blob.core.windows.net
   ```
2. Check storage account firewall settings in Azure Portal
3. Ensure AKS subnet is allowed if firewall is enabled

## Verification Checklist

Use this checklist to verify your storage configuration:

- [ ] Terraform successfully provisioned storage accounts
- [ ] Retrieved storage credentials from Terraform outputs
- [ ] Base64-encoded credentials for Kubernetes
- [ ] Updated secrets YAML files with encoded values
- [ ] Applied secrets to Kubernetes cluster
- [ ] Verified secrets exist in cluster
- [ ] Restarted backend deployments
- [ ] Backend pods are running successfully
- [ ] Backend logs show correct storage account name
- [ ] Can upload files through the application
- [ ] Files appear in correct storage account
- [ ] Can retrieve/download uploaded files
- [ ] Public URLs work for public container files

## Maintenance

### Rotating Storage Keys

To rotate storage account keys:

1. **Generate new key in Azure**:
   ```bash
   az storage account keys renew \
     --account-name <storage-account-name> \
     --key primary
   ```

2. **Update Terraform state** (if managed by Terraform):
   ```bash
   terraform refresh
   ```

3. **Update Kubernetes secret** with new key

4. **Restart backend pods** to pick up new key

5. **Verify** application functionality

### Monitoring

Monitor storage usage and access:

```bash
# Check storage metrics
az monitor metrics list \
  --resource /subscriptions/<sub-id>/resourceGroups/<rg>/providers/Microsoft.Storage/storageAccounts/<account-name> \
  --metric-names Transactions,Ingress,Egress

# View storage logs (if diagnostic settings enabled)
az monitor diagnostic-settings list \
  --resource <storage-account-resource-id>
```

## Related Documentation

- [Environment Separation Analysis](environment-separation-analysis.md)
- [Terraform Storage Module](../../Infrastructure/IaC/terraform/modules/storage/)
- [Kubernetes Secrets](../../Infrastructure/IaC/kubernetes/secrets/)
- [Backend Deployments](../../Infrastructure/IaC/kubernetes/backend/)
- [Azure Storage Documentation](https://docs.microsoft.com/en-us/azure/storage/)

## Support

For issues or questions:
1. Check the troubleshooting section above
2. Review backend logs for error messages
3. Verify Terraform outputs match Kubernetes secrets
4. Consult Azure Storage documentation
5. Contact the infrastructure team

---

**Last Updated**: 2025-10-14  
**Version**: 1.0  
**Maintained By**: Infrastructure Team