# backend/routers/__init__.py
from .pages import router as pages_router
from .auth import router as auth_router
from .predict import router as predict_router
from .history import router as history_router
from .admin import router as admin_router
from .products import router as products_router
from .orders import router as orders_router
from .export import router as export_router
from .chatbot import router as chatbot_router
from .payment import router as payment_router
# và thêm 'payment_router' vào __all__

__all__ = [
    'pages_router',
    'auth_router',
    'predict_router',
    'history_router',
    'admin_router',
    'products_router',
    'orders_router',
    'export_router',
    'chatbot_router'
]