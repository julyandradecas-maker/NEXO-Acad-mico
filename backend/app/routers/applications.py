from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session, SQLModel, select

from ..auth import current_profile, current_user, require
from ..db import audit, get_session
from ..models import (AuditLog, Notification, Profile, ProfileRead, ProfileStatus, Review, ReviewAction, Role,
                      User, now)

router = APIRouter(prefix="/applications", tags=["postulaciones"])

reviewer = require(Role.validator, Role.admin)

REQUIRED_FOR_SUBMIT = ("first_name", "last_name", "institution", "country", "main_area_id")
RESULT = {
    ReviewAction.approve: (ProfileStatus.approved, "Tu perfil fue aprobado y ya es público en el directorio"),
    ReviewAction.reject: (ProfileStatus.rejected, "Tu postulación fue rechazada"),
    ReviewAction.request_changes: (ProfileStatus.changes_requested, "Tu postulación requiere correcciones"),
}


class ReviewIn(SQLModel):
    action: ReviewAction
    comment: str | None = None


def ensure_complete(profile: Profile) -> None:
    missing = [f for f in REQUIRED_FOR_SUBMIT if not getattr(profile, f)]
    if missing:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, f"Faltan campos obligatorios: {', '.join(missing)}")


def avisar_validadores(session: Session, mensaje: str) -> None:
    validators = session.exec(select(User).where(User.role == Role.validator, User.is_active == True)).all()  # noqa: E712
    for v in validators:
        session.add(Notification(user_id=v.id, message=mensaje))


@router.post("", response_model=ProfileRead)
def submit(profile: Profile = Depends(current_profile), session: Session = Depends(get_session)):
    """1. El usuario registra su solicitud. 2. Se notifica a los validadores."""
    if profile.status in (ProfileStatus.submitted, ProfileStatus.approved):
        raise HTTPException(status.HTTP_409_CONFLICT, f"El perfil ya está en estado {profile.status.value}")
    ensure_complete(profile)
    profile.status = ProfileStatus.submitted
    profile.updated_at = now()
    avisar_validadores(session, f"Nueva postulación: {profile.first_name} {profile.last_name}")
    audit(session, profile.user_id, "submit", "profile", profile.id)
    session.commit()
    session.refresh(profile)
    return profile


@router.get("", response_model=list[ProfileRead])
def pending(status_: ProfileStatus = ProfileStatus.submitted, _: User = Depends(reviewer),
            session: Session = Depends(get_session)):
    """Bandeja del validador, filtrable por estado (?status_=submitted)."""
    return session.exec(select(Profile).where(Profile.status == status_).order_by(Profile.updated_at)).all()


@router.get("/{profile_id}", response_model=ProfileRead)
def detail(profile_id: int, _: User = Depends(reviewer), session: Session = Depends(get_session)):
    profile = session.get(Profile, profile_id)
    if not profile:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Perfil no encontrado")
    return profile


@router.post("/{profile_id}/review", response_model=ProfileRead)
def review(profile_id: int, data: ReviewIn, user: User = Depends(reviewer),
           session: Session = Depends(get_session)):
    """3-5. El validador aprueba, rechaza o devuelve para ajustes; aprobado = publicado."""
    profile = session.get(Profile, profile_id)
    if not profile:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Perfil no encontrado")
    # Un perfil publicado no se vuelve a aprobar, pero sí se puede retirar pidiendo correcciones o rechazándolo
    retirable = profile.status == ProfileStatus.approved and data.action != ReviewAction.approve
    if profile.status != ProfileStatus.submitted and not retirable:
        raise HTTPException(status.HTTP_409_CONFLICT,
                            "Solo se revisan solicitudes pendientes; a un perfil publicado solo se le puede retirar")
    if profile.user_id == user.id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "No puedes revisar tu propia postulación")
    if data.action != ReviewAction.approve and not (data.comment or "").strip():
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Escribe un comentario para que el usuario sepa qué corregir")
    profile.status, message = RESULT[data.action]
    profile.updated_at = now()
    session.add(Review(profile_id=profile.id, validator_id=user.id, action=data.action, comment=data.comment))
    session.add(Notification(user_id=profile.user_id, message=message + (f": {data.comment}" if data.comment else "")))
    audit(session, user.id, data.action.value, "profile", profile.id, data.comment)
    session.commit()
    session.refresh(profile)
    return profile


class FlowEvent(SQLModel):
    action: str
    comment: str | None
    created_at: datetime


# "publish" solo aparece en perfiles publicados por la versión anterior, que no pasaba por el validador
FLOW_ACTIONS = ("submit", "approve", "reject", "request_changes", "unpublish", "publish")


@router.get("/{profile_id}/history", response_model=list[FlowEvent])
def history(profile_id: int, user: User = Depends(current_user), session: Session = Depends(get_session)):
    """Evolución de la solicitud (envíos, decisiones del validador y retiros), sacada de la auditoría.
    Visible para el dueño del perfil y para validadores/admin."""
    is_owner = user.profile is not None and user.profile.id == profile_id
    if not is_owner and user.role not in (Role.validator, Role.admin):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Permiso insuficiente")
    rows = session.exec(select(AuditLog).where(AuditLog.entity == "profile", AuditLog.entity_id == profile_id,
                                               AuditLog.action.in_(FLOW_ACTIONS))
                        .order_by(AuditLog.created_at, AuditLog.id)).all()
    return [FlowEvent(action=r.action, comment=r.detail, created_at=r.created_at) for r in rows]
