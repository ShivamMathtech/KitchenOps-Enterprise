# Architecture

## Web tier
React + TypeScript SPA with actor-aware navigation and operational modules.

## API tier
FastAPI application exposing secured REST APIs. Access is controlled through JWT identity, actor roles and branch scoping.

## Data tier
SQLAlchemy models support SQLite for local execution. `DATABASE_URL` can point to PostgreSQL for production deployment.

## Domain modules
Identity, branches, menu, orders, KDS, inventory, procurement, delivery, customers, reporting, notifications and auditing.

## Recommended enterprise extension
Split high-volume order ingestion, KDS events, inventory reservation and delivery updates into independently scalable services. Use a message broker for order events, Redis for transient queues, PostgreSQL for transactional storage, an analytical warehouse for BI, OpenTelemetry for traces and a secrets manager for credentials.
