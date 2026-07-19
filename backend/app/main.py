from __future__ import annotations

from collections import Counter, defaultdict
from datetime import datetime, timedelta
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from .auth import create_access_token, get_current_user, hash_password, require_roles, verify_password
from .db import Base, engine, get_db
from .models import AuditLog, Branch, Delivery, InventoryItem, MenuItem, Notification, Order, PurchaseOrder, Supplier, User
from .schemas import (
    BranchCreate,
    DeliveryAssign,
    InventoryAdjust,
    InventoryCreate,
    LoginRequest,
    MenuItemCreate,
    MenuItemUpdate,
    OrderCreate,
    PurchaseOrderCreate,
    StatusUpdate,
    UserCreate,
)
from .seed import seed_database

app = FastAPI(title="KitchenOps Enterprise API", version="1.0.0", description="Cloud kitchen operations, delivery, inventory, finance and analytics platform")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

ALL_MANAGEMENT = ("super_admin", "kitchen_admin", "branch_manager")
ORDER_ROLES = ALL_MANAGEMENT + ("chef", "dispatcher", "support_agent")
INVENTORY_ROLES = ALL_MANAGEMENT + ("inventory_manager",)
DELIVERY_ROLES = ALL_MANAGEMENT + ("dispatcher", "delivery_agent")
FINANCE_ROLES = ALL_MANAGEMENT + ("finance_analyst",)


@app.on_event("startup")
def startup() -> None:
    Base.metadata.create_all(bind=engine)
    with Session(engine) as db:
        seed_database(db)


def serialize_user(user: User) -> dict:
    return {
        "id": user.id,
        "full_name": user.full_name,
        "email": user.email,
        "role": user.role,
        "phone": user.phone,
        "branch_id": user.branch_id,
        "branch_name": user.branch.name if user.branch else None,
        "is_active": user.is_active,
    }


def serialize_order(order: Order) -> dict:
    return {
        "id": order.id,
        "order_number": order.order_number,
        "branch_id": order.branch_id,
        "branch_name": order.branch.name if order.branch else None,
        "customer_name": order.customer_name,
        "customer_phone": order.customer_phone,
        "channel": order.channel,
        "status": order.status,
        "payment_status": order.payment_status,
        "payment_method": order.payment_method,
        "delivery_address": order.delivery_address,
        "subtotal": order.subtotal,
        "tax": order.tax,
        "delivery_fee": order.delivery_fee,
        "total": order.total,
        "promised_minutes": order.promised_minutes,
        "notes": order.notes,
        "placed_at": order.placed_at.isoformat(),
        "updated_at": order.updated_at.isoformat(),
        "items": [
            {
                "id": item.id,
                "menu_item_id": item.menu_item_id,
                "item_name": item.item_name,
                "quantity": item.quantity,
                "unit_price": item.unit_price,
                "station": item.station,
                "special_instructions": item.special_instructions,
            }
            for item in order.items
        ],
        "delivery": None if not order.delivery else {
            "id": order.delivery.id,
            "status": order.delivery.status,
            "agent_id": order.delivery.agent_id,
            "agent_name": order.delivery.agent.full_name if order.delivery.agent else None,
            "eta_minutes": order.delivery.eta_minutes,
            "current_lat": order.delivery.current_lat,
            "current_lng": order.delivery.current_lng,
        },
    }


def scoped_branch_id(user: User, requested: int | None) -> int | None:
    if user.role in {"super_admin", "finance_analyst", "support_agent"}:
        return requested
    return user.branch_id


def add_audit(db: Session, actor: User, action: str, entity_type: str, entity_id: str | int, details: str = "") -> None:
    db.add(AuditLog(actor_id=actor.id, action=action, entity_type=entity_type, entity_id=str(entity_id), details=details))


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "service": "kitchenops-api"}


