from __future__ import annotations

from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from .auth import hash_password
from .models import (
    Branch,
    Delivery,
    InventoryItem,
    MenuItem,
    Notification,
    Order,
    OrderItem,
    Supplier,
    User,
)

DEMO_PASSWORD = "Kitchen123!"


def seed_database(db: Session) -> None:
    if db.scalar(select(User.id).limit(1)):
        return

    branches = [
        Branch(name="Connaught Place Kitchen", city="New Delhi", address="Block A, Connaught Place", phone="+91 98765 10001", capacity_per_hour=180),
        Branch(name="Koramangala Kitchen", city="Bengaluru", address="5th Block, Koramangala", phone="+91 98765 10002", capacity_per_hour=150),
        Branch(name="Indiranagar Kitchen", city="Bengaluru", address="100 Feet Road, Indiranagar", phone="+91 98765 10003", capacity_per_hour=130),
    ]
    db.add_all(branches)
    db.flush()

    users = [
        User(full_name="Arjun Kapoor", email="admin@kitchenops.io", password_hash=hash_password(DEMO_PASSWORD), role="super_admin"),
        User(full_name="Meera Nair", email="kitchenadmin@kitchenops.io", password_hash=hash_password(DEMO_PASSWORD), role="kitchen_admin", branch_id=branches[0].id),
        User(full_name="Rohit Sharma", email="manager@kitchenops.io", password_hash=hash_password(DEMO_PASSWORD), role="branch_manager", branch_id=branches[0].id),
        User(full_name="Chef Kavya", email="chef@kitchenops.io", password_hash=hash_password(DEMO_PASSWORD), role="chef", branch_id=branches[0].id),
        User(full_name="Imran Khan", email="inventory@kitchenops.io", password_hash=hash_password(DEMO_PASSWORD), role="inventory_manager", branch_id=branches[0].id),
        User(full_name="Sanjay Kumar", email="dispatcher@kitchenops.io", password_hash=hash_password(DEMO_PASSWORD), role="dispatcher", branch_id=branches[0].id),
        User(full_name="Rahul Singh", email="rider@kitchenops.io", password_hash=hash_password(DEMO_PASSWORD), role="delivery_agent", branch_id=branches[0].id),
        User(full_name="Neha Gupta", email="finance@kitchenops.io", password_hash=hash_password(DEMO_PASSWORD), role="finance_analyst"),
        User(full_name="Ananya Das", email="support@kitchenops.io", password_hash=hash_password(DEMO_PASSWORD), role="support_agent"),
        User(full_name="Amit Gupta", email="customer@kitchenops.io", password_hash=hash_password(DEMO_PASSWORD), role="customer", phone="+91 9801001234"),
    ]
    db.add_all(users)
    db.flush()

    menu_specs = [
        ("Paneer Butter Masala", "North Indian", 249, 18, "Curry", "https://images.unsplash.com/photo-1603894584373-5ac82b2ae398?w=500"),
        ("Veg Biryani", "Rice & Biryani", 219, 22, "Rice", "https://images.unsplash.com/photo-1563379926898-05f4575a45d8?w=500"),
        ("Chicken Tikka Bowl", "Healthy Bowls", 299, 16, "Grill", "https://images.unsplash.com/photo-1601050690597-df0568f70950?w=500"),
        ("Hakka Noodles", "Chinese", 199, 14, "Wok", "https://images.unsplash.com/photo-1612929633738-8fe44f7ec841?w=500"),
        ("Dal Makhani Combo", "Combos", 279, 20, "Curry", "https://images.unsplash.com/photo-1546833999-b9f581a1996d?w=500"),
        ("Chocolate Brownie", "Desserts", 129, 8, "Dessert", "https://images.unsplash.com/photo-1606313564200-e75d5e30476c?w=500"),
    ]
    menu_items: list[MenuItem] = []
    for branch in branches:
        for name, category, price, prep, station, image in menu_specs:
            menu_items.append(MenuItem(branch_id=branch.id, name=name, category=category, price=price, preparation_minutes=prep, station=station, image_url=image))
    db.add_all(menu_items)
    db.flush()

    inv_specs = [
        ("Paneer", "kg", 2.5, 8, 340, "Fresh Farms", "2026-07-22"),
        ("Basmati Rice", "kg", 24, 10, 120, "Grain House", "2027-01-10"),
        ("Butter", "kg", 1.2, 5, 520, "DairyPure", "2026-07-21"),
        ("Chicken Breast", "kg", 12, 7, 290, "Prime Poultry", "2026-07-20"),
        ("Cooking Oil", "litre", 19, 10, 145, "Healthy Oils", "2026-12-31"),
        ("Flour", "kg", 28, 12, 48, "Grain House", "2026-11-18"),
        ("Gas Cylinder", "unit", 2, 4, 1150, "Bharat Gas", None),
    ]
    for b_index, branch in enumerate(branches, start=1):
        for i, (name, unit, qty, reorder, cost, supplier, expiry) in enumerate(inv_specs, start=1):
            db.add(InventoryItem(branch_id=branch.id, name=name, sku=f"BR{b_index}-{i:03d}", unit=unit, quantity=qty + b_index, reorder_level=reorder, cost_per_unit=cost, supplier_name=supplier, expiry_date=expiry))

    suppliers = [
        Supplier(name="Fresh Farms", contact_person="Raj Malhotra", phone="+91 90000 10001", email="orders@freshfarms.example", rating=4.8),
        Supplier(name="Grain House", contact_person="Pooja Shah", phone="+91 90000 10002", email="sales@grainhouse.example", rating=4.6),
        Supplier(name="Prime Poultry", contact_person="Sameer Khan", phone="+91 90000 10003", email="supply@primepoultry.example", rating=4.7),
    ]
    db.add_all(suppliers)

    channels = ["Zomato", "Swiggy", "Direct", "Uber Eats"]
    statuses = ["pending", "accepted", "preparing", "ready", "dispatched", "delivered", "preparing", "ready"]
    customers = ["Priya Nair", "Amit Gupta", "Neha Verma", "Karan Malhotra", "Riya Sen", "Vikram Joshi", "Sara Ali", "Kabir Das"]
    first_branch_items = [m for m in menu_items if m.branch_id == branches[0].id]
    orders: list[Order] = []
    for idx in range(8):
        chosen = [first_branch_items[idx % len(first_branch_items)], first_branch_items[(idx + 1) % len(first_branch_items)]]
        subtotal = chosen[0].price + chosen[1].price
        tax = round(subtotal * 0.05, 2)
        order = Order(
            order_number=f"ORD-{8752-idx}",
            branch_id=branches[0].id,
            customer_name=customers[idx],
            customer_phone=f"+91 98{idx:02d}001234",
            channel=channels[idx % len(channels)],
            status=statuses[idx],
            delivery_address=f"Sector {idx + 1}, New Delhi",
            subtotal=subtotal,
            tax=tax,
            delivery_fee=35,
            total=subtotal + tax + 35,
            promised_minutes=35,
            placed_at=datetime.utcnow() - timedelta(minutes=idx * 7 + 2),
        )
        order.items = [
            OrderItem(menu_item_id=item.id, item_name=item.name, quantity=1, unit_price=item.price, station=item.station)
            for item in chosen
        ]
        db.add(order)
        orders.append(order)
    db.flush()

    rider = users[6]
    for order in orders:
        if order.status in {"ready", "dispatched", "delivered"}:
            db.add(Delivery(order_id=order.id, agent_id=rider.id if order.status != "ready" else None, status="out_for_delivery" if order.status == "dispatched" else ("delivered" if order.status == "delivered" else "unassigned"), eta_minutes=18 + order.id % 8, current_lat=28.6315, current_lng=77.2167))

    notifications = [
        Notification(title="New order received", message="Order ORD-8752 requires acceptance.", kind="order"),
        Notification(title="Low stock alert", message="Paneer and Butter are below their reorder levels.", kind="warning"),
        Notification(title="Delivery update", message="Rider Rahul is approaching the customer location.", kind="delivery"),
        Notification(title="Daily report ready", message="The branch operations summary is available.", kind="report"),
    ]
    db.add_all(notifications)
    db.commit()
