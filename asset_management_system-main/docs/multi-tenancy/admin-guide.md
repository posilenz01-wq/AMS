# Admin Guide - Multi-Tenant Operations

## Table of Contents

1. [Admin Portal Overview](#admin-portal-overview)
2. [Tenant Management](#tenant-management)
3. [Provisioning Operations](#provisioning-operations)
4. [User Management](#user-management)
5. [System Monitoring](#system-monitoring)
6. [Maintenance Tasks](#maintenance-tasks)
7. [Troubleshooting](#troubleshooting)

---

## Admin Portal Overview

### Access Requirements

**Prerequisites:**
- Super Admin account in the system
- Auth0 admin permissions
- VPN access (if required)
- Multi-factor authentication enabled

**Login Process:**
1. Navigate to `https://admin.yourapp.com`
2. Authenticate via Auth0
3. Complete MFA verification
4. Access admin dashboard

### Dashboard Overview

The admin dashboard provides:
- **System Overview**: Total tenants, active users, system health
- **Recent Activity**: Latest provisioning operations, user actions
- **Alerts**: Failed provisioning, system issues, capacity warnings
- **Quick Actions**: Create tenant, retry provisioning, system maintenance

---

## Tenant Management

### 1. Creating New Tenants

#### Via Admin Portal UI

1. **Navigate** to `Tenants > Create New Tenant`

2. **Fill Organization Details**:
   ```
   Organization Name: Acme Corporation
   Slug: acme-corp
   Description: Leading provider of innovative solutions
   Contact Email: info@acme.com
   Contact Phone: +1-555-0123
   ```

3. **Configure Infrastructure**:
   ```
   Cloud Provider: Azure
   Region: East US
   Database SKU: GP_Standard_D2s_v3
   Storage Size: 128 GB
   Backup Retention: 14 days
   ```

4. **Setup Admin User**:
   ```
   Email: admin@acme.com
   First Name: John
   Last Name: Doe
   Password: [Auto-generated or manual]
   Phone: +1-555-0124
   ```

5. **Review and Create** - System will start provisioning automatically

#### Via API/CLI

```bash

# Using REST API
curl -X POST "https://admin-api.yourapp.com/api/multi-tenancy/organizations/" \
  -H "Authorization: Bearer $ADMIN_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "organization": {
      "name": "Acme Corporation",
      "slug": "acme-corp"
    },
    "admin": {
      "email": "admin@acme.com",
      "first_name": "John",
      "last_name": "Doe"
    }
  }'
```

### 2. Managing Existing Tenants

#### Tenant List View

**Filters Available:**
- Status: Active, Inactive, Provisioning, Failed
- Created Date Range
- Cloud Provider
- Subscription Plan
- Search by name/slug/email

**Bulk Operations:**
- Activate/Deactivate tenants
- Retry failed provisioning
- Update subscription plans
- Export tenant data

#### Tenant Detail View

**Information Displayed:**
- Organization details and metadata
- Provisioning status and history
- Infrastructure configuration
- Admin users and permissions
- Usage statistics and metrics
- Audit logs and activities

**Available Actions:**
- Edit organization details
- Manage admin users
- Retry provisioning steps
- View infrastructure resources
- Download audit logs
- Suspend/Activate tenant

### 3. Tenant Configuration Updates

#### Organization Details
```python
# Update organization information
organization = ClientOrganization.objects.get(slug='acme-corp')
organization.name = "Acme Corporation Ltd"
organization.contact_email = "support@acme.com"
organization.description = "Updated description"
organization.save()
```

#### Infrastructure Configuration
```python
# Update infrastructure settings
infra_provider = organization.infra_provider
current_config = infra_provider.get_resource('database')
current_config.update({
    'compute_sku': 'GP_Standard_D4s_v3',  # Upgrade SKU
    'storage_quota_gb': 256,              # Increase storage
})
infra_provider.set_resource('database', current_config)
infra_provider.save()
```

---

## Provisioning Operations

### 1. Understanding Provisioning Status

#### Status Definitions

| Status | Description | Actions Available |
|--------|-------------|-------------------|
| `pending` | Waiting to start | Cancel, Start |
| `in_progress` | Currently provisioning | Monitor, Cancel |
| `completed` | Successfully provisioned | View details, Modify |
| `failed` | Provisioning failed | Retry, View errors |
| `cancelled` | Manually cancelled | Restart |

#### Provisioning Steps

1. **AP Tenant Creation** - Auth0 organization setup
2. **Database Creation** - Cloud database provisioning
3. **Storage Creation** - Cloud storage account setup  
4. **Schema Setup** - Initial database schema application
5. **Migration** - Apply Django migrations
6. **Tenant Setup** - Configure tenant-specific data
7. **Post-Setup Jobs** - Final configuration tasks

### 3. Handling Failed Provisioning

#### Common Failure Scenarios

1. **Auth0 API Rate Limits**
   - **Symptoms**: `ap_tenant_creation` step fails
   - **Resolution**: Wait and retry, check Auth0 quotas

2. **Cloud Resource Quota Exceeded**
   - **Symptoms**: `database_creation` or `storage_creation` fails
   - **Resolution**: Request quota increase, use different region

3. **Network Connectivity Issues**
   - **Symptoms**: Timeouts during resource creation
   - **Resolution**: Check VNet/VPC configuration, retry

4. **Database Connection Failures**
   - **Symptoms**: `schema_setup` or `migration` fails
   - **Resolution**: Verify database credentials, check firewall rules

#### Retry Operations

**Via Admin Portal:**
1. Navigate to tenant details
2. Go to "Provisioning" tab
3. Click "Retry Failed Steps"
4. Select specific steps or retry all
5. Monitor progress in real-time

---

## User Management

### 1. Admin User Management

#### Creating Admin Users

**Prerequisites:**
- Valid email address
- Organization must be active
- Super admin permissions

**Process:**
1. Navigate to `Tenants > [Tenant Name] > Admin Users`
2. Click "Add Admin User"
3. Fill user details:
   ```
   Email: newadmin@acme.com
   First Name: Jane
   Last Name: Smith
   Phone: +1-555-0125
   Role: Admin (default)
   ```
4. System sends invitation email
5. User completes registration via Auth0

#### Managing Existing Admins

**Available Operations:**
- Deactivate/Reactivate users
- Reset passwords
- Resend invitations
- Update user details
- View login history
- Manage permissions

**Bulk Operations:**
- Export user lists
- Bulk deactivation
- Mass permission updates

### 2. Tenant User Overview

#### Cross-Tenant User Analytics

Access: `Users > Analytics Dashboard`

**Metrics Available:**
- Total users per tenant
- Active/inactive user counts
- Login frequency and patterns
- Role distribution
- Permission usage statistics

**Reports:**
- User activity reports
- Security compliance reports
- Access pattern analysis
- Role effectiveness metrics

### 3. Permission Management

#### System-wide Permissions

```python
# Sync permissions across all tenants
python manage.py ams_permission_sync
```

---

## System Monitoring

### 1. Health Check Dashboard

#### System Health Indicators

Access: `System > Health Dashboard`

**Key Metrics:**
- **System Status**: Overall health score
- **Database Status**: Admin and tenant DB health
- **Cache Status**: Redis cluster health  
- **Queue Status**: Celery worker availability
- **External Services**: Auth0, cloud provider APIs

**Alert Levels:**
- 🟢 **Healthy**: All systems operational
- 🟡 **Warning**: Minor issues, degraded performance
- 🔴 **Critical**: System failure, immediate attention needed

#### Infrastructure Monitoring

**Celery Monitoring:**
```bash
# Check worker status
celery -A asset_management_system inspect active

# Monitor queue lengths  
celery -A asset_management_system inspect reserved

# Check task failure rates
celery -A asset_management_system events
```

---

## Troubleshooting

### 1. Common Issues

#### Authentication Problems

**Issue**: Admin users cannot log in
**Symptoms**: Auth0 errors, permission denied
**Diagnosis:**
1. Check Auth0 user status
2. Verify organization membership  
3. Check role assignments
4. Review application permissions

**Resolution:**
```bash
```

#### Provisioning Stuck

**Issue**: Provisioning appears to hang
**Symptoms**: Status shows "in_progress" for > 30 minutes
**Diagnosis:**
1. Check Celery worker status
2. Review provisioning task logs
3. Verify cloud provider API status
4. Check network connectivity

**Resolution:**
```bash
```

#### Database Connection Issues

**Issue**: Cannot connect to tenant databases
**Symptoms**: Connection timeouts, authentication failures
**Diagnosis:**
1. Test database connectivity
2. Check credentials in Key Vault
3. Verify firewall rules
4. Review connection string format

**Resolution:**
```bash
```

### 2. Emergency Procedures

#### System-wide Outage

**Immediate Actions:**
1. Check external dependencies (Auth0, cloud providers)
2. Verify database connectivity
3. Check application server status
4. Review recent deployments

**Recovery Steps:**
1. Identify root cause
2. Implement immediate fix or rollback
3. Restore service gradually
4. Communicate with affected customers
5. Conduct post-incident review

### 3. Support Escalation

#### When to Escalate

- Security incidents or data breaches
- Multi-tenant system failures
- Data corruption or loss
- Performance degradation affecting multiple tenants
- Infrastructure provider outages

#### Escalation Contacts

1. **Technical Lead**: Critical system issues
2. **Security Team**: Security incidents  
3. **Infrastructure Team**: Cloud provider issues
4. **Customer Success**: Customer communication
5. **Executive Team**: Business impact assessment

---


*For technical implementation details, see the [Developer Guide](./developer-guide.md) and [API Reference](./api/).*