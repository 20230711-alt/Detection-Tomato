# backend/routers/history.py
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
import json
from .. import models, auth
from ..database import get_db

router = APIRouter(tags=["History"])

@router.get("/api/history")
def get_history(db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_user)):
    histories = db.query(models.History).filter(
        models.History.user_id == current_user.id
    ).order_by(models.History.created_at.desc()).all()
    return [{"id": h.id, "image_url": h.image_url, "result": json.loads(h.result),
             "has_disease": h.has_disease, "created_at": str(h.created_at)} for h in histories]