# backend/routers/admin.py
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from .. import models, auth
from ..database import get_db

router = APIRouter(tags=["Admin"])

@router.get("/api/admin/users")
def get_users(db: Session = Depends(get_db), _=Depends(auth.get_admin)):
    users = db.query(models.User).all()
    return [{"id": u.id, "username": u.username, "email": u.email,
             "role": u.role, "is_active": u.is_active, "created_at": str(u.created_at)} for u in users]

@router.put("/api/admin/users/{user_id}/toggle")
def toggle_user(user_id: int, db: Session = Depends(get_db), _=Depends(auth.get_admin)):
    user = db.query(models.User).filter(models.User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="Không tìm thấy người dùng")
    user.is_active = not user.is_active
    db.commit()
    return {"message": "Cập nhật thành công", "is_active": user.is_active}

@router.delete("/api/admin/users/{user_id}")
def delete_user(user_id: int, db: Session = Depends(get_db), _=Depends(auth.get_admin)):
    user = db.query(models.User).filter(models.User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="Không tìm thấy người dùng")
    db.delete(user)
    db.commit()
    return {"message": "Xóa thành công"}

@router.get("/api/admin/histories")
def get_all_histories(db: Session = Depends(get_db), _=Depends(auth.get_admin)):
    histories = db.query(models.History).order_by(models.History.created_at.desc()).limit(100).all()
    return [{"id": h.id, "username": h.user.username, "image_url": h.image_url,
             "has_disease": h.has_disease, "created_at": str(h.created_at)} for h in histories]