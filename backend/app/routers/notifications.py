from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session, select

from ..auth import current_user
from ..db import get_session
from ..models import Notification, User

router = APIRouter(prefix="/notifications", tags=["notificaciones"])


@router.get("", response_model=list[Notification])
def my_notifications(unread_only: bool = False, user: User = Depends(current_user),
                     session: Session = Depends(get_session)):
    stmt = select(Notification).where(Notification.user_id == user.id).order_by(Notification.created_at.desc())
    if unread_only:
        stmt = stmt.where(Notification.read == False)
    return session.exec(stmt).all()


@router.post("/{notification_id}/read", response_model=Notification)
def mark_read(notification_id: int, user: User = Depends(current_user), session: Session = Depends(get_session)):
    note = session.get(Notification, notification_id)
    if not note or note.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Notificación no encontrada")
    note.read = True
    session.commit()
    session.refresh(note)
    return note
