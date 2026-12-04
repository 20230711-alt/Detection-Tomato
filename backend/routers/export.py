import io
import os
import json
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image as RLImage, Table, TableStyle
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

from .. import models, auth
from ..database import get_db

router = APIRouter(tags=["Export"])


def register_vietnamese_font():
    """
    Ưu tiên font bundle sẵn trong project, fallback sang font hệ thống.
    Font phải hỗ trợ đầy đủ Unicode tiếng Việt.
    """
    # Thư mục chứa font, đặt cạnh file export.py
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    FONT_DIR = os.path.join(BASE_DIR, '..', 'assets', 'fonts')

    font_paths = [
        # ✅ Font bundle trong project (ưu tiên nhất)
        os.path.join(FONT_DIR, 'Roboto-Regular.ttf'),
        os.path.join(FONT_DIR, 'NotoSans-Regular.ttf'),
        os.path.join(FONT_DIR, 'DejaVuSans.ttf'),

        # Font hệ thống Linux
        '/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf',
        '/usr/share/fonts/noto/NotoSans-Regular.ttf',
        '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',

        # Font hệ thống Windows
        'C:\\Windows\\Fonts\\arial.ttf',
        'C:\\Windows\\Fonts\\segoeui.ttf',
    ]

    for font_path in font_paths:
        try:
            abs_path = os.path.abspath(font_path)
            if os.path.exists(abs_path):
                pdfmetrics.registerFont(TTFont('UnicodeFont', abs_path))
                print(f"✅ Dùng font: {abs_path}")
                return 'UnicodeFont'
        except Exception as e:
            print(f"⚠️  Bỏ qua font {font_path}: {e}")
            continue

    print("❌ Không tìm được font Unicode — tiếng Việt sẽ bị lỗi!")
    return 'Helvetica'


def get_styles(font_name):
    return {
        'title': ParagraphStyle('t1', fontSize=16, fontName=font_name,
                                textColor=colors.HexColor('#166534'),
                                spaceAfter=8, alignment=1),
        'header': ParagraphStyle('t2', fontSize=12, fontName=font_name,
                                 textColor=colors.HexColor('#1e293b'),
                                 spaceAfter=6),
        'body': ParagraphStyle('t3', fontSize=10, fontName=font_name,
                               textColor=colors.HexColor('#334155'),
                               spaceAfter=4),
    }


def build_detection_table(detections, font_name):
    table_data = [['STT', 'Tên bệnh', 'Tiếng Việt', 'Độ tin cậy', 'Khuyến nghị']]
    for i, d in enumerate(detections):
        advice = d.get('advice', 'Tham khảo ý kiến chuyên gia')
        advice = advice[:55] + '...' if len(advice) > 55 else advice
        table_data.append([
            str(i + 1),
            d.get('class', 'Unknown'),
            d.get('class_vi', 'Không xác định'),
            f"{d.get('confidence', 0)}%",
            advice
        ])
    table = Table(table_data, colWidths=[30, 90, 100, 55, 200])
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#166534')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, -1), font_name),   # ← QUAN TRỌNG
        ('FONTSIZE', (0, 0), (-1, 0), 9),
        ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#f8fafc')),
        ('FONTSIZE', (0, 1), (-1, -1), 8),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#e2e8f0')),
        ('PADDING', (0, 0), (-1, -1), 5),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('ALIGN', (3, 0), (3, -1), 'CENTER'),
    ]))
    return table


def build_top3_table(top3, font_name):
    top3_data = [['STT', 'Bệnh', 'Tiếng Việt', 'Độ tin cậy']]
    for i, top in enumerate(top3, 1):
        top3_data.append([
            str(i),
            top.get('class', 'Unknown'),
            top.get('class_vi', 'Không xác định'),
            f"{top.get('confidence', 0)}%"
        ])
    table = Table(top3_data, colWidths=[30, 100, 120, 80])
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#f59e0b')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, -1), font_name),   # ← QUAN TRỌNG
        ('FONTSIZE', (0, 0), (-1, 0), 9),
        ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#fff7ed')),
        ('FONTSIZE', (0, 1), (-1, -1), 8),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#fed7aa')),
        ('PADDING', (0, 0), (-1, -1), 5),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('ALIGN', (3, 0), (3, -1), 'CENTER'),
    ]))
    return table


