# Bare-Metal POC - Root configuration
#
# Stands up a single Azure VM that simulates the bare-metal Rancher host the
# client will provision in 4 days. Isolated from the main IaC state.
#
# Deploy:
#   cd Infrastructure/IaC/terraform/baremetal-poc
#   terraform init
#   terraform plan  -var-file=terraform.tfvars
#   terraform apply -var-file=terraform.tfvars
#
# Tear down (do this immediately when the real bare metal arrives):
#   terraform destroy -var-file=terraform.tfvars

# ---------------------------------------------------------------------------
# Operator IP auto-detection (for SSH allow-list)
# ---------------------------------------------------------------------------

data "http" "my_public_ip" {
  count = var.auto_detect_operator_ip ? 1 : 0
  url   = "https://api.ipify.org"
}

locals {
  detected_operator_cidr = var.auto_detect_operator_ip ? ["${chomp(data.http.my_public_ip[0].response_body)}/32"] : []
  effective_ssh_cidrs    = distinct(concat(local.detected_operator_cidr, var.additional_ssh_cidrs))
  effective_kube_cidrs   = distinct(concat(local.detected_operator_cidr, var.additional_kube_api_cidrs))
}

# ---------------------------------------------------------------------------
# SSH key handling
# ---------------------------------------------------------------------------
# Generate an ephemeral key only if the operator did not supply one.
# Keep this off the disk for any non-throwaway use.

resource "tls_private_key" "ephemeral" {
  count     = var.ssh_public_key == "" ? 1 : 0
  algorithm = "RSA"
  rsa_bits  = 4096
}

resource "local_sensitive_file" "ephemeral_private_key" {
  count           = var.ssh_public_key == "" ? 1 : 0
  filename        = "${path.module}/generated-ssh-key"
  content         = tls_private_key.ephemeral[0].private_key_openssh
  file_permission = "0600"
}

resource "local_file" "ephemeral_public_key" {
  count           = var.ssh_public_key == "" ? 1 : 0
  filename        = "${path.module}/generated-ssh-key.pub"
  content         = tls_private_key.ephemeral[0].public_key_openssh
  file_permission = "0644"
}

locals {
  effective_ssh_public_key = var.ssh_public_key != "" ? var.ssh_public_key : tls_private_key.ephemeral[0].public_key_openssh
}

# ---------------------------------------------------------------------------
# Resource group (POC isolated)
# ---------------------------------------------------------------------------

resource "azurerm_resource_group" "poc" {
  name     = "rg-${var.resource_prefix}-${var.environment}"
  location = var.location
  tags     = var.tags
}

# ---------------------------------------------------------------------------
# Networking - POC VNet (separate from main 10.0.0.0/16)
# ---------------------------------------------------------------------------

resource "azurerm_virtual_network" "poc" {
  name                = "vnet-${var.resource_prefix}-${var.environment}"
  location            = var.location
  resource_group_name = azurerm_resource_group.poc.name
  address_space       = [var.vnet_address_space]
  tags                = var.tags
}

resource "azurerm_subnet" "vm" {
  name                 = "snet-${var.resource_prefix}-${var.environment}"
  resource_group_name  = azurerm_resource_group.poc.name
  virtual_network_name = azurerm_virtual_network.poc.name
  address_prefixes     = [var.subnet_prefix]
}

# ---------------------------------------------------------------------------
# Bare-metal-sim host
# ---------------------------------------------------------------------------

module "baremetal_sim" {
  source = "../modules/baremetal-sim"

  resource_prefix     = var.resource_prefix
  environment         = var.environment
  resource_group_name = azurerm_resource_group.poc.name
  location            = var.location
  subnet_id           = azurerm_subnet.vm.id
  tags                = var.tags

  # Compute
  vm_size           = var.vm_size
  ssh_public_key    = local.effective_ssh_public_key
  data_disk_size_gb = var.data_disk_size_gb

  # Networking
  allowed_ssh_cidrs      = local.effective_ssh_cidrs
  allowed_kube_api_cidrs = local.effective_kube_cidrs
  allowed_ingress_cidrs  = var.ingress_cidrs

  # Bootstrap
  install_rke2 = var.install_rke2
  rke2_version = var.rke2_version

  depends_on = [azurerm_resource_group.poc]
}
