# backend/routers/orders.py
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from .. import models, auth
from ..database import get_db

router = APIRouter(tags=["Orders"])

class OrderSchema(BaseModel):
    items: list[dict]
    address: str
    phone: str
    note: str = ""

@router.post("/api/orders")
def create_order(data: OrderSchema, db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_user)):
    total = 0
    order_items = []
    for item in data.items:
        product = db.query(models.Product).filter(models.Product.id == item["product_id"]).first()
        if not product:
            raise HTTPException(status_code=404, detail=f"Sản phẩm {item['product_id']} không tồn tại")
        if product.stock < item["quantity"]:
            raise HTTPException(status_code=400, detail=f"Sản phẩm {product.name} không đủ hàng")
        total += product.price * item["quantity"]
        order_items.append({"product": product, "quantity": item["quantity"], "price": product.price})

    order = models.Order(
        user_id=current_user.id,
        total_amount=total,
        address=data.address,
        phone=data.phone,
        note=data.note,
        status="pending"
    )
    db.add(order)
    db.flush()

    for item in order_items:
        oi = models.OrderItem(
            order_id=order.id,
            product_id=item["product"].id,
            quantity=item["quantity"],
            price=item["price"]
        )
        db.add(oi)
        item["product"].stock -= item["quantity"]

    db.commit()
    return {"message": "Đặt hàng thành công!", "order_id": order.id, "total": total}

@router.get("/api/orders")
def get_orders(db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_user)):
    orders = db.query(models.Order).filter(
        models.Order.user_id == current_user.id
    ).order_by(models.Order.created_at.desc()).all()
    return [{
        "id": o.id, "total_amount": o.total_amount, "status": o.status,
        "address": o.address, "phone": o.phone, "created_at": str(o.created_at),
        "items": [{"product_name": i.product.name, "quantity": i.quantity, "price": i.price} for i in o.items]
    } for o in orders]

@router.get("/api/admin/orders")
def admin_get_orders(db: Session = Depends(get_db), _=Depends(auth.get_admin)):
    orders = db.query(models.Order).order_by(models.Order.created_at.desc()).all()
    return [{
        "id": o.id, "username": o.user.username, "total_amount": o.total_amount,
        "status": o.status, "phone": o.phone, "address": o.address,
        "created_at": str(o.created_at),
        "items": [{"product_name": i.product.name, "quantity": i.quantity, "price": i.price} for i in o.items]
    } for o in orders]

@router.put("/api/admin/orders/{order_id}/status")
def update_order_status(order_id: int, status: str, db: Session = Depends(get_db), _=Depends(auth.get_admin)):
    order = db.query(models.Order).filter(models.Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Không tìm thấy đơn hàng")
    order.status = status
    db.commit()
    return {"message": "Cập nhật thành công"}