def build_common_header(story, styles, current_user, history, model_name):
    story.append(Paragraph("HỆ THỐNG NHẬN DIỆN BỆNH LÁ CÀ CHUA", styles['title']))
    story.append(Paragraph("BÁO CÁO KẾT QUẢ PHÂN TÍCH", styles['header']))
    story.append(Spacer(1, 10))
    story.append(Paragraph(f"Người dùng: {current_user.username}", styles['body']))
    story.append(Paragraph(f"Email: {current_user.email}", styles['body']))
    story.append(Paragraph(f"Thời gian: {history.created_at.strftime('%d/%m/%Y %H:%M:%S')}", styles['body']))
    story.append(Paragraph(f"Mô hình: {model_name}", styles['body']))

    status_text = "CÓ BỆNH - Cần xử lý ngay!" if history.has_disease else "KHỎE MẠNH"
    status_color = colors.HexColor('#ef4444') if history.has_disease else colors.HexColor('#22c55e')
    status_style = ParagraphStyle('status', fontSize=11,
                                  fontName=styles['body'].fontName,
                                  textColor=status_color, spaceAfter=15)
    story.append(Paragraph(f"Trạng thái: {status_text}", status_style))
    story.append(Spacer(1, 15))


@router.get("/api/export-pdf/{history_id}")
async def export_pdf(
        history_id: int,
        db: Session = Depends(get_db),
        current_user: models.User = Depends(auth.get_current_user)
):
    history = db.query(models.History).filter(
        models.History.id == history_id,
        models.History.user_id == current_user.id
    ).first()
    if not history:
        raise HTTPException(status_code=404, detail="Không tìm thấy lịch sử")

    detections = json.loads(history.result)
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, topMargin=30, bottomMargin=30)

    font_name = register_vietnamese_font()
    styles = get_styles(font_name)
    story = []

    build_common_header(story, styles, current_user, history, "YOLO")

    img_path = history.image_url.lstrip('/')
    try:
        if os.path.exists(img_path):
            story.append(RLImage(img_path, width=400, height=280))
            story.append(Spacer(1, 15))
    except Exception:
        pass

    if detections:
        story.append(Paragraph("CHI TIẾT PHÁT HIỆN:", styles['header']))
        story.append(build_detection_table(detections, font_name))
    else:
        story.append(Paragraph("Không phát hiện bệnh nào.", styles['body']))

    story.append(Spacer(1, 20))
    story.append(Paragraph("--- Báo cáo được tạo từ Hệ thống nhận diện bệnh lá cà chua ---", styles['body']))

    doc.build(story)
    buffer.seek(0)
    return StreamingResponse(
        buffer,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=baocao_yolo_{history_id}.pdf"}
    )


@router.get("/api/export-cnn-pdf/{history_id}")
async def export_cnn_pdf(
        history_id: int,
        db: Session = Depends(get_db),
        current_user: models.User = Depends(auth.get_current_user)
):
    try:
        history = db.query(models.History).filter(
            models.History.id == history_id,
            models.History.user_id == current_user.id
        ).first()
        if not history:
            raise HTTPException(status_code=404, detail="Không tìm thấy lịch sử")

        detections = json.loads(history.result)
        if not isinstance(detections, list):
            detections = [detections]

        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4, topMargin=30, bottomMargin=30)

        font_name = register_vietnamese_font()
        styles = get_styles(font_name)
        story = []

        selected_model = detections[0].get("model_label", "EfficientNet-B0") if detections else "EfficientNet-B0"
        build_common_header(story, styles, current_user, history, f"CNN ({selected_model})")

        img_path = history.image_url.lstrip('/')
        try:
            if os.path.exists(img_path):
                story.append(RLImage(img_path, width=400, height=280))
                story.append(Spacer(1, 15))
        except Exception:
            pass

        if detections:
            story.append(Paragraph("CHI TIẾT PHÁT HIỆN:", styles['header']))
            story.append(build_detection_table(detections, font_name))

            top3 = detections[0].get('top_3', [])
            if top3:
                story.append(Spacer(1, 15))
                story.append(Paragraph("TOP 3 DỰ ĐOÁN:", styles['header']))
                story.append(build_top3_table(top3, font_name))
        else:
            story.append(Paragraph("Không phát hiện bệnh nào.", styles['body']))

        story.append(Spacer(1, 20))
        story.append(Paragraph("--- Báo cáo được tạo từ Hệ thống nhận diện bệnh lá cà chua (CNN) ---", styles['body']))

        doc.build(story)
        buffer.seek(0)
        return StreamingResponse(
            buffer,
            media_type="application/pdf",
            headers={"Content-Disposition": f"attachment; filename=baocao_cnn_{history_id}.pdf"}
        )

    except Exception as e:
        print(f"❌ Lỗi xuất PDF CNN: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Lỗi xuất PDF: {str(e)}")
