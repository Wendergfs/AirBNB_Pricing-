"""
/api/v1/chat  — RAG Chatbot endpoints
"""
import uuid
from typing import List, Optional
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.chatbot.engine import chatbot

router = APIRouter(prefix="/chat", tags=["Chatbot"])


class ChatRequest(BaseModel):
    message:    str
    session_id: Optional[str] = None


class ChatResponse(BaseModel):
    session_id: str
    answer:     str
    sources:    List[dict]
    turn:       int


@router.post("/message", response_model=ChatResponse)
def send_message(payload: ChatRequest):
    """Send a message to the RAG pricing chatbot."""
    if not payload.message.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty")

    session_id = payload.session_id or f"anon_{uuid.uuid4().hex[:8]}"
    result     = chatbot.chat(session_id, payload.message.strip())
    return ChatResponse(**result)


@router.get("/history/{session_id}")
def get_history(session_id: str):
    """Get conversation history for a session."""
    return chatbot.get_history(session_id)


@router.delete("/session/{session_id}")
def clear_session(session_id: str):
    """Clear a chat session's history."""
    chatbot.clear_session(session_id)
    return {"message": "Session cleared"}


@router.get("/suggestions")
def get_suggestions():
    """Suggested questions for the chat UI."""
    return [
        {"question": "What is the best price for a villa in Djerba in high season?",  "category": "Tunisia"},
        {"question": "How does having a pool affect my Airbnb price in Tunisia?",      "category": "Amenities"},
        {"question": "Which Tunisian city has the highest monthly revenue?",           "category": "Tunisia"},
        {"question": "How much more expensive is High season vs Low season?",          "category": "Seasonality"},
        {"question": "What is the average Airbnb price in New York?",                  "category": "Global"},
        {"question": "How do I use the price predictor?",                              "category": "Platform"},
        {"question": "What does market position mean in my prediction result?",        "category": "Platform"},
        {"question": "Is Paris or London more expensive on Airbnb?",                   "category": "Global"},
        {"question": "How can I increase my occupancy rate in Tunisia?",               "category": "Strategy"},
        {"question": "Which amenities should I add to my apartment in Sousse?",        "category": "Amenities"},
        {"question": "How does the admin panel work?",                                 "category": "Platform"},
        {"question": "What is the difference between penthouse and apartment pricing?", "category": "Tunisia"},
    ]
