# ADR 001 — Run Catalog on Azure Functions

Accepted on tutor approval and recorded on 16 December 2026.

Catalog serves public, read-only model data. A Python HTTP trigger replaces
FastAPI on Container Apps. This removes the runtime image build and registry
dependency while retaining the existing application port, Cosmos repository
and stable configuration IDs. Loan continues to own units and availability.

Flex Consumption scales the HTTP triggers together according to request load,
independently of Loan and the notification worker. With no always-ready
instances, idle capacity can fall to zero. The first request may incur cold
start latency. The current adapter opens and closes Cosmos per listing, which
adds connection overhead. Monitor request latency and Cosmos throttling before
raising concurrency or reserving warm instances. Functions adds a dependency
on host storage and Core Tools, and the former generated API docs are gone.

## C4 container view — Catalog context

```mermaid
flowchart LR
  User([Visitor]) --> Web[Web application]
  Web -->|Anonymous HTTPS GET /devices| Catalog[Catalog service - Python Function]
  Catalog -->|Read model configurations| DB[(Cosmos DB for NoSQL)]
  Web -->|Availability and loans| Loan[Loan service]
```

## C4 deployment view — Azure

```mermaid
flowchart LR
  subgraph ACA[Container Apps]
    Web[Web application]
    Loan[Loan service]
  end
  subgraph FC[Functions Flex Consumption]
    HTTP[Catalog Function App - Python 3.14]
  end
  Web -->|HTTPS| HTTP
  Web --> Loan
  HTTP -->|Host and package| Storage[(Dedicated Storage Account)]
  HTTP -->|Managed identity - Data Reader| Data[(Cosmos DB - campus-catalog / catalog-data)]
  Seed[Separate seed identity] -->|Write| Data
```
