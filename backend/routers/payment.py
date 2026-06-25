# backend/routers/payment.py
import hashlib
import hmac
import urllib.parse
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session
from pydantic import BaseModel

from .. import models, auth
from ..database import get_db
from ..vnpay_config import VNPayConfig

router = APIRouter(tags=["Payment"])


# ─────────────────────────────────────────────
# Helper: tạo chữ ký HMAC-SHA512
# ─────────────────────────────────────────────
def hmacsha512(key: str, data: str) -> str:
    return hmac.new(
        key.encode("utf-8"),
        data.encode("utf-8"),
        hashlib.sha512
    ).hexdigest()


def build_vnpay_url(order_id: int, amount: int, order_info: str,
                    ip_addr: str, txn_ref: str) -> str:
    """Tạo URL thanh toán VNPay."""
    params = {
        "vnp_Version":    VNPayConfig.vnp_Version,
        "vnp_Command":    VNPayConfig.vnp_Command,
        "vnp_TmnCode":    VNPayConfig.vnp_TmnCode,
        "vnp_Amount":     str(amount * 100),          # VNPay tính theo đơn vị 1/100 VND
        "vnp_CurrCode":   VNPayConfig.vnp_CurrCode,
        "vnp_TxnRef":     txn_ref,
        "vnp_OrderInfo":  order_info,
        "vnp_OrderType":  VNPayConfig.vnp_OrderType,
        "vnp_Locale":     VNPayConfig.vnp_Locale,
        "vnp_ReturnUrl":  VNPayConfig.vnp_ReturnUrl,
        "vnp_IpAddr":     ip_addr,
        "vnp_CreateDate": datetime.now().strftime("%Y%m%d%H%M%S"),
    }

    # Sắp xếp theo key để tạo chữ ký
    sorted_params = sorted(params.items())
    query_string  = "&".join(f"{k}={urllib.parse.quote_plus(str(v))}" for k, v in sorted_params)
    secure_hash   = hmacsha512(VNPayConfig.vnp_HashSecret, query_string)

    payment_url = f"{VNPayConfig.vnp_Url}?{query_string}&vnp_SecureHash={secure_hash}"
    return payment_url


# ─────────────────────────────────────────────
# Schema
# ─────────────────────────────────────────────
class CreatePaymentSchema(BaseModel):
    order_id: int


# ─────────────────────────────────────────────
# POST /api/payment/create
# ─────────────────────────────────────────────
@router.post("/api/payment/create")
async def create_payment(
    data: CreatePaymentSchema,
    request: Request,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    """Tạo URL thanh toán VNPay cho đơn hàng."""
    order = db.query(models.Order).filter(
        models.Order.id == data.order_id,
        models.Order.user_id == current_user.id
    ).first()

    if not order:
        raise HTTPException(status_code=404, detail="Không tìm thấy đơn hàng")

    if order.status not in ("pending", "unpaid"):
        raise HTTPException(status_code=400, detail="Đơn hàng không thể thanh toán")

    # Tạo mã tham chiếu duy nhất: orderId + timestamp
    txn_ref   = f"{order.id}_{datetime.now().strftime('%Y%m%d%H%M%S')}"
    amount    = int(order.total_amount)
    order_info = f"Thanh toan don hang #{order.id} - TomatoAI"
    ip_addr   = request.client.host or "127.0.0.1"

    # Lưu bản ghi Payment (trạng thái pending)
    payment = models.Payment(
        order_id       = order.id,
        user_id        = current_user.id,
        vnp_TxnRef     = txn_ref,
        vnp_Amount     = amount,
        status         = "pending",
    )
    db.add(payment)
    db.commit()

    payment_url = build_vnpay_url(order.id, amount, order_info, ip_addr, txn_ref)
    return {"payment_url": payment_url, "txn_ref": txn_ref}


# ─────────────────────────────────────────────
# GET /api/payment/vnpay_return  (VNPay callback)
# ─────────────────────────────────────────────
@router.get("/api/payment/vnpay_return")
async def vnpay_return(request: Request, db: Session = Depends(get_db)):
    """VNPay redirect về URL này sau khi thanh toán."""
    params = dict(request.query_params)

    # Lấy & xóa secure hash để verify
    vnp_secure_hash = params.pop("vnp_SecureHash", "")
    params.pop("vnp_SecureHashType", None)

    # Tạo lại chữ ký từ params trả về
    sorted_params = sorted(params.items())
    query_string  = "&".join(f"{k}={urllib.parse.quote_plus(str(v))}" for k, v in sorted_params)
    check_hash    = hmacsha512(VNPayConfig.vnp_HashSecret, query_string)

    txn_ref      = params.get("vnp_TxnRef", "")
    response_code = params.get("vnp_ResponseCode", "")
    bank_code    = params.get("vnp_BankCode", "")
    trans_no     = params.get("vnp_TransactionNo", "")
    pay_date     = params.get("vnp_PayDate", "")
    amount_raw   = params.get("vnp_Amount", "0")

    # Tìm bản ghi Payment
    payment = db.query(models.Payment).filter(
        models.Payment.vnp_TxnRef == txn_ref
    ).first()

    # ── Thanh toán thành công ──
    if check_hash == vnp_secure_hash and response_code == "00":
        if payment:
            payment.vnp_ResponseCode  = response_code
            payment.vnp_BankCode      = bank_code
            payment.vnp_TransactionNo = trans_no
            payment.vnp_PayDate       = pay_date
            payment.vnp_Amount        = int(amount_raw) // 100
            payment.status            = "success"

            # Cập nhật trạng thái đơn hàng
            order = db.query(models.Order).filter(
                models.Order.id == payment.order_id
            ).first()
            if order:
                order.status = "paid"

            db.commit()

        return RedirectResponse(
            url=f"/payment-result?status=success&txn={txn_ref}&order={payment.order_id if payment else ''}",
            status_code=302
        )

    # ── Thanh toán thất bại / huỷ ──
    else:
        if payment:
            payment.vnp_ResponseCode = response_code
            payment.status           = "failed"
            db.commit()

        return RedirectResponse(
            url=f"/payment-result?status=failed&code={response_code}&txn={txn_ref}",
            status_code=302
        )


# ─────────────────────────────────────────────
# GET /api/payment/status/{order_id}
# ─────────────────────────────────────────────
@router.get("/api/payment/status/{order_id}")
async def payment_status(
    order_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    """Kiểm tra trạng thái thanh toán của đơn hàng."""
    payment = db.query(models.Payment).filter(
        models.Payment.order_id == order_id,
        models.Payment.user_id  == current_user.id
    ).order_by(models.Payment.created_at.desc()).first()

    if not payment:
        return {"status": "not_found"}

    return {
        "status":          payment.status,
        "txn_ref":         payment.vnp_TxnRef,
        "amount":          payment.vnp_Amount,
        "bank_code":       payment.vnp_BankCode,
        "transaction_no":  payment.vnp_TransactionNo,
        "pay_date":        payment.vnp_PayDate,
        "response_code":   payment.vnp_ResponseCode,
    }