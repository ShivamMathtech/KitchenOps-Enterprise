# Actor roles and permissions

| Actor | Primary capabilities |
|---|---|
| Super Administrator | Global branches, users, reports, audit, orders, menu, inventory and delivery |
| Kitchen Administrator | Kitchen network operations, staff, menu, orders, procurement and reports |
| Branch Manager | Branch-scoped orders, KDS, inventory, delivery, customers and analytics |
| Chef / KDS Operator | Kitchen queue, station tickets and order preparation transitions |
| Inventory Manager | Stock, adjustments, suppliers and purchase orders |
| Dispatch Controller | Ready-order dispatch, rider assignment and delivery operations |
| Delivery Agent | Assigned deliveries, pickup, out-for-delivery and completion updates |
| Finance Analyst | Revenue, channel mix, AOV, refunds and customer-value reporting |
| Customer Support | Orders and customer records for service workflows |
| Customer | Personal order history and order status visibility |

The API checks permissions server-side. Frontend navigation is actor-aware but is not relied upon as the security boundary.
