from sqlalchemy import Column, Integer, String, DateTime, Text, Boolean, ForeignKey, Float
from sqlalchemy.orm import relationship
from datetime import datetime
from .database import Base

class User(Base):
    __tablename__ = "users"
    id         = Column(Integer, primary_key=True, index=True)
    username   = Column(String(50), unique=True, index=True)
    email      = Column(String(100), unique=True, index=True)
    password   = Column(String(255))
    role       = Column(String(20), default="user")
    is_active  = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.now)
    histories  = relationship("History", back_populates="user")
    orders     = relationship("Order", back_populates="user")

class History(Base):
    __tablename__ = "histories"
    id          = Column(Integer, primary_key=True, index=True)
    user_id     = Column(Integer, ForeignKey("users.id"))
    image_url   = Column(String(255))
    result      = Column(Text)
    has_disease = Column(Boolean)
    created_at  = Column(DateTime, default=datetime.now)
    user        = relationship("User", back_populates="histories")

class Product(Base):
    __tablename__ = "products"
    id          = Column(Integer, primary_key=True, index=True)
    name        = Column(String(200))
    description = Column(Text)
    price       = Column(Float)
    stock       = Column(Integer, default=0)
    image_url   = Column(String(255), default="")
    diseases    = Column(String(500))  # danh sách bệnh, ngăn cách bằng dấu phẩy
    unit        = Column(String(50), default="chai")
    is_active   = Column(Boolean, default=True)
    created_at  = Column(DateTime, default=datetime.now)
    order_items = relationship("OrderItem", back_populates="product")

class Order(Base):
    __tablename__ = "orders"
    id           = Column(Integer, primary_key=True, index=True)
    user_id      = Column(Integer, ForeignKey("users.id"))
    total_amount = Column(Float)
    status       = Column(String(50), default="pending")  # pending, paid, shipping, done, cancelled
    address      = Column(Text)
    phone        = Column(String(20))
    note         = Column(Text, default="")
    created_at   = Column(DateTime, default=datetime.now)
    user         = relationship("User", back_populates="orders")
    items        = relationship("OrderItem", back_populates="order")

class OrderItem(Base):
    __tablename__ = "order_items"
    id         = Column(Integer, primary_key=True, index=True)
    order_id   = Column(Integer, ForeignKey("orders.id"))
    product_id = Column(Integer, ForeignKey("products.id"))
    quantity   = Column(Integer)
    price      = Column(Float)
    order      = relationship("Order", back_populates="items")
    product    = relationship("Product", back_populates="order_items")


# backend/models.py - Thêm bảng Payment
class Payment(Base):
    __tablename__ = "payments"
    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("orders.id"))
    user_id = Column(Integer, ForeignKey("users.id"))

    # Thông tin VNPay
    vnp_TransactionNo = Column(String(100), nullable=True)  # Mã giao dịch VNPay
    vnp_ResponseCode = Column(String(10), nullable=True)  # Mã phản hồi
    vnp_BankCode = Column(String(20), nullable=True)  # Mã ngân hàng
    vnp_PayDate = Column(String(20), nullable=True)  # Thời gian thanh toán
    vnp_Amount = Column(Integer, default=0)  # Số tiền (đơn vị VND)
    vnp_TxnRef = Column(String(100), unique=True)  # Mã tham chiếu

    status = Column(String(50), default='pending')  # pending, success, failed
    created_at = Column(DateTime, default=datetime.now)

    # Relationships
    order = relationship("Order", back_populates="payments")
    user = relationship("User", back_populates="payments")


# Cập nhật Order model - thêm relationship
Order.payments = relationship("Payment", back_populates="order")
User.payments = relationship("Payment", back_populates="user")