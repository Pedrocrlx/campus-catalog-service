# Host the public catalog on Flex Consumption with read-only Cosmos access.
locals {
  suffix = substr(sha256(azurerm_resource_group.campus_it.id), 0, 12)
}

resource "azurerm_service_plan" "catalog" {
  name                = "campus-catalog-plan"
  resource_group_name = azurerm_resource_group.campus_it.name
  location            = azurerm_resource_group.campus_it.location
  os_type             = "Linux"
  sku_name            = "FC1"
}

resource "azurerm_storage_account" "function" {
  name                            = "catalog${local.suffix}"
  resource_group_name             = azurerm_resource_group.campus_it.name
  location                        = azurerm_resource_group.campus_it.location
  account_tier                    = "Standard"
  account_replication_type        = "LRS"
  allow_nested_items_to_be_public = false
}

resource "azurerm_storage_container" "deployment" {
  name               = "deployment"
  storage_account_id = azurerm_storage_account.function.id
}

resource "azurerm_function_app_flex_consumption" "catalog" {
  name                        = "campus-catalog-${local.suffix}"
  resource_group_name         = azurerm_resource_group.campus_it.name
  location                    = azurerm_service_plan.catalog.location
  service_plan_id             = azurerm_service_plan.catalog.id
  https_only                  = true
  runtime_name                = "python"
  runtime_version             = "3.14"
  storage_container_type      = "blobContainer"
  storage_container_endpoint  = "${azurerm_storage_account.function.primary_blob_endpoint}${azurerm_storage_container.deployment.name}"
  storage_authentication_type = "StorageAccountConnectionString"
  storage_access_key          = azurerm_storage_account.function.primary_access_key

  identity {
    type = "SystemAssigned"
  }

  app_settings = {
    APP_ENV         = "prod"
    COSMOS_ENDPOINT = azurerm_cosmosdb_account.catalog.endpoint
  }

  site_config {
    application_insights_connection_string = azurerm_application_insights.test.connection_string
  }
}

resource "azurerm_cosmosdb_sql_role_assignment" "catalog_reader" {
  resource_group_name = azurerm_resource_group.campus_it.name
  account_name        = azurerm_cosmosdb_account.catalog.name
  role_definition_id  = "${azurerm_cosmosdb_account.catalog.id}/sqlRoleDefinitions/00000000-0000-0000-0000-000000000001"
  principal_id        = azurerm_function_app_flex_consumption.catalog.identity[0].principal_id
  scope               = "${azurerm_cosmosdb_account.catalog.id}/dbs/${azurerm_cosmosdb_sql_database.catalog.name}/colls/${azurerm_cosmosdb_sql_container.devices.name}"
}

output "function_name" {
  value = azurerm_function_app_flex_consumption.catalog.name
}

output "devices_url" {
  value = "https://${azurerm_function_app_flex_consumption.catalog.default_hostname}/devices"
}

output "cosmos_endpoint" {
  description = "Cosmos DB endpoint used by the catalog seed command."
  value       = azurerm_cosmosdb_account.catalog.endpoint
}
