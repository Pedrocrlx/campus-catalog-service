variable "cloud_location" {
  description = "Azure region for the catalog resources."
  type        = string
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

variable "seed_principal_id" {
  description = "Object ID of the identity responsible for seeding Cosmos DB."
  type        = string
}
