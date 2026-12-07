# HashiCorp Vault: Kubernetes Pod vs System Service

A detailed architectural comparison to inform the deployment decision for on-prem environments.

---

## Option A — Vault as a Kubernetes StatefulSet

Vault runs inside the cluster as a StatefulSet with persistent volumes, managed via the official Helm chart.

```
┌─────────────────────────────────────┐
│           Kubernetes Cluster        │
│                                     │
│  ┌──────────┐     ┌──────────────┐  │
│  │ App Pods │────▶│ Vault (Pod)  │  │
│  └──────────┘     └──────┬───────┘  │
│                          │          │
│                   ┌──────▼───────┐  │
│                   │ PersistentV  │  │
│                   │ olume (Raft) │  │
│                   └──────────────┘  │
└─────────────────────────────────────┘
```

**Pros:**
- Single control plane — deploy everything via Helm/ArgoCD
- Automatic service discovery (`vault.vault.svc.cluster.local`)
- Vault Agent Injector and Secrets Store CSI work natively
- Kubernetes auth method works out of the box (pod ServiceAccount → Vault token)
- Kubernetes handles restarts, scheduling, liveness probes

**Cons:**

### 1. The Chicken-and-Egg Problem (Critical)

If any Kubernetes component needs a secret from Vault to start (image pull secrets, TLS certs, DB passwords for system pods), but Vault itself is a pod that needs those same mechanisms to schedule — **the cluster cannot bootstrap itself after a full outage.**

```
Cluster restart
    ↓
Kubelet needs image pull secret → from Vault
    ↓
Vault pod needs to be scheduled → by Kubelet
    ↓
    DEADLOCK
```

### 2. Vault Re-seals on Every Pod Restart

Every time Kubernetes evicts or restarts the Vault pod (node drain, OOM, rolling update), Vault re-seals. Without auto-unseal configured, **all apps lose secret access until someone manually unseals**. With auto-unseal it works, but the dependency chain becomes:

```
apps → Vault pod → Azure KV
```

A cloud call is now on the critical path for every cluster restart.

### 3. Trust Boundary Inversion

Vault should be the **root of trust** for your infrastructure. Putting it inside Kubernetes means Vault's availability and integrity now depends on:

- etcd health
- kube-scheduler
- kubelet on the node Vault lands on
- PersistentVolume provisioner

A compromised cluster control plane means a compromised Vault.

### 4. Noisy Neighbour / Eviction Risk

PodDisruptionBudgets help but don't prevent eviction under resource pressure. A noisy workload on the same node can evict Vault, sealing it mid-operation.

---

## Option B — Vault as a System Service (Outside Kubernetes)

Vault runs on dedicated VM(s) or bare-metal as a `systemd` service, forming a Raft cluster of 3 nodes.

```
┌─────────────────────────────┐     ┌─────────────────────────────┐
│      Kubernetes Cluster     │     │    Vault Cluster (outside)  │
│                             │     │                             │
│  ┌──────────┐               │     │  ┌────────┐  ┌────────┐    │
│  │ App Pods │───────────────┼────▶│  │Vault-1 │  │Vault-2 │    │
│  └──────────┘               │     │  └────┬───┘  └────────┘    │
│                             │     │       │       ┌────────┐    │
│  ┌────────────┐             │     │       └──────▶│Vault-3 │    │
│  │ Vault Agent│             │     │               └────────┘    │
│  │ (sidecar)  │             │     │         Raft consensus      │
│  └────────────┘             │     └─────────────────────────────┘
└─────────────────────────────┘
```

**Pros:**

### 1. Decoupled Lifecycle (Most Important)

Vault survives:
- Kubernetes cluster upgrades
- Full cluster outages
- etcd failures
- Node drains

Apps can reconnect to Vault as soon as they come back up — no circular dependency.

### 2. Correct Trust Hierarchy

