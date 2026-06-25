# backend/routers/chatbot.py
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from .. import models, auth
from ..chatbot import get_chat_response

router = APIRouter(tags=["Chatbot"])

class ChatSchema(BaseModel):
    message: str
    diseases: list[str] = []

@router.post("/api/chat")
async def chat(data: ChatSchema, current_user: models.User = Depends(auth.get_current_user)):
    reply = await get_chat_response(data.message, data.diseases)
    return {"reply": reply}