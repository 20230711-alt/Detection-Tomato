# backend/main.py
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .database import engine
from . import models
from .routers import (
    pages_router, auth_router, predict_router, history_router,
    admin_router, products_router, orders_router, export_router, chatbot_router
)
from .routers.payment import router as payment_router   # ← THÊM MỚI

# Tạo bảng
models.Base.metadata.create_all(bind=engine)

app = FastAPI(title="Tomato Disease Detection")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory="static"), name="static")

# Đăng ký routers
app.include_router(pages_router)
app.include_router(auth_router)
app.include_router(predict_router)
app.include_router(history_router)
app.include_router(admin_router)
app.include_router(products_router)
app.include_router(orders_router)
app.include_router(export_router)
app.include_router(chatbot_router)
app.include_router(payment_router)   # ← THÊM MỚI