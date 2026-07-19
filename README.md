# KitchenOps Enterprise

A full-stack cloud-kitchen operations platform for multi-branch order orchestration, kitchen production, inventory, procurement, delivery, customer support, finance and governance.
![image](imge1.png)
![image](image2.png)
![image](image3.png)
![image](image4.png)
![image](docs/ui-reference.png)

## Included actor portals

- Super Administrator
- Kitchen Administrator
- Branch Manager
- Chef / KDS Operator
- Inventory Manager
- Dispatch Controller
- Delivery Agent
- Finance Analyst
- Customer Support Agent
- Customer

## Core modules

- JWT login and role-based access control
- Multi-branch command dashboard
- Omnichannel order state machine
- Live kitchen display system by station
- Menu catalogue and availability management
- Ingredient inventory, reorder and audit adjustments
- Supplier and purchase-order management
- Delivery assignment and lifecycle tracking
- Customer 360 and lifetime-value overview
- Financial reports and channel analytics
- Notifications, audit logs and security controls
- SQLite local mode and Docker deployment

## Run locally on Windows

```powershell
.\start-local.ps1
```

Frontend: http://localhost:5173  
API docs: http://localhost:8000/docs

## Run with Docker

```bash
docker compose up --build
```

Application: http://localhost:8080  
API docs: http://localhost:8000/docs

## Demo credentials

All accounts use password: `Kitchen123!`

| Actor             | Email                      |
| ----------------- | -------------------------- |
| Super Admin       | admin@kitchenops.io        |
| Kitchen Admin     | kitchenadmin@kitchenops.io |
| Branch Manager    | manager@kitchenops.io      |
| Chef              | chef@kitchenops.io         |
| Inventory Manager | inventory@kitchenops.io    |
| Dispatcher        | dispatcher@kitchenops.io   |
| Delivery Agent    | rider@kitchenops.io        |
| Finance Analyst   | finance@kitchenops.io      |
| Support Agent     | support@kitchenops.io      |
| Customer          | customer@kitchenops.io     |

## Production notes

For production, replace SQLite with PostgreSQL through `DATABASE_URL`, use a secret manager for `SECRET_KEY`, place the API behind TLS, enable managed backups, add an external object store, configure a transactional notification provider, and connect delivery aggregators through adapter services.
