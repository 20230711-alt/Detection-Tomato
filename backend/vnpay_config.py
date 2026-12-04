# backend/vnpay_config.py
import os
from dotenv import load_dotenv

load_dotenv()


class VNPayConfig:
    # Thông tin từ VNPay cấp
    vnp_TmnCode = os.getenv('VNP_TMN_CODE', 'YOUR_TMN_CODE')
    vnp_HashSecret = os.getenv('VNP_HASH_SECRET', 'YOUR_HASH_SECRET')
    vnp_Url = os.getenv('VNP_URL', 'https://sandbox.vnpayment.vn/paymentv2/vpcpay.html')
    vnp_ReturnUrl = os.getenv('VNP_RETURN_URL', 'http://localhost:8000/api/payment/vnpay_return')
    vnp_ApiUrl = os.getenv('VNP_API_URL', 'https://sandbox.vnpayment.vn/merchant_webapi/api/transaction')

    # Các tham số mặc định
    vnp_Version = '2.1.0'
    vnp_Command = 'pay'
    vnp_OrderType = 'other'
    vnp_Locale = 'vn'
    vnp_CurrCode = 'VND'