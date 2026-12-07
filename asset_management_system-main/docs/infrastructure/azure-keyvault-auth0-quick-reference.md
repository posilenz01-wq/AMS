# Azure Key Vault Auth0 Integration - Quick Reference Card

**Last Updated:** 2025-10-16  
**Version:** 1.0

---

## 🔑 Key Information

| Item | Value |
|------|-------|
| **Key Vault Name** | `kv-assetmgmt-8wiskw` |
| **Tenant ID** | `76015437-c81b-4212-bb16-d81ed693aa5f` |
| **Managed Identity Client ID** | `acfd2886-b345-4b7a-a674-ab1b83980d29` |
| **SecretProviderClass** | `azure-auth0-secrets` |
| **Kubernetes Secret** | `auth0-secret` |
| **Namespaces** | `development`, `production` |
| **Total Secrets** | 12 (6 per environment) |
| **Rotation Policy** | 180 days for client secrets |

---

## 📋 Secret Names

### Development Environment
```
auth0-domain-development
auth0-client-id-development
auth0-client-secret-development
auth0-api-identifier-development
auth0-management-client-id-development
auth0-management-client-secret-development
```

### Production Environment
```
auth0-domain-production
auth0-client-id-production
auth0-client-secret-production
auth0-api-identifier-production
auth0-management-client-id-production
auth0-management-client-secret-production
```

---

## 🚀 Common Commands

### Azure Key Vault Commands

```bash
# List all Auth0 secrets
az keyvault secret list \
  --vault-name kv-assetmgmt-8wiskw \
  --query "[?tags.service=='auth0'].{Name:name, Env:tags.environment}" \
  -o table

# View secret metadata (without value)
az keyvault secret show \
  --vault-name kv-assetmgmt-8wiskw \
  --name auth0-client-secret-development \
  --query "{name:name, tags:tags, updated:attributes.updated}" \
  -o json

# Update a secret
az keyvault secret set \
  --vault-name kv-assetmgmt-8wiskw \
  --name auth0-client-secret-development \
  --value "NEW_SECRET_VALUE"

# Get secret value (use with caution!)
az keyvault secret show \
  --vault-name kv-assetmgmt-8wiskw \
  --name auth0-domain-development \
  --query "value" -o tsv

# List secret versions
az keyvault secret list-versions \
  --vault-name kv-assetmgmt-8wiskw \
  --name auth0-client-secret-production \
  -o table
```

### Kubernetes Commands

```bash
# Check SecretProviderClass
kubectl get secretproviderclass azure-auth0-secrets -n development
kubectl describe secretproviderclass azure-auth0-secrets -n development

# Check Kubernetes Secret
kubectl get secret auth0-secret -n development
kubectl describe secret auth0-secret -n development

# View secret keys (not values)
kubectl get secret auth0-secret -n development -o jsonpath='{.data}' | jq 'keys'

# Check CSI driver pods
kubectl get pods -n kube-system -l app=secrets-store-csi-driver
kubectl get pods -n kube-system -l app=secrets-store-provider-azure

# Check backend pods
kubectl get pods -n development -l app=asset-mgmt-backend
kubectl get pods -n production -l app=asset-mgmt-backend

# Restart deployment (to pick up new secrets)
kubectl rollout restart deployment/backend-deployment -n development
kubectl rollout status deployment/backend-deployment -n development

# Check pod logs
kubectl logs -n development deployment/backend-deployment --tail=100
kubectl logs -n development deployment/backend-deployment --tail=100 | grep -i auth0

# Verify secrets mounted in pod
POD=$(kubectl get pods -n development -l app=asset-mgmt-backend -o jsonpath='{.items[0].metadata.name}')
kubectl exec -n development $POD -- ls -la /mnt/secrets-store
kubectl exec -n development $POD -- env | grep AUTH0
```

### CSI Driver Troubleshooting

```bash
# Check CSI driver logs
kubectl logs -n kube-system -l app=secrets-store-csi-driver --tail=100

# Check Azure provider logs
kubectl logs -n kube-system -l app=secrets-store-provider-azure --tail=100

# Restart CSI driver
kubectl rollout restart daemonset/csi-secrets-store -n kube-system
kubectl rollout restart daemonset/csi-secrets-store-provider-azure -n kube-system

# Check pod events
kubectl get events -n development --sort-by='.lastTimestamp' | grep -i secret
```

