terraform {
  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 4.0"
    }
  }
}

provider "azurerm" {
  features {}
  subscription_id = var.subscription_id
}

resource "azurerm_resource_group" "campus_it" {
  name     = "campus-it-rg"
  location = var.main_region
}

resource "azurerm_cosmosdb_account" "catalog" {
  name                = var.cosmos_account_name
  resource_group_name = azurerm_resource_group.campus_it.name
  location            = azurerm_resource_group.campus_it.location
  offer_type          = "Standard"
  kind                = "GlobalDocumentDB"

  # automatic_failover_enabled = true

  capabilities {
    name = "EnableServerless"
  }

  consistency_policy {
    consistency_level = "Session"
  }

  geo_location {
    location          = var.main_region
    failover_priority = 0
  }

  # geo_location {
  #   location          = var.backup_region
  #   failover_priority = 1
  # }
}

resource "azurerm_cosmosdb_sql_database" "catalog" {
  name                = "campus-catalog"
  resource_group_name = azurerm_resource_group.campus_it.name
  account_name        = azurerm_cosmosdb_account.catalog.name
}

resource "azurerm_cosmosdb_sql_container" "devices" {
  name                = "catalog-data"
  resource_group_name = azurerm_resource_group.campus_it.name
  account_name        = azurerm_cosmosdb_account.catalog.name
  database_name       = azurerm_cosmosdb_sql_database.catalog.name
  partition_key_paths = ["/id"]
  # throughput          = 400
}
