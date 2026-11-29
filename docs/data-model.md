# Catalog data model

This document describes the Catalog Service's device data and the meaning of a
catalog entry. Service responsibilities follow the
[MVP Definition](mvp-definition.md)

## Device model

Each `DeviceModel` represents one selectable equipment configuration with its own
ID, display name, and specifications. Users can choose the configuration that
meets their needs.

```mermaid
erDiagram
    DeviceModel {
        UUID id PK "Unique ID for this configuration"
        string name "MacBook Pro M2 - 32 GB"
        string model "MacBook Pro M2"
        string brand "Apple"
        string category "Laptop"
        object specifications "memory_gb: 32, storage_gb: 512"
    }
```

The Python definition lives in [device_model.py](../src/domain/device_model.py).

## Separate configurations

A MacBook Pro M2 with 16 GB of memory and one with 32 GB are separate catalog
entries, each with a distinct ID. Their `model` field can be the same, while
their display names and specifications distinguish them.

Several physical units can match the same catalog entry. Physical units and
availability belong to the Loan Service, which references the catalog entry's
ID. They are not fields on `DeviceModel`.

## Cosmos DB storage

Use the same container settings in the local emulator and Azure:

| Setting | Value |
| --- | --- |
| Container name | `catalog-data` |
| Partition key path | `/id` |
| Document ID | The configuration's UUID, stored as a string |

Define `/id` when provisioning the container. Each document's partition-key value
is its own `id`; no additional field is needed in `DeviceModel` or `seed.json`.
Keep IDs stable across seed runs. When reading one configuration, pass the same
UUID string as both the item ID and partition-key value.

This choice supports direct reads by configuration ID. Listing or filtering by
brand, model, or category requires queries across partitions. The emulator startup
script provisions these settings locally. Azure provisioning and the Cosmos
repository adapter have not been implemented yet.