```
Azure KV (unseal only)
    ↓
HashiCorp Vault (system service)
    ↓
Kubernetes (auth via ServiceAccount)
    ↓
App Pods
```

Each layer trusts only the layer above it. This is the architecturally sound model.

### 3. Auto-unseal is Simple and Reliable

```hcl
seal "azurekeyvault" {
  tenant_id  = "..."
  vault_name = "kv-assetmgmt-8wiskw"
  key_name   = "vault-unseal-key"
}
```

`systemd` restarts Vault → Vault calls Azure KV once → unsealed. No keys on disk, no `vault-init` container, no manual intervention. Azure KV contact is **only at startup**, not on every secret read.

### 4. Simpler HA

3-node Raft on dedicated VMs is operationally simpler than a 3-replica StatefulSet with persistent volumes in Kubernetes, especially on-prem where storage provisioners can be unreliable.

### 5. Serves Multiple Clusters

One Vault cluster can serve multiple Kubernetes clusters, staging environments, and CI pipelines — all from a single secrets plane.

**Cons:**
- Separate VMs to provision and maintain
- Manual network policy: open port `8200` from cluster nodes to Vault IPs
- Separate deployment pipeline (Ansible/Terraform for Vault, Helm for apps)
- Service address must be configured explicitly in pods (`VAULT_ADDR=https://vault.internal:8200`)

---

## Side-by-side Comparison

| Dimension | Kubernetes Pod | System Service |
|---|---|---|
| Survives cluster outage | No | Yes |
| Bootstrap deadlock risk | Yes | No |
| Seal on pod restart | Yes | No (systemd + auto-unseal) |
| Trust boundary | Inverted (Vault trusts K8s) | Correct (K8s trusts Vault) |
| HA complexity | Medium (StatefulSet + PVs) | Low (3-node Raft on VMs) |
| Operational overhead | Low (Helm manages it) | Medium (separate infra) |
| Multi-cluster support | Complex | Native |
| Keys on disk needed | Yes (without auto-unseal) | No |
| Kubernetes auth | Native | Native (via SA token review API) |
| Secret injection | CSI / Agent Injector | Agent Injector / CSI (both still work) |

---

## Recommendation for On-Prem Setup

**System service, without question.**

For on-prem production deployments, the system service model eliminates every structural risk the Kubernetes pod model introduces:

- No keys on disk — Azure KV handles unseal at startup only
- No circular dependency on Kubernetes
- Vault survives cluster maintenance and full cluster outages
- Single Vault cluster serves the entire on-prem fleet
- Correct trust hierarchy: Vault is the root of trust, not a dependent of the system it serves

The only real cost is 3 extra VMs (or dedicated bare-metal nodes running Vault as a systemd unit outside the container runtime). That trade-off is worthwhile for making Vault a genuine root of trust rather than just another pod.

### Minimal systemd Unit Reference

```ini
[Unit]
Description=HashiCorp Vault
After=network-online.target
Wants=network-online.target

[Service]
ExecStart=/usr/local/bin/vault server -config=/etc/vault.d/vault.hcl
ExecReload=/bin/kill --signal HUP $MAINPID
Restart=on-failure
RestartSec=5
LimitNOFILE=65536

[Install]
WantedBy=multi-user.target
```

### Minimal Vault HCL Reference

```hcl
storage "raft" {
  path    = "/opt/vault/data"
  node_id = "vault-node-1"
}

listener "tcp" {
  address     = "0.0.0.0:8200"
  tls_cert_file = "/etc/vault.d/tls/vault.crt"
  tls_key_file  = "/etc/vault.d/tls/vault.key"
}

seal "azurekeyvault" {
  tenant_id  = "YOUR_TENANT_ID"
  vault_name = "kv-assetmgmt-8wiskw"
  key_name   = "vault-unseal-key"
}

api_addr     = "https://vault-node-1.internal:8200"
cluster_addr = "https://vault-node-1.internal:8201"
ui           = true
```
