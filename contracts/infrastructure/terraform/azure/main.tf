###############################################################################
# Quantum-Ethical AI AaaS — Azure Infrastructure
#
# Resources:
#   - AKS cluster (v1.29) with system + user node pools
#   - Azure Database for PostgreSQL Flexible Server
#   - Azure Cache for Redis (Enterprise cluster)
#   - Azure Container Registry (ACR)
#   - Azure Front Door + CDN for global distribution
#   - Azure Key Vault for secrets
#   - Application Gateway Ingress Controller
#   - Azure Monitor + Log Analytics
#
# Author : Ary HH <cateryatech@proton.me>
###############################################################################

terraform {
  required_version = ">= 1.7.0"

  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 3.98"
    }
    azuread = {
      source  = "hashicorp/azuread"
      version = "~> 2.48"
    }
  }

  backend "azurerm" {
    resource_group_name  = "qe-ai-tfstate-rg"
    storage_account_name = "qeaiterraformstate"
    container_name       = "tfstate"
    key                  = "azure/terraform.tfstate"
  }
}

provider "azurerm" {
  features {
    key_vault {
      purge_soft_delete_on_destroy = false
    }
    resource_group {
      prevent_deletion_if_contains_resources = true
    }
  }
}

# ─── Variables ────────────────────────────────────────────────────────────────
variable "environment"      { type = string; default = "staging" }
variable "location"         { type = string; default = "eastus" }
variable "cluster_name"     { type = string; default = "qe-ai" }
variable "domain_name"      { type = string; default = "quantum-ai-saas.com" }
variable "db_admin_password"{ type = string; sensitive = true }

locals {
  name_prefix  = "${var.cluster_name}-${var.environment}"
  is_prod      = var.environment == "prod"
  common_tags  = {
    Project     = "quantum-ethical-ai"
    Environment = var.environment
    ManagedBy   = "terraform"
    Owner       = "cateryatech"
  }
}

data "azurerm_client_config" "current" {}

# ─── Resource Group ───────────────────────────────────────────────────────────
resource "azurerm_resource_group" "main" {
  name     = "${local.name_prefix}-rg"
  location = var.location
  tags     = local.common_tags
}

# ─── Virtual Network ──────────────────────────────────────────────────────────
resource "azurerm_virtual_network" "main" {
  name                = "${local.name_prefix}-vnet"
  address_space       = ["10.0.0.0/8"]
  location            = azurerm_resource_group.main.location
  resource_group_name = azurerm_resource_group.main.name
  tags                = local.common_tags
}

resource "azurerm_subnet" "aks" {
  name                 = "aks-subnet"
  resource_group_name  = azurerm_resource_group.main.name
  virtual_network_name = azurerm_virtual_network.main.name
  address_prefixes     = ["10.1.0.0/16"]
}

resource "azurerm_subnet" "db" {
  name                 = "db-subnet"
  resource_group_name  = azurerm_resource_group.main.name
  virtual_network_name = azurerm_virtual_network.main.name
  address_prefixes     = ["10.2.0.0/24"]

  delegation {
    name = "postgres-delegation"
    service_delegation {
      name    = "Microsoft.DBforPostgreSQL/flexibleServers"
      actions = ["Microsoft.Network/virtualNetworks/subnets/join/action"]
    }
  }
}

# ─── AKS Cluster ──────────────────────────────────────────────────────────────
resource "azurerm_kubernetes_cluster" "main" {
  name                = "${local.name_prefix}-aks"
  location            = azurerm_resource_group.main.location
  resource_group_name = azurerm_resource_group.main.name
  dns_prefix          = local.name_prefix
  kubernetes_version  = "1.29"

  default_node_pool {
    name                = "system"
    node_count          = 1
    vm_size             = "Standard_D2pds_v5"   # ARM, 2 vCPU
    os_sku              = "AzureLinux"
    vnet_subnet_id      = azurerm_subnet.aks.id
    max_pods            = 110
    os_disk_size_gb     = 30
    type                = "VirtualMachineScaleSets"
    enable_auto_scaling = true
    min_count           = 1
    max_count           = 3

    upgrade_settings {
      max_surge = "33%"
    }
  }

  identity {
    type = "SystemAssigned"
  }

  network_profile {
    network_plugin     = "azure"
    network_policy     = "calico"
    load_balancer_sku  = "standard"
    service_cidr       = "10.100.0.0/16"
    dns_service_ip     = "10.100.0.10"
  }

  oidc_issuer_enabled       = true
  workload_identity_enabled = true

  azure_policy_enabled = true

  monitor_metrics {}

  oms_agent {
    log_analytics_workspace_id      = azurerm_log_analytics_workspace.main.id
    msi_auth_for_monitoring_enabled = true
  }

  ingress_application_gateway {
    gateway_name = "${local.name_prefix}-agw"
    subnet_cidr  = "10.3.0.0/24"
  }

  key_vault_secrets_provider {
    secret_rotation_enabled  = true
    secret_rotation_interval = "5m"
  }

  tags = local.common_tags
}

# API node pool
resource "azurerm_kubernetes_cluster_node_pool" "api" {
  name                  = "api"
  kubernetes_cluster_id = azurerm_kubernetes_cluster.main.id
  vm_size               = local.is_prod ? "Standard_D4pds_v5" : "Standard_D2pds_v5"
  os_sku                = "AzureLinux"
  vnet_subnet_id        = azurerm_subnet.aks.id
  enable_auto_scaling   = true
  min_count             = local.is_prod ? 2 : 1
  max_count             = local.is_prod ? 20 : 5
  max_pods              = 110
  node_labels           = { role = "api" }
  tags                  = local.common_tags
}

