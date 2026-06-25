# backend/routers/pages.py
from fastapi import APIRouter
from fastapi.responses import FileResponse

router = APIRouter()

@router.get("/")
def root():
    from fastapi.responses import RedirectResponse
    return RedirectResponse(url="/home")

@router.get("/login")
def login_page():
    return FileResponse("static/pages/login.html")

@router.get("/register")
def register_page():
    return FileResponse("static/pages/register.html")

@router.get("/home")
def home_page():
    return FileResponse("static/pages/index.html")

@router.get("/history-page")
def history_page():
    return FileResponse("static/pages/history.html")

@router.get("/admin-page")
def admin_page():
    return FileResponse("static/pages/admin.html")

@router.get("/shop")
def shop_page():
    return FileResponse("static/pages/shop.html")

@router.get("/cart")
def cart_page():
    return FileResponse("static/pages/cart.html")

@router.get("/orders-page")
def orders_page():
    return FileResponse("static/pages/orders.html")

@router.get("/admin-products")
def admin_products_page():
    return FileResponse("static/pages/admin_products.html")

@router.get("/payment-result")           # ← THÊM MỚI
def payment_result_page():
    return FileResponse("static/pages/payment_result.html")