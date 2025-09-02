import json
from typing import Dict, List
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from .models import Base, Order, OrderItem
import os

DB_URL = os.getenv("DATABASE_URL", "sqlite:///./data/app.db")
ENGINE = create_engine(DB_URL, echo=False, future=True)
Base.metadata.create_all(ENGINE)

with open("/app/menu.json", "r", encoding="utf-8") as f:
    MENU = json.load(f)
ITEMS_BY_SKU: Dict[str, dict] = {i["sku"]: i for i in MENU["items"]}
DELIVERY_FEE = float(os.getenv("DELIVERY_FEE", 7.9))
TAX_RATE = float(os.getenv("TAX_RATE", 0.0))

class OrderService:
    def __init__(self):
        self.engine = ENGINE

    def create_or_get_draft(self, phone: str | None = None) -> Order:
        with Session(self.engine) as s:
            if phone:
                row = s.execute(select(Order).where(Order.phone == phone, Order.status == "draft")).scalar_one_or_none()
                if row:
                    return row
            o = Order(phone=phone, status="draft")
            s.add(o); s.commit(); s.refresh(o)
            return o

    def add_items(self, order_id: int, items: List[dict]):
        with Session(self.engine) as s:
            o = s.get(Order, order_id)
            assert o, "order not found"
            for it in items:
                sku = it.get("sku")
                qty = int(it.get("qty", 1))
                ref = ITEMS_BY_SKU.get(sku)
                if not ref:
                    continue
                name = ref["name"]
                unit_price = float(ref["price"]) if it.get("unit_price") is None else float(it["unit_price"])
                s.add(OrderItem(order_id=o.id, sku=sku, name=name, qty=qty, unit_price=unit_price))
            s.commit()

    def summarize(self, order_id: int) -> dict:
        with Session(self.engine) as s:
            o = s.get(Order, order_id)
            assert o
            rows = s.execute(select(OrderItem).where(OrderItem.order_id == order_id)).scalars().all()
            subtotal = sum(r.qty * r.unit_price for r in rows)
            tax = round(subtotal * TAX_RATE, 2)
            grand = round(subtotal + DELIVERY_FEE + tax, 2)
            return {
                "id": o.id,
                "customer_name": o.customer_name,
                "address": o.address,
                "items": [
                    {
                        "sku": r.sku,
                        "name": r.name,
                        "qty": r.qty,
                        "unit_price": r.unit_price,
                        "total": round(r.qty * r.unit_price, 2),
                    }
                    for r in rows
                ],
                "subtotal": round(subtotal, 2),
                "delivery_fee": DELIVERY_FEE,
                "tax": tax,
                "grand_total": grand,
                "status": o.status,
            }

    def update_customer(self, order_id: int, **kwargs):
        with Session(self.engine) as s:
            o = s.get(Order, order_id)
            assert o
            for k, v in kwargs.items():
                if hasattr(o, k) and v is not None:
                    setattr(o, k, v)
            s.commit()

    def confirm(self, order_id: int):
        with Session(self.engine) as s:
            o = s.get(Order, order_id)
            assert o
            o.status = "confirmed"
            s.commit()
