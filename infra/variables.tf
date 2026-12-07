variable "main_region" {
  description = "Priority high for location"
  type        = string
  default     = "germanywestcentral"
}

variable "backup_region" {
  description = "Backup location"
  type        = string
  default     = "norwayeast"
}

variable "subscription_id" {
  description = "Azure subscription ID."
  type        = string
}

variable "cosmos_account_name" {
  description = "Globally unique name for the Cosmos DB account."
  type        = string
  default     = "catalog-test-account"
}
