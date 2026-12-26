from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from typing import List, Optional
from app.core.database import get_db
from app.models.models import ChatSession, ChatMessage, User
from app.schemas.schemas import ChatMessageCreate, ChatMessageOut
from app.rag.assistant import rag_assistant
from app.api.auth import get_current_user

router = APIRouter(prefix="/chat", tags=["AI Assistant (RAG)"])


@router.post("", response_model=ChatMessageOut)
def chat_with_assistant(
    msg_in: ChatMessageCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    session_id = msg_in.session_id
    if not session_id:
        existing_session = db.query(ChatSession).filter(
            ChatSession.user_id == current_user.id
        ).order_by(ChatSession.created_at.desc()).first()
        if existing_session:
            session_id = existing_session.id
        else:
            new_session = ChatSession(title="Bridge Inspection Analysis", user_id=current_user.id)
            db.add(new_session)
            db.commit()
            db.refresh(new_session)
            session_id = new_session.id

    user_msg = ChatMessage(
        session_id=session_id,
        role="user",
        content=msg_in.content,
    )
    db.add(user_msg)
    db.commit()

    rag_result = rag_assistant.answer_query(
        query=msg_in.content,
        db=db,
        bridge_id=msg_in.bridge_id,
    )

    assistant_msg = ChatMessage(
        session_id=session_id,
        role="assistant",
        content=rag_result["answer"],
        sources=rag_result["sources"],
    )
    db.add(assistant_msg)
    db.commit()
    db.refresh(assistant_msg)
    return assistant_msg


@router.get("/history", response_model=List[ChatMessageOut])
def get_chat_history(
    session_id: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if not session_id:
        latest_session = db.query(ChatSession).filter(
            ChatSession.user_id == current_user.id
        ).order_by(ChatSession.created_at.desc()).first()
        if not latest_session:
            return []
        session_id = latest_session.id

    return db.query(ChatMessage).filter(
        ChatMessage.session_id == session_id
    ).order_by(ChatMessage.created_at.asc()).all()
