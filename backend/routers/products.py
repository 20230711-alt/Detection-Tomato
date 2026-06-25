# backend/routers/products.py
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from .. import models, auth
from ..database import get_db

router = APIRouter(tags=["Products"])

class ProductSchema(BaseModel):
    name: str
    description: str
    price: float
    stock: int
    image_url: str = ""
    diseases: str = ""
    unit: str = "chai"

@router.get("/api/products")
def get_products(disease: str = "", db: Session = Depends(get_db)):
    query = db.query(models.Product).filter(models.Product.is_active == True)
    if disease:
        query = query.filter(models.Product.diseases.contains(disease))
    products = query.all()
    return [{
        "id": p.id, "name": p.name, "description": p.description,
        "price": p.price, "stock": p.stock, "image_url": p.image_url,
        "diseases": p.diseases, "unit": p.unit
    } for p in products]

@router.get("/api/products/{product_id}")
def get_product(product_id: int, db: Session = Depends(get_db)):
    p = db.query(models.Product).filter(models.Product.id == product_id).first()
    if not p:
        raise HTTPException(status_code=404, detail="Không tìm thấy sản phẩm")
    return {"id": p.id, "name": p.name, "description": p.description,
            "price": p.price, "stock": p.stock, "image_url": p.image_url,
            "diseases": p.diseases, "unit": p.unit}

@router.get("/api/admin/products")
def admin_get_products(db: Session = Depends(get_db), _=Depends(auth.get_admin)):
    products = db.query(models.Product).all()
    return [{"id": p.id, "name": p.name, "price": p.price, "stock": p.stock,
             "diseases": p.diseases, "is_active": p.is_active, "unit": p.unit} for p in products]

@router.post("/api/admin/products")
def admin_create_product(data: ProductSchema, db: Session = Depends(get_db), _=Depends(auth.get_admin)):
    product = models.Product(**data.dict())
    db.add(product)
    db.commit()
    db.refresh(product)
    return {"message": "Thêm sản phẩm thành công", "id": product.id}

@router.put("/api/admin/products/{product_id}")
def admin_update_product(product_id: int, data: ProductSchema, db: Session = Depends(get_db), _=Depends(auth.get_admin)):
    product = db.query(models.Product).filter(models.Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Không tìm thấy sản phẩm")
    for key, value in data.dict().items():
        setattr(product, key, value)
    db.commit()
    return {"message": "Cập nhật thành công"}

@router.delete("/api/admin/products/{product_id}")
def admin_delete_product(product_id: int, db: Session = Depends(get_db), _=Depends(auth.get_admin)):
    product = db.query(models.Product).filter(models.Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Không tìm thấy sản phẩm")
    product.is_active = False
    db.commit()
    return {"message": "Xóa thành công"}