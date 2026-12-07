### Step 1: Deploy Backup System

```bash
# Deploy backup CronJob
kubectl apply -f Infrastructure/IaC/kubernetes/databases/postgres-backup-cronjob.yaml

# Verify CronJob is created
kubectl get cronjob -n production
kubectl describe cronjob postgres-backup -n production
```

### Step 2: Test Backup System

```bash
# Run manual backup job
kubectl apply -f Infrastructure/IaC/kubernetes/databases/postgres-backup-cronjob.yaml
# Look for the manual backup job section

# Check job status
kubectl get jobs -n production -l app=postgres-backup
kubectl logs -n production job/postgres-manual-backup
```

## Operations

### Manual Backup

```bash
# Create a manual backup job
kubectl create job --from=cronjob/postgres-backup postgres-backup-manual -n production

# Check backup status
kubectl logs -n production job/postgres-backup-manual
```

### List Available Backups

```bash
# List all backups in Azure Blob Storage
az storage blob list \
  --account-name <storage-account-name> \
  --account-key <storage-account-key> \
  --container-name backups \
  --prefix "postgres/" \
  --output table
```

### Restore from Backup

1. Edit [`postgres-restore-job.yaml`](postgres-restore-job.yaml:77) and set the `BACKUP_FILE` environment variable
2. Deploy the restore job:

```bash
# Update BACKUP_FILE in the YAML first
kubectl apply -f Infrastructure/IaC/kubernetes/databases/postgres-restore-job.yaml

# Monitor restore progress
kubectl logs -n production job/postgres-restore -f
```

### Monitor Backup Jobs

```bash
# Check CronJob status
kubectl get cronjob postgres-backup -n production

# View recent job history
kubectl get jobs -n production -l app=postgres-backup

# Check logs of latest backup
kubectl logs -n production $(kubectl get pods -n production -l app=postgres-backup --sort-by=.metadata.creationTimestamp -o jsonpath='{.items[-1].metadata.name}')
```

## Security Considerations

1. **Secrets Management**: Azure Storage keys are stored in Kubernetes secrets
2. **Network Security**: Backups use private Azure Storage container
3. **Access Control**: Only backup pods have access to storage credentials
4. **Encryption**: Data is encrypted in transit and at rest in Azure Storage

## Monitoring and Alerts

Consider setting up alerts for:
- Failed backup jobs
- PVC storage usage
- PostgreSQL pod health
- Azure Storage availability

## Cost Optimization

- **Storage Class**: Using `managed-csi` for cost-effective persistent storage
- **Backup Retention**: Automatically deletes old backups (keeps last 10)
- **Compression**: Backups are gzip compressed to reduce storage costs
- **Schedule**: 3-day interval balances data protection with storage costs

## Next Steps Recommendations

1. **Immediate Actions**:
   - Deploy the PVC-enabled PostgreSQL deployment
   - Configure Azure Storage secrets
   - Test manual backup

2. **Monitoring Setup**:
   - Configure alerts for backup failures
   - Set up storage usage monitoring
   - Implement database health checks

3. **Security Enhancements**:
   - Consider using Azure Key Vault for secret management
   - Implement backup encryption at application level
   - Set up network policies for database access

4. **Disaster Recovery**:
   - Document restore procedures
   - Test restore process regularly
   - Consider cross-region backup replication for production

5. **Performance Optimization**:
   - Monitor PVC performance
   - Consider using Premium SSD for production workloads
   - Implement connection pooling if needed