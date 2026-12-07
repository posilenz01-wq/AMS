# Production-Grade Terraform Integration Architecture

## Overview

This document outlines the recommended production approach for tenant provisioning using industry-standard practices instead of direct subprocess calls.

## Architecture Options

### Option 1: Terraform Cloud/Enterprise (Recommended)

**Benefits:**
- ✅ Proper state management
- ✅ Concurrent execution handling
- ✅ Audit trails and compliance
- ✅ Policy as Code (Sentinel)
- ✅ Cost estimation
- ✅ Secure variable management

**Implementation:**
```python
class TerraformCloudProvisioningService:
    def __init__(self):
        self.api_token = settings.TERRAFORM_CLOUD_TOKEN
        self.organization = settings.TERRAFORM_ORGANIZATION
        self.base_url = "https://app.terraform.io/api/v2"
    
    async def provision_tenant(self, tenant: Tenant) -> bool:
        """Provision tenant using Terraform Cloud API"""
        try:
            # 1. Create workspace
            workspace = await self._create_workspace(tenant)
            
            # 2. Upload configuration
            await self._upload_configuration(workspace['id'])
            
            # 3. Set variables
            await self._set_workspace_variables(workspace['id'], tenant)
            
            # 4. Create and apply run
            run = await self._create_run(workspace['id'])
            
            # 5. Monitor run status
            return await self._monitor_run(run['id'], tenant)
            
        except Exception as e:
            logger.error(f"Terraform Cloud provisioning failed: {e}")
            return False
```

### Option 2: Azure Resource Manager (ARM/Bicep)

**Benefits:**
- ✅ Azure-native approach
- ✅ Built-in state management
- ✅ Integrated with Azure RBAC
- ✅ No external dependencies

**Implementation:**
```python
class AzureARMProvisioningService:
    def __init__(self):
        self.credential = DefaultAzureCredential()
        self.resource_client = ResourceManagementClient(
            self.credential, 
            settings.AZURE_SUBSCRIPTION_ID
        )
    
    def provision_tenant(self, tenant: Tenant) -> bool:
        """Provision using ARM templates"""
        try:
            template = self._load_arm_template(tenant.tier)
            parameters = self._build_parameters(tenant)
            
            # Deploy asynchronously
            deployment_operation = self.resource_client.deployments.begin_create_or_update(
                tenant.resource_group_name,
                f"tenant-{tenant.slug}-{int(time.time())}",
                {
                    'properties': {
                        'mode': DeploymentMode.incremental,
                        'template': template,
                        'parameters': parameters
                    }
                }
            )
            
            # Monitor deployment
            result = deployment_operation.result(timeout=1800)  # 30 minutes
            return result.properties.provisioning_state == 'Succeeded'
            
        except Exception as e:
            logger.error(f"ARM deployment failed: {e}")
            return False
```

### Option 3: Event-Driven with Dedicated Provisioning Service

**Benefits:**
- ✅ Complete separation of concerns
- ✅ Scalable and resilient
- ✅ Can handle complex workflows
- ✅ Easy to monitor and debug

**Architecture:**
```
Backend API → Service Bus → Provisioning Service → Terraform/ARM
     ↓              ↓              ↓                    ↓
Status Updates ← Webhooks ← Status Updates ← Cloud Provider
```

## Migration Plan

### Phase 1: Replace Subprocess Calls (Immediate)
1. Remove direct Terraform subprocess calls
2. Implement Azure ARM template approach
3. Update error handling and logging

### Phase 2: Implement Event-Driven Architecture (Medium-term)
1. Set up Azure Service Bus
2. Create dedicated provisioning service
3. Implement webhook callbacks

### Phase 3: Advanced Features (Long-term)
1. Policy as Code implementation
2. Cost optimization automation
3. Multi-cloud support

## Security Considerations

### Current Issues:
- Subprocess execution in web context
- Terraform state stored locally
- No proper secret management for TF vars

### Recommended Solutions:
- Use managed identities for Azure authentication
- Store Terraform state in Azure Storage with encryption
- Use Azure Key Vault for sensitive variables
- Implement proper RBAC for provisioning operations

## Monitoring and Observability

### Required Metrics:
- Provisioning success/failure rates
- Provisioning duration
- Resource costs per tenant
- Infrastructure drift detection

### Implementation:
```python
class ProvisioningMetrics:
    def __init__(self):
        self.app_insights = ApplicationInsightsClient()
    
    def track_provisioning_start(self, tenant_id: str):
        self.app_insights.track_event(
            'TenantProvisioningStarted',
            {'tenant_id': tenant_id}
        )
    
    def track_provisioning_completion(self, tenant_id: str, duration: int, success: bool):
        self.app_insights.track_event(
            'TenantProvisioningCompleted',
            {
                'tenant_id': tenant_id,
                'duration_seconds': duration,
                'success': success
            }
        )
```

## Conclusion

The current subprocess-based approach should be replaced with one of the production-grade alternatives outlined above. The Azure ARM template approach provides the quickest migration path while maintaining Azure-native benefits.