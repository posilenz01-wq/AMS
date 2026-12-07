# Folder-Based CI/CD Implementation Guide

## Overview

This guide explains how to implement folder-based CI/CD triggering to optimize your deployment pipeline. Instead of building and deploying all services on every change, the system now intelligently detects which folders have changed and only processes the affected components.

## Key Benefits

### 🚀 Performance Improvements
- **Faster Build Times**: Only build what changed
- **Reduced Resource Usage**: Save compute resources and costs
- **Parallel Processing**: Independent builds for frontend and backend
- **Optimized Caching**: Separate cache scopes for each service

### 💰 Cost Optimization
- **Reduced CI/CD Minutes**: Only run necessary jobs
- **Lower Container Registry Usage**: Fewer image pushes
- **Efficient Resource Utilization**: No unnecessary deployments

### 🔧 Better Developer Experience
- **Faster Feedback**: Quicker pipeline completion
- **Clear Change Detection**: See exactly what triggered the build
- **Selective Deployments**: Deploy only what changed

## Implementation Details

### 1. Change Detection System

The workflow uses the [`dorny/paths-filter`](https://github.com/dorny/paths-filter) action to detect changes in specific folders:

```yaml
detect-changes:
  runs-on: ubuntu-latest
  name: Detect Changed Files
  outputs:
    frontend-changed: ${{ steps.changes.outputs.frontend }}
    backend-changed: ${{ steps.changes.outputs.backend }}
    infrastructure-changed: ${{ steps.changes.outputs.infrastructure }}
    docs-changed: ${{ steps.changes.outputs.docs }}
  
  steps:
    - name: Detect changes using paths-filter
      uses: dorny/paths-filter@v2
      id: changes
      with:
        filters: |
          frontend:
            - 'frontend/**'
            - 'frontend/.env*'
            - 'frontend/Dockerfile'
            - 'frontend/package*.json'
          backend:
            - 'backend/**'
            - 'backend/requirements.txt'
            - 'backend/Dockerfile'
            - 'backend/manage.py'
          infrastructure:
            - 'Infrastructure/**'
            - '.github/workflows/**'
            - 'docker-compose.yml'
          docs:
            - 'docs/**'
            - '*.md'
            - 'mkdocs.yml'
```

### 2. Conditional Job Execution

Jobs now run conditionally based on detected changes:

```yaml
build-frontend:
  needs: detect-changes
  if: |
    needs.detect-changes.outputs.frontend-changed == 'true' && 
    (github.ref == 'refs/heads/main' || github.ref == 'refs/heads/develop')

build-backend:
  needs: detect-changes
  if: |
    needs.detect-changes.outputs.backend-changed == 'true' && 
    (github.ref == 'refs/heads/main' || github.ref == 'refs/heads/develop')
```

### 3. Smart Deployment Strategy

The deployment jobs intelligently determine what needs to be deployed:

- **Both Changed**: Deploy both frontend and backend with new images
- **Frontend Only**: Deploy new frontend image, keep existing backend image
- **Backend Only**: Deploy new backend image, keep existing frontend image
- **Infrastructure Only**: Redeploy with existing images (for config changes)

## Usage Scenarios

### Scenario 1: Frontend Changes Only

**Trigger**: Developer modifies `frontend/src/components/Dashboard.tsx`

**Pipeline Behavior**:
1. ✅ `detect-changes` runs and detects frontend changes
2. ❌ `build-backend` is skipped
3. ✅ `build-frontend` builds and pushes new frontend image
4. ✅ `deploy-dev/prod` deploys with new frontend image + existing backend image

**Result**: ~50% faster pipeline execution

### Scenario 2: Backend Changes Only

**Trigger**: Developer modifies `backend/apps/assets/models.py`

**Pipeline Behavior**:
1. ✅ `detect-changes` runs and detects backend changes
2. ✅ `build-backend` builds and pushes new backend image
3. ❌ `build-frontend` is skipped
4. ✅ `deploy-dev/prod` deploys with new backend image + existing frontend image

**Result**: ~50% faster pipeline execution

### Scenario 3: Both Frontend and Backend Changes

**Trigger**: Developer modifies both `frontend/src/api/assets.ts` and `backend/apps/assets/views.py`

**Pipeline Behavior**:
1. ✅ `detect-changes` runs and detects both changes
2. ✅ `build-backend` builds and pushes new backend image
3. ✅ `build-frontend` builds and pushes new frontend image
4. ✅ `deploy-dev/prod` deploys with both new images

**Result**: Same as original pipeline but with better caching

### Scenario 4: Documentation Changes Only

**Trigger**: Developer modifies `docs/api/authentication.md`

**Pipeline Behavior**:
1. ✅ `detect-changes` runs and detects docs changes
2. ❌ All build and deploy jobs are skipped

**Result**: ~90% faster pipeline execution

### Scenario 5: Infrastructure Changes Only

**Trigger**: Developer modifies `Infrastructure/IaC/kubernetes/backend/backend-production.yaml`

**Pipeline Behavior**:
1. ✅ `detect-changes` runs and detects infrastructure changes
2. ❌ Build jobs are skipped (no new images needed)
3. ✅ `deploy-dev/prod` redeploys with existing images

**Result**: ~70% faster pipeline execution

## Configuration Guide

### Path Filters Configuration

You can customize the path filters in the workflow file:

```yaml
filters: |
  frontend:
    - 'frontend/**'           # All frontend files
    - 'frontend/.env*'        # Environment files
    - 'frontend/Dockerfile'   # Docker configuration
    - 'frontend/package*.json' # Dependencies
  backend:
    - 'backend/**'            # All backend files
    - 'backend/requirements.txt' # Python dependencies
    - 'backend/Dockerfile'    # Docker configuration
    - 'backend/manage.py'     # Django management
  infrastructure:
    - 'Infrastructure/**'     # All infrastructure files
    - '.github/workflows/**'  # CI/CD workflows
    - 'docker-compose.yml'    # Docker Compose
  docs:
    - 'docs/**'              # Documentation
    - '*.md'                 # Markdown files
    - 'mkdocs.yml'           # MkDocs config
```

### Adding New Services

To add a new service (e.g., `api-gateway`):

1. **Add to path filters**:
```yaml
api-gateway:
  - 'api-gateway/**'
  - 'api-gateway/Dockerfile'
  - 'api-gateway/package*.json'
```

2. **Add build job**:
```yaml
build-api-gateway:
  needs: detect-changes
  if: |
    needs.detect-changes.outputs.api-gateway-changed == 'true' && 
    (github.ref == 'refs/heads/main' || github.ref == 'refs/heads/develop')
  # ... build steps
```

3. **Update deployment logic**:
```yaml
- name: Determine deployment strategy
  run: |
    # Add api-gateway logic to deployment strategy
```

## Best Practices

### 1. Path Filter Design

**✅ Do:**
- Include all relevant files that should trigger builds
- Use specific patterns to avoid false positives
- Include configuration files (Dockerfile, package.json, requirements.txt)
- Consider transitive dependencies

**❌ Don't:**
- Use overly broad patterns like `**/*`
- Forget to include configuration files
- Overlap patterns between services unnecessarily

### 2. Conditional Logic

**✅ Do:**
- Use clear, readable conditional expressions
- Test conditions thoroughly
- Handle edge cases (e.g., when jobs are skipped)
- Use `always()` function when needed for cleanup jobs

**❌ Don't:**
- Create complex nested conditions
- Forget to handle job dependencies when jobs are skipped
- Assume jobs will always run

### 3. Deployment Strategy

**✅ Do:**
- Preserve existing images when only one service changes
- Use proper image tagging strategies
- Implement rollback mechanisms
- Test deployment strategies thoroughly

**❌ Don't:**
- Always deploy both services
- Use `latest` tags in production
- Skip smoke tests after deployment

### 4. Monitoring and Debugging

**✅ Do:**
- Add logging to show detected changes
- Monitor pipeline performance improvements
- Set up alerts for failed deployments
- Track deployment frequency per service

**❌ Don't:**
- Remove debugging information too early
- Ignore failed conditional jobs
- Skip monitoring of the new workflow

## Migration Strategy

### Phase 1: Parallel Testing
1. Keep existing workflow as `main.yml`
2. Add new workflow as `optimized-ci-cd.yml`
3. Test on feature branches
4. Compare performance metrics

### Phase 2: Gradual Rollout
1. Enable optimized workflow for `develop` branch
2. Monitor for issues
3. Collect performance data
4. Fine-tune path filters

### Phase 3: Full Migration
1. Replace `main.yml` with optimized version
2. Archive old workflow
3. Update documentation
4. Train team on new workflow

## Troubleshooting

### Common Issues

#### 1. Jobs Not Triggering
**Problem**: Expected jobs don't run despite changes
**Solution**: 
- Check path filter patterns
- Verify conditional logic
- Review GitHub Actions logs

#### 2. False Positives
**Problem**: Jobs run when they shouldn't
**Solution**:
- Refine path filter patterns
- Check for overlapping patterns
- Review file change detection

#### 3. Deployment Failures
**Problem**: Deployments fail with mixed image versions
**Solution**:
- Verify image retrieval logic
- Check Kubernetes deployment status
- Ensure proper error handling

### Debugging Commands

```bash
# Check what files changed in a commit
git diff --name-only HEAD~1 HEAD

# Test path filters locally
gh api repos/:owner/:repo/compare/main...feature-branch \
  --jq '.files[].filename'

# Check current deployment images
kubectl get deployment frontend-deployment -n production \
  -o jsonpath='{.spec.template.spec.containers[0].image}'
```

## Performance Metrics

### Expected Improvements

| Scenario | Original Time | Optimized Time | Improvement |
|----------|---------------|----------------|-------------|
| Frontend Only | 15 minutes | 8 minutes | 47% faster |
| Backend Only | 15 minutes | 8 minutes | 47% faster |
| Both Services | 15 minutes | 12 minutes | 20% faster |
| Docs Only | 15 minutes | 2 minutes | 87% faster |
| Infrastructure Only | 15 minutes | 5 minutes | 67% faster |

### Monitoring Queries

```yaml
# GitHub Actions API queries for monitoring
GET /repos/:owner/:repo/actions/runs
  ?branch=main
  &status=completed
  &per_page=100

# Metrics to track:
- Average pipeline duration
- Success rate by job type
- Resource usage per job
- Deployment frequency
```

## Security Considerations

### 1. Conditional Security Scans
- Run security scans only on changed components
- Maintain baseline security for unchanged components
- Consider full scans on schedule

### 2. Secrets Management
- Ensure secrets are available to conditional jobs
- Don't expose sensitive information in logs
- Use environment-specific secrets

### 3. Access Control
- Maintain same access controls for conditional jobs
- Ensure proper approval workflows
- Monitor for bypass attempts

## Future Enhancements

### 1. Advanced Change Detection
- Semantic change detection (API changes, breaking changes)
- Dependency graph analysis
- Impact analysis across services

### 2. Dynamic Scaling
- Auto-scale based on change complexity
- Parallel job execution optimization
- Resource allocation based on change type

### 3. Integration Improvements
- Integration with monitoring systems
- Automated rollback triggers
- Performance analytics dashboard

## Conclusion

Folder-based CI/CD triggering provides significant performance improvements and cost savings while maintaining deployment reliability. The implementation requires careful planning of path filters and conditional logic, but the benefits far outweigh the complexity.

Key success factors:
- Thorough testing of path filters
- Proper handling of edge cases
- Monitoring and continuous improvement
- Team training and documentation

This approach scales well as your application grows and provides a foundation for more advanced CI/CD optimizations.