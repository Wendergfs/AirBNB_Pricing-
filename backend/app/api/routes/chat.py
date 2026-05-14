from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.auth.models import UserDB
from app.auth.utils import get_current_user_optional
from app.core.database import get_db
from app.models.schemas import ChatRequest, ChatResponse, ChatSuggestionsResponse
from app.services.chatbot import reply as chatbot_reply
from app.services.chatbot import suggestions_response

router = APIRouter(prefix="/assistant", tags=["AI Assistant"])


@router.post("/chat", response_model=ChatResponse)
def chat(
    payload: ChatRequest,
    db: Session = Depends(get_db),
    current_user: UserDB | None = Depends(get_current_user_optional),
):
    return chatbot_reply(
        db,
        message=payload.message,
        user=current_user,
        session_id=payload.session_id,
        property_id=payload.property_id,
        prediction_id=payload.prediction_id,
        language=payload.language,
        image_data=payload.image_data,
        image_mime=payload.image_mime,
        image_name=payload.image_name,
    )


@router.get("/suggestions", response_model=ChatSuggestionsResponse)
def suggestions(current_user: UserDB | None = Depends(get_current_user_optional)):
    return suggestions_response(current_user)


@router.post("/message", response_model=ChatResponse, include_in_schema=False)
def legacy_chat(
    payload: ChatRequest,
    db: Session = Depends(get_db),
    current_user: UserDB | None = Depends(get_current_user_optional),
):
    return chat(payload, db, current_user)