---

## 🔄 Quick Procedures

### Rotate a Secret

```bash
# 1. Update in Key Vault
az keyvault secret set \
  --vault-name kv-assetmgmt-8wiskw \
  --name auth0-client-secret-production \
  --value "NEW_SECRET_FROM_AUTH0"

# 2. Restart pods
kubectl rollout restart deployment/backend-deployment -n production
kubectl rollout restart deployment/celery-worker-deployment -n production
kubectl rollout restart deployment/celery-beat-deployment -n production

# 3. Verify
kubectl rollout status deployment/backend-deployment -n production
kubectl get pods -n production -l app=asset-mgmt-backend
```

### Add a New Secret

```bash
# 1. Add to Key Vault
az keyvault secret set \
  --vault-name kv-assetmgmt-8wiskw \
  --name auth0-new-secret-development \
  --value "SECRET_VALUE" \
  --tags environment=development category=authentication service=auth0

# 2. Update SecretProviderClass (via CI/CD)
# Add new secret to objects array in secret-provider-class-auth0-development.yaml

# 3. Deploy via pipeline
git add Infrastructure/IaC/kubernetes/secrets/secret-provider-class-auth0-development.yaml
git commit -m "Add new Auth0 secret"
git push
```

### Emergency Rollback

```bash
# 1. List versions
az keyvault secret list-versions \
  --vault-name kv-assetmgmt-8wiskw \
  --name auth0-client-secret-production \
  -o table

# 2. Rollback to previous version
az keyvault secret set-version \
  --vault-name kv-assetmgmt-8wiskw \
  --name auth0-client-secret-production \
  --version <PREVIOUS_VERSION_ID>

# 3. Restart immediately
kubectl rollout restart deployment/backend-deployment -n production
kubectl rollout status deployment/backend-deployment -n production
```

### Verify Secret Sync

```bash
# Quick verification script
ENV="development"
POD=$(kubectl get pods -n $ENV -l app=asset-mgmt-backend -o jsonpath='{.items[0].metadata.name}')

echo "1. Checking mounted secrets..."
kubectl exec -n $ENV $POD -- ls -la /mnt/secrets-store

echo "2. Checking Kubernetes Secret..."
kubectl get secret auth0-secret -n $ENV

echo "3. Checking environment variables..."
kubectl exec -n $ENV $POD -- env | grep AUTH0 | cut -d'=' -f1
```

---

## 🔍 Health Check One-Liner

```bash
# Quick health check for both environments
for env in development production; do
  echo "=== $env ==="
  echo "SecretProviderClass: $(kubectl get secretproviderclass azure-auth0-secrets -n $env &>/dev/null && echo '✓' || echo '✗')"
  echo "Kubernetes Secret: $(kubectl get secret auth0-secret -n $env &>/dev/null && echo '✓' || echo '✗')"
  echo "Backend Pods: $(kubectl get pods -n $env -l app=asset-mgmt-backend --no-headers 2>/dev/null | awk '{if ($3=="Running") count++} END {print count+0}')/$(kubectl get pods -n $env -l app=asset-mgmt-backend --no-headers 2>/dev/null | wc -l)"
  echo ""
done
```

---

## 📊 Monitoring Queries

### Check Secret Age

```bash
# List secrets with age
az keyvault secret list \
  --vault-name kv-assetmgmt-8wiskw \
  --query "[?tags.service=='auth0'].{Name:name, Updated:attributes.updated}" \
  -o json | jq -r '.[] | "\(.Name): \(.Updated)"'
```

### Check for Expiring Secrets

```bash
# Secrets older than 150 days (30 days before rotation)
az keyvault secret list \
  --vault-name kv-assetmgmt-8wiskw \
  --query "[?tags.service=='auth0'].{Name:name, Updated:attributes.updated}" \
  -o json | jq -r '.[] | select((.Updated | fromdateiso8601) < (now - 150*86400)) | .Name'
```

### Check Failed Mounts

```bash
# Check for failed mount events
kubectl get events --all-namespaces \
  --field-selector reason=FailedMount \
  --sort-by='.lastTimestamp' | grep secrets-store
```

---

## 🚨 Emergency Contacts