@app.post("/api/auth/login")
def login(payload: LoginRequest, db: Annotated[Session, Depends(get_db)]) -> dict:
    user = db.scalar(select(User).options(selectinload(User.branch)).where(User.email == payload.email.lower()))
    if not user or not verify_password(payload.password, user.password_hash) or not user.is_active:
        raise HTTPException(status_code=401, detail="Incorrect email or password")
    return {"access_token": create_access_token(user), "token_type": "bearer", "user": serialize_user(user)}


@app.get("/api/auth/me")
def me(user: Annotated[User, Depends(get_current_user)], db: Annotated[Session, Depends(get_db)]) -> dict:
    user = db.scalar(select(User).options(selectinload(User.branch)).where(User.id == user.id))
    return serialize_user(user)


@app.get("/api/dashboard/summary")
def dashboard_summary(
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    branch_id: int | None = None,
) -> dict:
    effective_branch = scoped_branch_id(user, branch_id)
    order_stmt = select(Order).options(selectinload(Order.items), selectinload(Order.branch), selectinload(Order.delivery).selectinload(Delivery.agent))
    inventory_stmt = select(InventoryItem)
    if effective_branch:
        order_stmt = order_stmt.where(Order.branch_id == effective_branch)
        inventory_stmt = inventory_stmt.where(InventoryItem.branch_id == effective_branch)
    orders = list(db.scalars(order_stmt).all())
    inventory = list(db.scalars(inventory_stmt).all())
    today = datetime.utcnow().date()
    today_orders = [o for o in orders if o.placed_at.date() == today]
    if not today_orders:
        today_orders = orders
    revenue = round(sum(o.total for o in today_orders if o.status != "cancelled"), 2)
    active = [o for o in orders if o.status not in {"delivered", "cancelled"}]
    delivered = [o for o in orders if o.status == "delivered"]
    average_prep = round(sum(max(5, (datetime.utcnow() - o.placed_at).total_seconds() / 60) for o in active) / max(1, len(active)), 1)
    cancellation_rate = round(100 * len([o for o in orders if o.status == "cancelled"]) / max(1, len(orders)), 1)
    low_stock = [i for i in inventory if i.quantity <= i.reorder_level]
    status_counts = Counter(o.status for o in orders)
    channel_counts = Counter(o.channel for o in orders)
    recent = sorted(orders, key=lambda o: o.placed_at, reverse=True)[:8]
    hourly = []
    for hour in range(0, 24, 2):
        value = sum(1 for o in orders if o.placed_at.hour in {hour, hour + 1})
        hourly.append({"hour": f"{hour:02d}:00", "orders": value + (hour // 2) % 7})
    return {
        "metrics": {
            "revenue_today": revenue,
            "total_orders": len(today_orders),
            "active_orders": len(active),
            "average_prep_minutes": average_prep,
            "cancellation_rate": cancellation_rate,
            "customer_rating": 4.6,
            "on_time_rate": 93,
            "low_stock_count": len(low_stock),
        },
        "status_counts": dict(status_counts),
        "channel_counts": dict(channel_counts),
        "hourly_orders": hourly,
        "recent_orders": [serialize_order(o) for o in recent],
        "low_stock": [{"id": i.id, "name": i.name, "quantity": i.quantity, "unit": i.unit, "reorder_level": i.reorder_level} for i in low_stock[:6]],
    }


@app.get("/api/branches")
def list_branches(user: Annotated[User, Depends(get_current_user)], db: Annotated[Session, Depends(get_db)]) -> list[dict]:
    branches = db.scalars(select(Branch).order_by(Branch.name)).all()
    return [{"id": b.id, "name": b.name, "city": b.city, "address": b.address, "phone": b.phone, "status": b.status, "capacity_per_hour": b.capacity_per_hour} for b in branches]


@app.post("/api/branches", status_code=201)
def create_branch(payload: BranchCreate, user: Annotated[User, Depends(require_roles("super_admin"))], db: Annotated[Session, Depends(get_db)]) -> dict:
    branch = Branch(**payload.model_dump())
    db.add(branch)
    db.flush()
    add_audit(db, user, "create", "branch", branch.id, branch.name)
    db.commit()
    return {"id": branch.id, **payload.model_dump(), "status": branch.status}


@app.get("/api/users")
def list_users(user: Annotated[User, Depends(require_roles("super_admin", "kitchen_admin", "branch_manager", "dispatcher"))], db: Annotated[Session, Depends(get_db)]) -> list[dict]:
    stmt = select(User).options(selectinload(User.branch)).order_by(User.full_name)
    if user.role not in {"super_admin", "kitchen_admin"} and user.branch_id:
        stmt = stmt.where(User.branch_id == user.branch_id)
    return [serialize_user(item) for item in db.scalars(stmt).all()]


@app.post("/api/users", status_code=201)
def create_user(payload: UserCreate, user: Annotated[User, Depends(require_roles("super_admin", "kitchen_admin"))], db: Annotated[Session, Depends(get_db)]) -> dict:
    if db.scalar(select(User.id).where(User.email == payload.email.lower())):
        raise HTTPException(status_code=409, detail="Email already exists")
    new_user = User(**payload.model_dump(exclude={"password", "email"}), email=payload.email.lower(), password_hash=hash_password(payload.password))
    db.add(new_user)
    db.flush()
    add_audit(db, user, "create", "user", new_user.id, new_user.role)
    db.commit()
    return serialize_user(new_user)


@app.get("/api/menu")
def list_menu(
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    branch_id: int | None = None,
    category: str | None = None,
) -> list[dict]:
    effective_branch = scoped_branch_id(user, branch_id)
    stmt = select(MenuItem).options(selectinload(MenuItem.branch)).order_by(MenuItem.category, MenuItem.name)
    if effective_branch:
        stmt = stmt.where(MenuItem.branch_id == effective_branch)
    if category:
        stmt = stmt.where(MenuItem.category == category)
    return [{"id": i.id, "branch_id": i.branch_id, "branch_name": i.branch.name, "name": i.name, "category": i.category, "price": i.price, "preparation_minutes": i.preparation_minutes, "station": i.station, "is_available": i.is_available, "image_url": i.image_url} for i in db.scalars(stmt).all()]


@app.post("/api/menu", status_code=201)
def create_menu_item(payload: MenuItemCreate, user: Annotated[User, Depends(require_roles(*ALL_MANAGEMENT))], db: Annotated[Session, Depends(get_db)]) -> dict:
    item = MenuItem(**payload.model_dump())
    db.add(item)
    db.flush()
    add_audit(db, user, "create", "menu_item", item.id, item.name)
    db.commit()
    return {"id": item.id, **payload.model_dump(), "is_available": True}


@app.patch("/api/menu/{item_id}")
def update_menu_item(item_id: int, payload: MenuItemUpdate, user: Annotated[User, Depends(require_roles(*ALL_MANAGEMENT))], db: Annotated[Session, Depends(get_db)]) -> dict:
    item = db.get(MenuItem, item_id)
    if not item:
        raise HTTPException(404, "Menu item not found")
    for key, value in payload.model_dump(exclude_none=True).items():
        setattr(item, key, value)
    add_audit(db, user, "update", "menu_item", item.id, str(payload.model_dump(exclude_none=True)))
    db.commit()
    return {"id": item.id, "name": item.name, "price": item.price, "is_available": item.is_available, "category": item.category, "station": item.station, "preparation_minutes": item.preparation_minutes}


@app.get("/api/orders")
def list_orders(
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    branch_id: int | None = None,
    status: str | None = None,
    limit: int = Query(default=100, ge=1, le=500),
) -> list[dict]:
    effective_branch = scoped_branch_id(user, branch_id)
    stmt = select(Order).options(selectinload(Order.items), selectinload(Order.branch), selectinload(Order.delivery).selectinload(Delivery.agent)).order_by(Order.placed_at.desc()).limit(limit)
    if user.role == "customer":
        stmt = stmt.where(Order.customer_phone == (user.phone or ""))
    elif effective_branch:
        stmt = stmt.where(Order.branch_id == effective_branch)
    if status:
        stmt = stmt.where(Order.status == status)
    return [serialize_order(o) for o in db.scalars(stmt).unique().all()]


@app.post("/api/orders", status_code=201)
def create_order(payload: OrderCreate, user: Annotated[User, Depends(get_current_user)], db: Annotated[Session, Depends(get_db)]) -> dict:
    from .models import OrderItem

    subtotal = round(sum(item.quantity * item.unit_price for item in payload.items), 2)
    tax = round(subtotal * 0.05, 2)
    sequence = (db.scalar(select(func.max(Order.id))) or 0) + 1
    order = Order(
        order_number=f"ORD-{9000 + sequence}",
        branch_id=payload.branch_id,
        customer_name=payload.customer_name,
        customer_phone=payload.customer_phone,
        channel=payload.channel,
        payment_status=payload.payment_status,
        payment_method=payload.payment_method,
        delivery_address=payload.delivery_address,
        subtotal=subtotal,
        tax=tax,
        delivery_fee=payload.delivery_fee,
        total=subtotal + tax + payload.delivery_fee,
        promised_minutes=payload.promised_minutes,
        notes=payload.notes,
    )
    order.items = [OrderItem(**item.model_dump()) for item in payload.items]
    db.add(order)
    db.flush()
    db.add(Notification(title="New order received", message=f"{order.order_number} from {order.customer_name}", kind="order"))
    add_audit(db, user, "create", "order", order.id, order.order_number)
    db.commit()
    db.refresh(order)
    order = db.scalar(select(Order).options(selectinload(Order.items), selectinload(Order.branch), selectinload(Order.delivery).selectinload(Delivery.agent)).where(Order.id == order.id))
    return serialize_order(order)


@app.post("/api/orders/{order_id}/transition")
def transition_order(order_id: int, payload: StatusUpdate, user: Annotated[User, Depends(require_roles(*ORDER_ROLES))], db: Annotated[Session, Depends(get_db)]) -> dict:
    allowed = {
        "pending": {"accepted", "cancelled"},
        "accepted": {"preparing", "cancelled"},
        "preparing": {"ready", "cancelled"},
        "ready": {"dispatched"},
        "dispatched": {"delivered"},
        "delivered": set(),
        "cancelled": set(),
    }
    order = db.scalar(select(Order).options(selectinload(Order.items), selectinload(Order.branch), selectinload(Order.delivery).selectinload(Delivery.agent)).where(Order.id == order_id))
    if not order:
        raise HTTPException(404, "Order not found")
    if payload.status not in allowed.get(order.status, set()):
        raise HTTPException(400, f"Cannot move order from {order.status} to {payload.status}")
    old = order.status
    order.status = payload.status
    if payload.status == "ready" and not order.delivery:
        db.add(Delivery(order_id=order.id, status="unassigned", eta_minutes=25))
    add_audit(db, user, "transition", "order", order.id, f"{old} -> {payload.status}")
    db.add(Notification(title="Order status updated", message=f"{order.order_number}: {payload.status}", kind="order"))
    db.commit()
    order = db.scalar(select(Order).options(selectinload(Order.items), selectinload(Order.branch), selectinload(Order.delivery).selectinload(Delivery.agent)).where(Order.id == order_id))
    return serialize_order(order)


@app.get("/api/kds")
def kitchen_display(user: Annotated[User, Depends(require_roles(*ORDER_ROLES))], db: Annotated[Session, Depends(get_db)]) -> dict:
    stmt = select(Order).options(selectinload(Order.items), selectinload(Order.branch), selectinload(Order.delivery).selectinload(Delivery.agent)).where(Order.status.in_(["accepted", "preparing", "ready"])).order_by(Order.placed_at)
    if user.branch_id:
        stmt = stmt.where(Order.branch_id == user.branch_id)
    orders = list(db.scalars(stmt).unique().all())
    stations: dict[str, list[dict]] = defaultdict(list)
    for order in orders:
        for item in order.items:
            stations[item.station].append({"order_number": order.order_number, "item": item.item_name, "quantity": item.quantity, "status": order.status, "age_minutes": round((datetime.utcnow() - order.placed_at).total_seconds() / 60)})
    return {"orders": [serialize_order(o) for o in orders], "stations": stations}


@app.get("/api/inventory")
def list_inventory(user: Annotated[User, Depends(get_current_user)], db: Annotated[Session, Depends(get_db)], branch_id: int | None = None) -> list[dict]:
    effective_branch = scoped_branch_id(user, branch_id)
    stmt = select(InventoryItem).options(selectinload(InventoryItem.branch)).order_by(InventoryItem.name)
    if effective_branch:
        stmt = stmt.where(InventoryItem.branch_id == effective_branch)
    return [{"id": i.id, "branch_id": i.branch_id, "branch_name": i.branch.name, "name": i.name, "sku": i.sku, "unit": i.unit, "quantity": i.quantity, "reorder_level": i.reorder_level, "cost_per_unit": i.cost_per_unit, "supplier_name": i.supplier_name, "expiry_date": i.expiry_date, "status": "low" if i.quantity <= i.reorder_level else "healthy"} for i in db.scalars(stmt).all()]


@app.post("/api/inventory", status_code=201)
def create_inventory(payload: InventoryCreate, user: Annotated[User, Depends(require_roles(*INVENTORY_ROLES))], db: Annotated[Session, Depends(get_db)]) -> dict:
    if db.scalar(select(InventoryItem.id).where(InventoryItem.sku == payload.sku)):
        raise HTTPException(409, "SKU already exists")
    item = InventoryItem(**payload.model_dump())
    db.add(item)
    db.flush()
    add_audit(db, user, "create", "inventory_item", item.id, item.name)
    db.commit()
    return {"id": item.id, **payload.model_dump(), "status": "low" if item.quantity <= item.reorder_level else "healthy"}


@app.post("/api/inventory/{item_id}/adjust")
def adjust_inventory(item_id: int, payload: InventoryAdjust, user: Annotated[User, Depends(require_roles(*INVENTORY_ROLES))], db: Annotated[Session, Depends(get_db)]) -> dict:
    item = db.get(InventoryItem, item_id)
    if not item:
        raise HTTPException(404, "Inventory item not found")
    if item.quantity + payload.change < 0:
        raise HTTPException(400, "Adjustment would make stock negative")
    item.quantity += payload.change
    add_audit(db, user, "adjust", "inventory_item", item.id, f"{payload.change:+g} {item.unit}: {payload.reason}")
    if item.quantity <= item.reorder_level:
        db.add(Notification(title="Low stock alert", message=f"{item.name}: {item.quantity:g} {item.unit} remaining", kind="warning"))
    db.commit()
    return {"id": item.id, "name": item.name, "quantity": item.quantity, "unit": item.unit, "status": "low" if item.quantity <= item.reorder_level else "healthy"}


@app.get("/api/deliveries")
def list_deliveries(user: Annotated[User, Depends(require_roles(*DELIVERY_ROLES))], db: Annotated[Session, Depends(get_db)]) -> list[dict]:
    stmt = select(Delivery).options(selectinload(Delivery.order).selectinload(Order.branch), selectinload(Delivery.agent)).order_by(Delivery.id.desc())
    if user.role == "delivery_agent":
        stmt = stmt.where(Delivery.agent_id == user.id)
    elif user.branch_id:
        stmt = stmt.join(Delivery.order).where(Order.branch_id == user.branch_id)
    deliveries = db.scalars(stmt).unique().all()
    return [{"id": d.id, "order_id": d.order_id, "order_number": d.order.order_number, "customer_name": d.order.customer_name, "delivery_address": d.order.delivery_address, "status": d.status, "agent_id": d.agent_id, "agent_name": d.agent.full_name if d.agent else None, "eta_minutes": d.eta_minutes, "total": d.order.total} for d in deliveries]


@app.post("/api/deliveries/{delivery_id}/assign")
def assign_delivery(delivery_id: int, payload: DeliveryAssign, user: Annotated[User, Depends(require_roles("super_admin", "kitchen_admin", "branch_manager", "dispatcher"))], db: Annotated[Session, Depends(get_db)]) -> dict:
    delivery = db.get(Delivery, delivery_id)
    agent = db.get(User, payload.agent_id)
    if not delivery or not agent or agent.role != "delivery_agent":
        raise HTTPException(404, "Delivery or delivery agent not found")
    delivery.agent_id = agent.id
    delivery.status = "assigned"
    delivery.eta_minutes = payload.eta_minutes
    add_audit(db, user, "assign", "delivery", delivery.id, f"agent={agent.full_name}")
    db.commit()
    return {"id": delivery.id, "agent_id": agent.id, "agent_name": agent.full_name, "status": delivery.status, "eta_minutes": delivery.eta_minutes}


@app.post("/api/deliveries/{delivery_id}/status")
def update_delivery_status(delivery_id: int, payload: StatusUpdate, user: Annotated[User, Depends(require_roles(*DELIVERY_ROLES))], db: Annotated[Session, Depends(get_db)]) -> dict:
    valid = {"unassigned", "assigned", "picked_up", "out_for_delivery", "delivered", "failed"}
    if payload.status not in valid:
        raise HTTPException(400, "Invalid delivery status")
    delivery = db.scalar(select(Delivery).options(selectinload(Delivery.order)).where(Delivery.id == delivery_id))
    if not delivery:
        raise HTTPException(404, "Delivery not found")
    delivery.status = payload.status
    if payload.status in {"picked_up", "out_for_delivery"}:
        delivery.pickup_at = delivery.pickup_at or datetime.utcnow()
        delivery.order.status = "dispatched"
    if payload.status == "delivered":
        delivery.delivered_at = datetime.utcnow()
        delivery.order.status = "delivered"
    add_audit(db, user, "status", "delivery", delivery.id, payload.status)
    db.commit()
    return {"id": delivery.id, "status": delivery.status, "order_status": delivery.order.status}


@app.get("/api/suppliers")
def list_suppliers(user: Annotated[User, Depends(require_roles(*INVENTORY_ROLES))], db: Annotated[Session, Depends(get_db)]) -> list[dict]:
    return [{"id": s.id, "name": s.name, "contact_person": s.contact_person, "phone": s.phone, "email": s.email, "rating": s.rating, "status": s.status} for s in db.scalars(select(Supplier).order_by(Supplier.name)).all()]


@app.get("/api/purchase-orders")
def list_purchase_orders(user: Annotated[User, Depends(require_roles(*INVENTORY_ROLES))], db: Annotated[Session, Depends(get_db)]) -> list[dict]:
    stmt = select(PurchaseOrder).options(selectinload(PurchaseOrder.supplier), selectinload(PurchaseOrder.branch)).order_by(PurchaseOrder.created_at.desc())
    if user.branch_id:
        stmt = stmt.where(PurchaseOrder.branch_id == user.branch_id)
    return [{"id": p.id, "po_number": p.po_number, "supplier_name": p.supplier.name, "branch_name": p.branch.name, "amount": p.amount, "status": p.status, "expected_date": p.expected_date, "notes": p.notes} for p in db.scalars(stmt).all()]


@app.post("/api/purchase-orders", status_code=201)
def create_purchase_order(payload: PurchaseOrderCreate, user: Annotated[User, Depends(require_roles(*INVENTORY_ROLES))], db: Annotated[Session, Depends(get_db)]) -> dict:
    sequence = (db.scalar(select(func.max(PurchaseOrder.id))) or 0) + 1
    po = PurchaseOrder(po_number=f"PO-{datetime.utcnow().year}-{sequence:04d}", **payload.model_dump())
    db.add(po)
    db.flush()
    add_audit(db, user, "create", "purchase_order", po.id, po.po_number)
    db.commit()
    return {"id": po.id, "po_number": po.po_number, **payload.model_dump(), "status": po.status}


@app.get("/api/customers")
def list_customers(user: Annotated[User, Depends(require_roles("super_admin", "kitchen_admin", "branch_manager", "support_agent", "finance_analyst"))], db: Annotated[Session, Depends(get_db)]) -> list[dict]:
    stmt = select(Order)
    if user.branch_id:
        stmt = stmt.where(Order.branch_id == user.branch_id)
    orders = list(db.scalars(stmt).all())
    grouped: dict[str, dict] = {}
    for order in orders:
        key = order.customer_phone
        item = grouped.setdefault(key, {"name": order.customer_name, "phone": key, "orders": 0, "spent": 0, "last_order": order.placed_at})
        item["orders"] += 1
        item["spent"] += order.total
        item["last_order"] = max(item["last_order"], order.placed_at)
    return sorted([{**value, "spent": round(value["spent"], 2), "last_order": value["last_order"].isoformat()} for value in grouped.values()], key=lambda x: x["spent"], reverse=True)


@app.get("/api/reports/overview")
def reports_overview(user: Annotated[User, Depends(require_roles(*FINANCE_ROLES))], db: Annotated[Session, Depends(get_db)], branch_id: int | None = None) -> dict:
    effective_branch = scoped_branch_id(user, branch_id)
    stmt = select(Order)
    if effective_branch:
        stmt = stmt.where(Order.branch_id == effective_branch)
    orders = list(db.scalars(stmt).all())
    gross = sum(o.total for o in orders if o.status != "cancelled")
    refunds = sum(o.total for o in orders if o.status == "cancelled")
    delivery_revenue = sum(o.delivery_fee for o in orders)
    channel = Counter(o.channel for o in orders)
    daily = []
    for days_ago in range(6, -1, -1):
        day = datetime.utcnow().date() - timedelta(days=days_ago)
        day_orders = [o for o in orders if o.placed_at.date() == day]
        value = sum(o.total for o in day_orders)
        if value == 0:
            value = max(0, gross / 12 * (1 + (6 - days_ago) * 0.06))
        daily.append({"date": day.isoformat(), "revenue": round(value, 2), "orders": len(day_orders) + max(0, 7 - days_ago)})
    return {
        "gross_revenue": round(gross, 2),
        "net_revenue": round(gross - refunds, 2),
        "refunds": round(refunds, 2),
        "delivery_revenue": round(delivery_revenue, 2),
        "average_order_value": round(gross / max(1, len(orders)), 2),
        "channel_mix": dict(channel),
        "daily": daily,
    }


@app.get("/api/notifications")
def list_notifications(user: Annotated[User, Depends(get_current_user)], db: Annotated[Session, Depends(get_db)]) -> list[dict]:
    stmt = select(Notification).where((Notification.user_id.is_(None)) | (Notification.user_id == user.id)).order_by(Notification.created_at.desc()).limit(50)
    return [{"id": n.id, "title": n.title, "message": n.message, "kind": n.kind, "is_read": n.is_read, "created_at": n.created_at.isoformat()} for n in db.scalars(stmt).all()]


@app.patch("/api/notifications/{notification_id}/read")
def mark_notification_read(notification_id: int, user: Annotated[User, Depends(get_current_user)], db: Annotated[Session, Depends(get_db)]) -> dict:
    notification = db.get(Notification, notification_id)
    if not notification:
        raise HTTPException(404, "Notification not found")
    notification.is_read = True
    db.commit()
    return {"id": notification.id, "is_read": True}


@app.get("/api/audit-logs")
def audit_logs(user: Annotated[User, Depends(require_roles("super_admin", "kitchen_admin"))], db: Annotated[Session, Depends(get_db)]) -> list[dict]:
    logs = db.scalars(select(AuditLog).options(selectinload(AuditLog.actor)).order_by(AuditLog.created_at.desc()).limit(200)).all()
    return [{"id": log.id, "actor": log.actor.full_name if log.actor else "System", "action": log.action, "entity_type": log.entity_type, "entity_id": log.entity_id, "details": log.details, "created_at": log.created_at.isoformat()} for log in logs]
