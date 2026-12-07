# Azure Key Vault Auth0 Integration - Operations Runbook

**Document Version:** 1.0  
**Last Updated:** 2025-10-16  
**Audience:** DevOps Engineers, SREs, Operations Team  
**Status:** PRODUCTION READY

---

## Table of Contents

1. [Overview](#overview)
2. [Daily Operations](#daily-operations)
3. [Secret Rotation](#secret-rotation)
4. [Adding New Secrets](#adding-new-secrets)
5. [Updating Existing Secrets](#updating-existing-secrets)
6. [Verifying Secret Sync](#verifying-secret-sync)
7. [Troubleshooting Secret Mounting](#troubleshooting-secret-mounting)
8. [Emergency Rollback](#emergency-rollback)
9. [Monitoring and Alerting](#monitoring-and-alerting)
10. [Incident Response](#incident-response)

---

## Overview

This runbook provides step-by-step procedures for day-to-day operations of the Azure Key Vault Auth0 integration. All procedures assume you have the necessary access rights and tools installed.

### Prerequisites

- Azure CLI installed and configured
- kubectl configured for AKS cluster access
- Access to Azure Key Vault: `kv-assetmgmt-8wiskw`
- Access to GitLab CI/CD pipelines

### Key Information

| Item | Value |
|------|-------|
| Key Vault Name | `kv-assetmgmt-8wiskw` |
| Tenant ID | `76015437-c81b-4212-bb16-d81ed693aa5f` |
| Managed Identity Client ID | `acfd2886-b345-4b7a-a674-ab1b83980d29` |
| SecretProviderClass Name | `azure-auth0-secrets` |
| Kubernetes Secret Name | `auth0-secret` |
| Environments | `development`, `production` |

---

## Daily Operations

### Health Check Routine

Run these checks daily or as part of your monitoring routine:

```bash
#!/bin/bash
# daily-health-check.sh

echo "=== Azure Key Vault Auth0 Integration Health Check ==="
echo ""

# 1. Check CSI Driver Pods
echo "1. Checking CSI Driver pods..."
kubectl get pods -n kube-system -l app=secrets-store-csi-driver --no-headers | \
  awk '{if ($3 != "Running") print "⚠️  WARNING: Pod " $1 " is " $3; else print "✓ " $1 " is healthy"}'

# 2. Check Azure Provider Pods
echo ""
echo "2. Checking Azure Provider pods..."
kubectl get pods -n kube-system -l app=secrets-store-provider-azure --no-headers | \
  awk '{if ($3 != "Running") print "⚠️  WARNING: Pod " $1 " is " $3; else print "✓ " $1 " is healthy"}'

# 3. Check SecretProviderClass
echo ""
echo "3. Checking SecretProviderClass resources..."
for env in development production; do
  if kubectl get secretproviderclass azure-auth0-secrets -n $env &>/dev/null; then
    echo "✓ SecretProviderClass exists in $env"
  else
    echo "⚠️  WARNING: SecretProviderClass missing in $env"
  fi
done

# 4. Check Kubernetes Secrets
echo ""
echo "4. Checking Kubernetes Secrets..."
for env in development production; do
  if kubectl get secret auth0-secret -n $env &>/dev/null; then
    echo "✓ auth0-secret exists in $env"
  else
    echo "⚠️  WARNING: auth0-secret missing in $env"
  fi
done

# 5. Check Backend Pods
echo ""
echo "5. Checking Backend pods..."
for env in development production; do
  READY=$(kubectl get pods -n $env -l app=asset-mgmt-backend --no-headers 2>/dev/null | \
    awk '{split($2,a,"/"); if (a[1] == a[2]) count++} END {print count+0}')
  TOTAL=$(kubectl get pods -n $env -l app=asset-mgmt-backend --no-headers 2>/dev/null | wc -l)
  if [ "$READY" -eq "$TOTAL" ] && [ "$TOTAL" -gt 0 ]; then
    echo "✓ All backend pods ready in $env ($READY/$TOTAL)"
  else
    echo "⚠️  WARNING: Backend pods not ready in $env ($READY/$TOTAL)"
  fi
done

echo ""
echo "=== Health Check Complete ==="
```

### Viewing Secret Metadata

```bash
# List all Auth0 secrets with metadata
az keyvault secret list \
  --vault-name kv-assetmgmt-8wiskw \
  --query "[?tags.service=='auth0'].{Name:name, Env:tags.environment, Updated:attributes.updated}" \
  -o table

# View specific secret metadata (without value)
az keyvault secret show \
  --vault-name kv-assetmgmt-8wiskw \
  --name auth0-client-secret-development \
  --query "{name:name, tags:tags, updated:attributes.updated, enabled:attributes.enabled}" \
  -o json
```

---

## Secret Rotation

### When to Rotate Secrets

- **Client Secrets**: Every 180 days (policy-enforced)
- **After Security Incident**: Immediately
- **Personnel Changes**: When team members with access leave
- **Compliance Requirements**: As per organizational policy

### Rotation Procedure

#### Step 1: Generate New Secret in Auth0

```bash
# 1. Log in to Auth0 Dashboard
# 2. Navigate to Applications > [Your Application]
# 3. Go to Settings > Advanced Settings > Credentials
# 4. Click "Rotate" next to Client Secret
# 5. Copy the new client secret
```

#### Step 2: Update Key Vault

```bash
# Set variables
ENVIRONMENT="development"  # or "production"
KEYVAULT_NAME="kv-assetmgmt-8wiskw"
SECRET_NAME="auth0-client-secret-${ENVIRONMENT}"

# Update secret in Key Vault
az keyvault secret set \
  --vault-name "$KEYVAULT_NAME" \
  --name "$SECRET_NAME" \
  --value "<NEW_SECRET_VALUE>" \
  --tags \
    environment="$ENVIRONMENT" \
    category="authentication" \
    service="auth0" \
    rotation-policy="180-days" \
    rotated-date="$(date -u +%Y-%m-%d)" \
    rotated-by="$USER" \
  --output none

echo "✓ Secret updated in Key Vault"
```

#### Step 3: Verify Secret Update

```bash
# Verify secret was updated
az keyvault secret show \
  --vault-name "$KEYVAULT_NAME" \
  --name "$SECRET_NAME" \
  --query "{name:name, updated:attributes.updated, tags:tags}" \
  -o json
```

#### Step 4: Trigger Secret Sync

Secrets sync automatically every 2 minutes, but you can force immediate sync by restarting pods:

```bash
# Restart backend deployment to pick up new secret
kubectl rollout restart deployment/backend-deployment -n $ENVIRONMENT

# Wait for rollout to complete
kubectl rollout status deployment/backend-deployment -n $ENVIRONMENT

# Verify pods are running
kubectl get pods -n $ENVIRONMENT -l app=asset-mgmt-backend
```

#### Step 5: Verify Application Functionality

```bash
# Check backend logs for Auth0 initialization
POD_NAME=$(kubectl get pods -n $ENVIRONMENT -l app=asset-mgmt-backend -o jsonpath='{.items[0].metadata.name}')
kubectl logs -n $ENVIRONMENT $POD_NAME --tail=50 | grep -i auth0

# Test Auth0 authentication (use appropriate test endpoint)
# curl -X POST https://your-domain/api/auth/login -d '{"username":"test","password":"test"}'
```

#### Step 6: Document Rotation

```bash
# Add rotation record to Key Vault secret tags
az keyvault secret set \
  --vault-name "$KEYVAULT_NAME" \
  --name "$SECRET_NAME" \
  --value "<SAME_SECRET_VALUE>" \
  --tags \
    environment="$ENVIRONMENT" \
    category="authentication" \
    service="auth0" \
    rotation-policy="180-days" \
    last-rotated="$(date -u +%Y-%m-%d)" \
    next-rotation="$(date -u -d '+180 days' +%Y-%m-%d)" \
    rotated-by="$USER" \
  --output none
```

### Rotation Checklist

- [ ] New secret generated in Auth0
- [ ] Old secret still valid (for rollback)
- [ ] New secret updated in Key Vault
- [ ] Secret tags updated with rotation date
- [ ] Pods restarted to pick up new secret
- [ ] Application functionality verified
- [ ] No errors in application logs
- [ ] Old secret can be revoked in Auth0 (after 24h grace period)
- [ ] Rotation documented in change log

---

## Adding New Secrets

### Procedure for Adding New Auth0 Secrets

If you need to add a new Auth0 secret (e.g., for a new environment or service):

#### Step 1: Add Secret to Key Vault

```bash
# Set variables
ENVIRONMENT="staging"  # new environment
KEYVAULT_NAME="kv-assetmgmt-8wiskw"
SECRET_NAME="auth0-client-secret-${ENVIRONMENT}"
SECRET_VALUE="<your-secret-value>"

# Add secret
az keyvault secret set \
  --vault-name "$KEYVAULT_NAME" \
  --name "$SECRET_NAME" \
  --value "$SECRET_VALUE" \
  --description "Auth0 client secret for $ENVIRONMENT environment" \
  --tags \
    environment="$ENVIRONMENT" \
    category="authentication" \
    service="auth0" \
    rotation-policy="180-days" \
    created-date="$(date -u +%Y-%m-%d)" \
    created-by="$USER" \
  --output none

echo "✓ Secret added to Key Vault"
```

#### Step 2: Update SecretProviderClass

Create or update the SecretProviderClass for the new environment:

```yaml
# Infrastructure/IaC/kubernetes/secrets/secret-provider-class-auth0-staging.yaml
apiVersion: secrets-store.csi.x-k8s.io/v1
kind: SecretProviderClass
metadata:
  name: azure-auth0-secrets
  namespace: staging
spec:
  provider: azure
  parameters:
    usePodIdentity: "false"
    useVMManagedIdentity: "true"
    userAssignedIdentityID: "acfd2886-b345-4b7a-a674-ab1b83980d29"
    keyvaultName: "kv-assetmgmt-8wiskw"
    tenantId: "76015437-c81b-4212-bb16-d81ed693aa5f"
    objects: |
      array:
        - |
          objectName: auth0-domain-staging
          objectType: secret
          objectAlias: AUTH0_DOMAIN
        - |
          objectName: auth0-client-id-staging
          objectType: secret
          objectAlias: AUTH0_CLIENT_ID
        - |
          objectName: auth0-client-secret-staging
          objectType: secret
          objectAlias: AUTH0_CLIENT_SECRET
        # ... add all 6 secrets
  secretObjects:
  - secretName: auth0-secret
    type: Opaque
    data:
    - objectName: AUTH0_DOMAIN
      key: AUTH0_DOMAIN
    # ... add all 6 mappings
```

#### Step 3: Deploy via CI/CD

Commit the changes and let the CI/CD pipeline deploy:

```bash
git add Infrastructure/IaC/kubernetes/secrets/secret-provider-class-auth0-staging.yaml
git commit -m "Add Auth0 secrets for staging environment"
git push origin main
```

#### Step 4: Verify Deployment

```bash
# Check SecretProviderClass
kubectl get secretproviderclass azure-auth0-secrets -n staging

# Check if Kubernetes Secret was created
kubectl get secret auth0-secret -n staging

# Verify secret keys
kubectl get secret auth0-secret -n staging -o jsonpath='{.data}' | jq 'keys'
```

---

## Updating Existing Secrets

### Updating a Secret Value

```bash
# Set variables
ENVIRONMENT="development"
KEYVAULT_NAME="kv-assetmgmt-8wiskw"
SECRET_NAME="auth0-domain-${ENVIRONMENT}"
NEW_VALUE="new-tenant.us.auth0.com"

# Update secret
az keyvault secret set \
  --vault-name "$KEYVAULT_NAME" \
  --name "$SECRET_NAME" \
  --value "$NEW_VALUE" \
  --tags \
    environment="$ENVIRONMENT" \
    category="authentication" \
    service="auth0" \
    updated-date="$(date -u +%Y-%m-%d)" \
    updated-by="$USER" \
  --output none

# Restart pods to pick up new value
kubectl rollout restart deployment/backend-deployment -n $ENVIRONMENT
kubectl rollout restart deployment/celery-worker-deployment -n $ENVIRONMENT
kubectl rollout restart deployment/celery-beat-deployment -n $ENVIRONMENT

# Wait for rollout
kubectl rollout status deployment/backend-deployment -n $ENVIRONMENT
```

### Bulk Update Script

```bash
#!/bin/bash
# bulk-update-auth0-secrets.sh
# Updates all Auth0 secrets for an environment

ENVIRONMENT=$1
KEYVAULT_NAME="kv-assetmgmt-8wiskw"

if [ -z "$ENVIRONMENT" ]; then
  echo "Usage: $0 <environment>"
  exit 1
fi

echo "Updating Auth0 secrets for $ENVIRONMENT..."

# Prompt for new values
read -p "Auth0 Domain: " AUTH0_DOMAIN
read -p "Auth0 Client ID: " AUTH0_CLIENT_ID
read -sp "Auth0 Client Secret: " AUTH0_CLIENT_SECRET
echo ""
read -p "Auth0 API Identifier: " AUTH0_API_IDENTIFIER
read -p "Auth0 Management Client ID: " AUTH0_MANAGEMENT_CLIENT_ID
read -sp "Auth0 Management Client Secret: " AUTH0_MANAGEMENT_CLIENT_SECRET
echo ""

# Update secrets
az keyvault secret set --vault-name "$KEYVAULT_NAME" --name "auth0-domain-${ENVIRONMENT}" --value "$AUTH0_DOMAIN" --output none
az keyvault secret set --vault-name "$KEYVAULT_NAME" --name "auth0-client-id-${ENVIRONMENT}" --value "$AUTH0_CLIENT_ID" --output none
az keyvault secret set --vault-name "$KEYVAULT_NAME" --name "auth0-client-secret-${ENVIRONMENT}" --value "$AUTH0_CLIENT_SECRET" --output none
az keyvault secret set --vault-name "$KEYVAULT_NAME" --name "auth0-api-identifier-${ENVIRONMENT}" --value "$AUTH0_API_IDENTIFIER" --output none
az keyvault secret set --vault-name "$KEYVAULT_NAME" --name "auth0-management-client-id-${ENVIRONMENT}" --value "$AUTH0_MANAGEMENT_CLIENT_ID" --output none
az keyvault secret set --vault-name "$KEYVAULT_NAME" --name "auth0-management-client-secret-${ENVIRONMENT}" --value "$AUTH0_MANAGEMENT_CLIENT_SECRET" --output none

echo "✓ All secrets updated"
echo "Restarting pods..."

kubectl rollout restart deployment/backend-deployment -n $ENVIRONMENT
kubectl rollout restart deployment/celery-worker-deployment -n $ENVIRONMENT
kubectl rollout restart deployment/celery-beat-deployment -n $ENVIRONMENT

echo "✓ Complete"
```

---

## Verifying Secret Sync

### Check Secret Sync Status

```bash
# Function to check secret sync
check_secret_sync() {
  local environment=$1
  local pod_name=$(kubectl get pods -n $environment -l app=asset-mgmt-backend -o jsonpath='{.items[0].metadata.name}')
  
  echo "Checking secret sync for $environment..."
  
  # Check if secrets are mounted
  echo "1. Checking mounted secrets..."
  kubectl exec -n $environment $pod_name -- ls -la /mnt/secrets-store 2>/dev/null
  
  # Check Kubernetes Secret
  echo ""
  echo "2. Checking Kubernetes Secret..."
  kubectl get secret auth0-secret -n $environment -o jsonpath='{.data}' | jq 'keys'
  
  # Check environment variables
  echo ""
  echo "3. Checking environment variables..."
  kubectl exec -n $environment $pod_name -- env | grep AUTH0 | cut -d'=' -f1
  
  echo ""
  echo "✓ Secret sync check complete for $environment"
}

# Run for both environments
check_secret_sync development
echo ""
check_secret_sync production
```

### Verify Secret Values Match

```bash
# Compare Key Vault secret with mounted secret (development only!)
ENVIRONMENT="development"
SECRET_NAME="auth0-domain-${ENVIRONMENT}"
POD_NAME=$(kubectl get pods -n $ENVIRONMENT -l app=asset-mgmt-backend -o jsonpath='{.items[0].metadata.name}')

# Get value from Key Vault
KV_VALUE=$(az keyvault secret show --vault-name kv-assetmgmt-8wiskw --name $SECRET_NAME --query "value" -o tsv)

# Get value from pod
POD_VALUE=$(kubectl exec -n $ENVIRONMENT $POD_NAME -- cat /mnt/secrets-store/AUTH0_DOMAIN)

# Compare
if [ "$KV_VALUE" == "$POD_VALUE" ]; then
  echo "✓ Secret values match"
else
  echo "⚠️  WARNING: Secret values do not match!"
  echo "Key Vault: $KV_VALUE"
  echo "Pod: $POD_VALUE"
fi
```

---

## Troubleshooting Secret Mounting

### Issue: Secrets Not Mounting

#### Diagnosis Steps

```bash
# 1. Check pod status
kubectl get pods -n development -l app=asset-mgmt-backend

# 2. Check pod events
kubectl describe pod <pod-name> -n development | grep -A 20 "Events:"

# 3. Check CSI driver logs
kubectl logs -n kube-system -l app=secrets-store-csi-driver --tail=100 | grep -i error

# 4. Check Azure provider logs
kubectl logs -n kube-system -l app=secrets-store-provider-azure --tail=100 | grep -i error

# 5. Check SecretProviderClass
kubectl describe secretproviderclass azure-auth0-secrets -n development
```

#### Common Fixes

**Fix 1: Restart CSI Driver**
```bash
# Restart CSI driver pods
kubectl rollout restart daemonset/csi-secrets-store -n kube-system
kubectl rollout restart daemonset/csi-secrets-store-provider-azure -n kube-system

# Wait for restart
kubectl rollout status daemonset/csi-secrets-store -n kube-system
```

**Fix 2: Recreate Pod**
```bash
# Delete pod to force recreation
kubectl delete pod <pod-name> -n development

# Wait for new pod
kubectl wait --for=condition=Ready pod -l app=asset-mgmt-backend -n development --timeout=120s
```

**Fix 3: Verify Managed Identity**
```bash
# Check if managed identity has Key Vault access
az keyvault show --name kv-assetmgmt-8wiskw \
  --query "properties.accessPolicies[?objectId=='<managed-identity-object-id>']"

# If missing, add access policy
az keyvault set-policy \
  --name kv-assetmgmt-8wiskw \
  --object-id <managed-identity-object-id> \
  --secret-permissions get list
```

### Issue: Kubernetes Secret Not Created

```bash
# Check if SecretProviderClass has secretObjects defined
kubectl get secretproviderclass azure-auth0-secrets -n development -o yaml | grep -A 20 "secretObjects:"

# If missing, update SecretProviderClass via CI/CD pipeline

# Force secret creation by restarting pod
kubectl rollout restart deployment/backend-deployment -n development
```

---

## Emergency Rollback

### Scenario: New Secret Causes Application Failure

#### Immediate Actions

```bash
# 1. Identify the problematic secret
ENVIRONMENT="production"
SECRET_NAME="auth0-client-secret-${ENVIRONMENT}"

# 2. Get previous secret version
az keyvault secret list-versions \
  --vault-name kv-assetmgmt-8wiskw \
  --name $SECRET_NAME \
  --query "[].{Version:id, Updated:attributes.updated}" \
  -o table

# 3. Rollback to previous version
PREVIOUS_VERSION="<version-id-from-above>"
az keyvault secret set-version \
  --vault-name kv-assetmgmt-8wiskw \
  --name $SECRET_NAME \
  --version $PREVIOUS_VERSION

# 4. Restart pods immediately
kubectl rollout restart deployment/backend-deployment -n $ENVIRONMENT
kubectl rollout restart deployment/celery-worker-deployment -n $ENVIRONMENT
kubectl rollout restart deployment/celery-beat-deployment -n $ENVIRONMENT

# 5. Monitor rollout
kubectl rollout status deployment/backend-deployment -n $ENVIRONMENT

# 6. Verify application health
kubectl get pods -n $ENVIRONMENT -l app=asset-mgmt-backend
```

#### Post-Rollback Actions

1. **Investigate Root Cause**
   ```bash
   # Check application logs
   kubectl logs -n $ENVIRONMENT deployment/backend-deployment --tail=200
   
   # Check for Auth0 errors
   kubectl logs -n $ENVIRONMENT deployment/backend-deployment --tail=200 | grep -i "auth0\|authentication\|unauthorized"
   ```

2. **Document Incident**
   - Record what went wrong
   - Document rollback steps taken
   - Note time to recovery
   - Identify preventive measures

3. **Test Fix in Development**
   - Apply fix to development environment first
   - Verify functionality
   - Only then apply to production

### Complete Rollback Procedure

```bash
#!/bin/bash
# emergency-rollback.sh
# Complete rollback of Auth0 secrets to previous version

ENVIRONMENT=$1

if [ -z "$ENVIRONMENT" ]; then
  echo "Usage: $0 <environment>"
  exit 1
fi

echo "⚠️  EMERGENCY ROLLBACK for $ENVIRONMENT"
echo "This will rollback all Auth0 secrets to their previous versions"
read -p "Continue? (yes/no): " CONFIRM

if [ "$CONFIRM" != "yes" ]; then
  echo "Rollback cancelled"
  exit 0
fi

KEYVAULT_NAME="kv-assetmgmt-8wiskw"
SECRETS=(
  "auth0-domain-${ENVIRONMENT}"
  "auth0-client-id-${ENVIRONMENT}"
  "auth0-client-secret-${ENVIRONMENT}"
  "auth0-api-identifier-${ENVIRONMENT}"
  "auth0-management-client-id-${ENVIRONMENT}"
  "auth0-management-client-secret-${ENVIRONMENT}"
)

echo "Rolling back secrets..."
for SECRET in "${SECRETS[@]}"; do
  echo "  - $SECRET"
  # Get previous version (second in list)
  PREV_VERSION=$(az keyvault secret list-versions \
    --vault-name $KEYVAULT_NAME \
    --name $SECRET \
    --query "[1].id" -o tsv)
  
  if [ -n "$PREV_VERSION" ]; then
    az keyvault secret set-version \
      --vault-name $KEYVAULT_NAME \
      --name $SECRET \
      --version $(basename $PREV_VERSION) \
      --output none
    echo "    ✓ Rolled back"
  else
    echo "    ⚠️  No previous version found"
  fi
done

echo ""
echo "Restarting all deployments..."
kubectl rollout restart deployment/backend-deployment -n $ENVIRONMENT
kubectl rollout restart deployment/celery-worker-deployment -n $ENVIRONMENT
kubectl rollout restart deployment/celery-beat-deployment -n $ENVIRONMENT

echo ""
echo "Waiting for rollout to complete..."
kubectl rollout status deployment/backend-deployment -n $ENVIRONMENT

echo ""
echo "✓ Rollback complete"
echo "Please verify application functionality"
```

---

## Monitoring and Alerting

### Recommended Alerts

#### 1. Secret Expiration Alert

```bash
# Check for secrets expiring in next 30 days
az keyvault secret list \
  --vault-name kv-assetmgmt-8wiskw \
  --query "[?tags.service=='auth0' && tags.'rotation-policy'=='180-days'].{Name:name, Updated:attributes.updated}" \
  -o json | jq -r '.[] | select((.Updated | fromdateiso8601) < (now - 150*86400)) | .Name'
```

**Alert Condition:** Any Auth0 secret older than 150 days  
**Action:** Schedule secret rotation

#### 2. Secret Access Failure Alert

Monitor Azure Key Vault diagnostic logs for failed access attempts:

```kusto
AzureDiagnostics
| where ResourceProvider == "MICROSOFT.KEYVAULT"
| where OperationName == "SecretGet"
| where ResultSignature == "Unauthorized"
| where TimeGenerated > ago(1h)
| summarize Count=count() by CallerIPAddress, Resource
```

**Alert Condition:** More than 5 unauthorized access attempts in 1 hour  
**Action:** Investigate potential security breach

#### 3. CSI Driver Pod Failure Alert

```bash
# Check CSI driver pod health
kubectl get pods -n kube-system -l app=secrets-store-csi-driver \
  --field-selector=status.phase!=Running
```

**Alert Condition:** Any CSI driver pod not in Running state  
**Action:** Restart CSI driver daemonset

#### 4. Secret Sync Failure Alert

Monitor pod events for secret mounting failures:

```bash
kubectl get events -n production \
  --field-selector involvedObject.kind=Pod,reason=FailedMount \
  --sort-by='.lastTimestamp'
```

**Alert Condition:** FailedMount events related to secrets-store  
**Action:** Check CSI driver logs and Key Vault access

### Monitoring Dashboard Metrics

Create a dashboard with these metrics:

1. **Secret Age**: Days since last rotation
2. **Secret Access Count**: Number of secret retrievals per hour
3. **CSI Driver Health**: Pod status and restart count
4. **Secret Sync Latency**: Time from Key Vault update to pod availability
5. **Failed Mount Count**: Number of failed secret mount attempts

---

## Incident Response

### Severity Levels

| Severity | Description | Response Time | Example |
|----------|-------------|---------------|---------|
| **P1 - Critical** | Production down, Auth0 authentication failing | 15 minutes | Invalid client secret in production |
| **P2 - High** | Degraded service, some users affected | 1 hour | Secret sync delays |
| **P3 - Medium** | Non-critical issue, workaround available | 4 hours | Development secret expired |
| **P4 - Low** | Informational, no immediate impact | 24 hours | Secret rotation reminder |

### P1 Incident Response Procedure

```bash
# 1. Acknowledge incident
echo "P1 INCIDENT: Auth0 authentication failure in production"
echo "Time: $(date -u)"

# 2. Check current secret status
az keyvault secret show \
  --vault-name kv-assetmgmt-8wiskw \
  --name auth0-client-secret-production \
  --query "{enabled:attributes.enabled, updated:attributes.updated}"

# 3. Check pod status
kubectl get pods -n production -l app=asset-mgmt-backend

# 4. Check recent logs
kubectl logs -n production deployment/backend-deployment --tail=100 | grep -i "auth0\|error"

# 5. If secret is invalid, rollback immediately
./emergency-rollback.sh production

# 6. Verify service restoration
# Test authentication endpoint
# Check application logs

# 7. Document incident
# Create incident report
# Update runbook with lessons learned
```

### Communication Template

```
INCIDENT ALERT: Azure Key Vault Auth0 Integration

Severity: [P1/P2/P3/P4]
Environment: [development/production]
Impact: [Description of impact]
Start Time: [UTC timestamp]

Current Status:
- [Status update]

Actions Taken:
1. [Action 1]
2. [Action 2]

Next Steps:
- [Next step 1]
- [Next step 2]

ETA for Resolution: [Time estimate]

Incident Commander: [Name]
```

---

## Appendix: Useful Scripts

### Script: Check Secret Rotation Status

```bash
#!/bin/bash
# check-rotation-status.sh

KEYVAULT_NAME="kv-assetmgmt-8wiskw"
DAYS_WARNING=30

echo "Auth0 Secret Rotation Status"
echo "============================="
echo ""

az keyvault secret list \
  --vault-name $KEYVAULT_NAME \
  --query "[?tags.service=='auth0'].{Name:name, Env:tags.environment, Updated:attributes.updated}" \
  -o json | jq -r '.[] | "\(.Name)|\(.Env)|\(.Updated)"' | \
while IFS='|' read -r name env updated; do
  days_old=$(( ($(date +%s) - $(date -d "$updated" +%s)) / 86400 ))
  
  if [ $days_old -gt 150 ]; then
    echo "🔴 $name ($env) - $days_old days old - ROTATION REQUIRED"
  elif [ $days_old -gt 120 ]; then
    echo "🟡 $name ($env) - $days_old days old - Rotation recommended"
  else
    echo "🟢 $name ($env) - $days_old days old - OK"
  fi
done
```

### Script: Verify All Secrets

```bash
#!/bin/bash
# verify-all-secrets.sh

KEYVAULT_NAME="kv-assetmgmt-8wiskw"

for ENV in development production; do
  echo "Verifying $ENV secrets..."
  
  SECRETS=(
    "auth0-domain-${ENV}"
    "auth0-client-id-${ENV}"
    "auth0-client-secret-${ENV}"
    "auth0-api-identifier-${ENV}"
    "auth0-management-client-id-${ENV}"
    "auth0-management-client-secret-${ENV}"
  )
  
  for SECRET in "${SECRETS[@]}"; do
    if az keyvault secret show --vault-name $KEYVAULT_NAME --name $SECRET &>/dev/null; then
      echo "  ✓ $SECRET"
    else
      echo "  ✗ $SECRET - MISSING!"
    fi
  done
  echo ""
done
```

---

## Related Documentation

- [Setup Guide](./azure-keyvault-auth0-setup-guide.md) - Initial implementation guide
- [Quick Reference](./azure-keyvault-auth0-quick-reference.md) - Common commands
- [Integration Plan](./azure-keyvault-integration-plan.md) - Overall strategy

---

## Change Log

| Date | Version | Changes | Author |
|------|---------|---------|--------|
| 2025-10-16 | 1.0 | Initial operations runbook | DevOps Team |

---

**Document Maintained By:** DevOps Team  
**Last Reviewed:** 2025-10-16  
**Next Review:** 2025-11-16  
**On-Call Contact:** See PagerDuty rotation