| Role | Contact | When to Escalate |
|------|---------|------------------|
| **DevOps Team** | devops@example.com | Secret sync issues, CSI driver problems |
| **Security Team** | security@example.com | Unauthorized access, security incidents |
| **On-Call Engineer** | PagerDuty | Production outages, P1 incidents |
| **Auth0 Support** | Auth0 Dashboard | Auth0 service issues |

---

## 📚 Documentation Links

- **[Setup Guide](./azure-keyvault-auth0-setup-guide.md)** - Complete implementation guide
- **[Operations Runbook](./azure-keyvault-auth0-operations.md)** - Detailed operational procedures
- **[Integration Plan](./azure-keyvault-integration-plan.md)** - Overall Key Vault strategy
- **[Implementation Summary](./azure-keyvault-auth0-implementation.md)** - Technical details

---

## 🔐 Security Reminders

- ⚠️ **Never log secret values** in production
- ⚠️ **Always use `-sp` flag** when reading secrets interactively
- ⚠️ **Rotate secrets every 180 days** (client secrets)
- ⚠️ **Test in development first** before production changes
- ⚠️ **Document all secret rotations** with date and reason
- ⚠️ **Use emergency rollback** if issues occur

---

## 📝 Common Scenarios

### Scenario 1: "Secrets not updating in pods"

```bash
# Solution: Restart pods to force sync
kubectl rollout restart deployment/backend-deployment -n <environment>
kubectl rollout status deployment/backend-deployment -n <environment>
```

### Scenario 2: "CSI driver pods not running"

```bash
# Solution: Restart CSI driver
kubectl rollout restart daemonset/csi-secrets-store -n kube-system
kubectl rollout restart daemonset/csi-secrets-store-provider-azure -n kube-system
```

### Scenario 3: "Auth0 authentication failing"

```bash
# Check secret values match
ENV="production"
KV_DOMAIN=$(az keyvault secret show --vault-name kv-assetmgmt-8wiskw --name auth0-domain-$ENV --query "value" -o tsv)
POD=$(kubectl get pods -n $ENV -l app=asset-mgmt-backend -o jsonpath='{.items[0].metadata.name}')
POD_DOMAIN=$(kubectl exec -n $ENV $POD -- env | grep AUTH0_DOMAIN | cut -d'=' -f2)

echo "Key Vault: $KV_DOMAIN"
echo "Pod: $POD_DOMAIN"
```

### Scenario 4: "Need to test secret changes"

```bash
# Use test pod
kubectl apply -f Infrastructure/IaC/kubernetes/secrets/test-pod-development.yaml
kubectl wait --for=condition=Ready pod/auth0-secret-test-pod -n development --timeout=60s
kubectl exec -n development auth0-secret-test-pod -- ls -la /mnt/secrets-store
kubectl delete pod auth0-secret-test-pod -n development
```

---

## 🛠️ Useful Aliases

Add these to your `~/.bashrc` or `~/.zshrc`:

```bash
# Azure Key Vault
alias kv-list='az keyvault secret list --vault-name kv-assetmgmt-8wiskw'
alias kv-show='az keyvault secret show --vault-name kv-assetmgmt-8wiskw --name'
alias kv-set='az keyvault secret set --vault-name kv-assetmgmt-8wiskw --name'

# Kubernetes
alias k='kubectl'
alias kgp='kubectl get pods'
alias kgs='kubectl get secret'
alias kgsp='kubectl get secretproviderclass'
alias kdp='kubectl describe pod'
alias kds='kubectl describe secret'
alias klogs='kubectl logs'

# Environment-specific
alias k-dev='kubectl -n development'
alias k-prod='kubectl -n production'

# Quick checks
alias check-auth0='kubectl get secretproviderclass azure-auth0-secrets -n development && kubectl get secretproviderclass azure-auth0-secrets -n production'
alias check-csi='kubectl get pods -n kube-system -l app=secrets-store-csi-driver'
```

---

## 📞 Support Workflow

```
1. Check this Quick Reference
   ↓
2. Review Operations Runbook
   ↓
3. Check CSI driver logs
   ↓
4. Contact DevOps Team
   ↓
5. Escalate to On-Call (if P1/P2)
```

---

**Print this page and keep it handy for quick reference!**

**Last Updated:** 2025-10-16  
**Maintained By:** DevOps Team