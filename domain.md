# Campus Catalog Service — Domain Notes

The Catalog Service describes the equipment configurations offered by the
campus. Visitors and signed-in users can browse the same public catalog without
signing in to the Catalog Service.

## Terms

| Term | Meaning |
| --- | --- |
| Device model | A catalog entry for one selectable equipment configuration. |
| Configuration ID | The stable, unique identifier for a device model entry. |
| Display name | The label users see when browsing the catalog. It can include details that distinguish configurations. |
| Model name | The manufacturer's model designation, which can be shared by several configurations. |
| Brand | The equipment brand. |
| Category | A group of equipment, such as laptops, tablets, or cameras. |
| Specifications | Descriptive attributes of a configuration. The attributes can vary by category. |

## Browse the catalog

Visitors and signed-in users can browse equipment configurations and see their
names, brands, categories, and specifications.

## Configuration identity

Two configurations can share a brand and model name while having distinct IDs.
For example, the MacBook Pro M2 with 16 GB of memory and the MacBook Pro M2 with
32 GB of memory are separate catalog entries. Their display names and
specifications help users distinguish them.

See the [catalog data model](docs/data-model.md) for field definitions and a
configuration example.