# Celery worker node pool
resource "azurerm_kubernetes_cluster_node_pool" "worker" {
  name                  = "worker"
  kubernetes_cluster_id = azurerm_kubernetes_cluster.main.id
  vm_size               = local.is_prod ? "Standard_F8s_v2" : "Standard_F4s_v2"
  os_sku                = "AzureLinux"
  vnet_subnet_id        = azurerm_subnet.aks.id
  enable_auto_scaling   = true
  min_count             = 1
  max_count             = local.is_prod ? 50 : 10
  max_pods              = 30
  node_labels           = { role = "worker" }
  node_taints           = ["workload=celery:NoSchedule"]
  priority              = "Spot"
  eviction_policy       = "Delete"
  spot_max_price        = -1   # On-demand price cap
  tags                  = local.common_tags
}

# ─── PostgreSQL Flexible Server ───────────────────────────────────────────────
resource "azurerm_private_dns_zone" "postgres" {
  name                = "${local.name_prefix}.postgres.database.azure.com"
  resource_group_name = azurerm_resource_group.main.name
}

resource "azurerm_private_dns_zone_virtual_network_link" "postgres" {
  name                  = "postgres-vnet-link"
  private_dns_zone_name = azurerm_private_dns_zone.postgres.name
  virtual_network_id    = azurerm_virtual_network.main.id
  resource_group_name   = azurerm_resource_group.main.name
  registration_enabled  = false
}

resource "azurerm_postgresql_flexible_server" "main" {
  name                          = "${local.name_prefix}-postgres"
  resource_group_name           = azurerm_resource_group.main.name
  location                      = azurerm_resource_group.main.location
  version                       = "15"
  delegated_subnet_id           = azurerm_subnet.db.id
  private_dns_zone_id           = azurerm_private_dns_zone.postgres.id
  public_network_access_enabled = false
  administrator_login           = "qeadmin"
  administrator_password        = var.db_admin_password

  sku_name   = local.is_prod ? "GP_Standard_D4ds_v5" : "B_Standard_B1ms"
  storage_mb = local.is_prod ? 131072 : 32768   # 128GB / 32GB

  high_availability {
    mode                      = local.is_prod ? "ZoneRedundant" : "Disabled"
    standby_availability_zone = local.is_prod ? "2" : null
  }

  backup_retention_days        = local.is_prod ? 7 : 1
  geo_redundant_backup_enabled = local.is_prod

  tags       = local.common_tags
  depends_on = [azurerm_private_dns_zone_virtual_network_link.postgres]
}

resource "azurerm_postgresql_flexible_server_database" "app" {
  name      = "quantum_ethical_ai"
  server_id = azurerm_postgresql_flexible_server.main.id
  collation = "en_US.utf8"
  charset   = "UTF8"
}

# ─── Azure Cache for Redis ────────────────────────────────────────────────────
resource "azurerm_redis_cache" "main" {
  name                = "${local.name_prefix}-redis"
  location            = azurerm_resource_group.main.location
  resource_group_name = azurerm_resource_group.main.name
  capacity            = local.is_prod ? 2 : 0
  family              = local.is_prod ? "C" : "C"
  sku_name            = local.is_prod ? "Standard" : "Basic"
  minimum_tls_version = "1.2"
  redis_version       = "7"

  redis_configuration {
    maxmemory_policy = "allkeys-lru"
    enable_authentication = true
  }
}

# ─── Azure Container Registry ────────────────────────────────────────────────
resource "azurerm_container_registry" "main" {
  name                = replace("${local.name_prefix}acr", "-", "")
  resource_group_name = azurerm_resource_group.main.name
  location            = azurerm_resource_group.main.location
  sku                 = local.is_prod ? "Premium" : "Standard"
  admin_enabled       = false
  tags                = local.common_tags
}

# Grant AKS pull access to ACR
resource "azurerm_role_assignment" "aks_acr_pull" {
  scope                = azurerm_container_registry.main.id
  role_definition_name = "AcrPull"
  principal_id         = azurerm_kubernetes_cluster.main.kubelet_identity[0].object_id
}

# ─── Key Vault ────────────────────────────────────────────────────────────────
resource "azurerm_key_vault" "main" {
  name                = "${local.name_prefix}-kv"
  location            = azurerm_resource_group.main.location
  resource_group_name = azurerm_resource_group.main.name
  tenant_id           = data.azurerm_client_config.current.tenant_id
  sku_name            = "standard"
  purge_protection_enabled = local.is_prod
  tags                = local.common_tags
}

# ─── Log Analytics ────────────────────────────────────────────────────────────
resource "azurerm_log_analytics_workspace" "main" {
  name                = "${local.name_prefix}-logs"
  location            = azurerm_resource_group.main.location
  resource_group_name = azurerm_resource_group.main.name
  sku                 = "PerGB2018"
  retention_in_days   = local.is_prod ? 90 : 30
  tags                = local.common_tags
}

# ─── Outputs ──────────────────────────────────────────────────────────────────
output "aks_kube_config"        { value = azurerm_kubernetes_cluster.main.kube_config_raw; sensitive = true }
output "acr_login_server"       { value = azurerm_container_registry.main.login_server }
output "postgres_fqdn"          { value = azurerm_postgresql_flexible_server.main.fqdn; sensitive = true }
output "redis_hostname"         { value = azurerm_redis_cache.main.hostname; sensitive = true }
output "redis_primary_key"      { value = azurerm_redis_cache.main.primary_access_key; sensitive = true }
output "key_vault_uri"          { value = azurerm_key_vault.main.vault_uri }
output "log_analytics_id"       { value = azurerm_log_analytics_workspace.main.id }
