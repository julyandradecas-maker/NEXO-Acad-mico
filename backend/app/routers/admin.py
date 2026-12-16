from enum import Enum

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func
from sqlmodel import Field, Session, SQLModel, select

from ..auth import create_user, hash_password, require
from ..db import audit, get_session
from ..models import (AuditLog, Education, KnowledgeArea, Profile, ProfileStatus, Publication, Role,
                      User, UserCreate, UserRead)

router = APIRouter(prefix="/admin", tags=["admin"])

admin = require(Role.admin)


class UserPatch(SQLModel):
    role: Role | None = None
    is_active: bool | None = None


@router.get("/users", response_model=list[UserRead])
def list_users(role: Role | None = None, _: User = Depends(admin), session: Session = Depends(get_session)):
    stmt = select(User).order_by(User.created_at.desc())
    if role:
        stmt = stmt.where(User.role == role)
    return session.exec(stmt).all()


@router.post("/users", response_model=UserRead, status_code=status.HTTP_201_CREATED)
def create_user_admin(data: UserCreate, user: User = Depends(admin), session: Session = Depends(get_session)):
    """Crea usuarios de cualquier rol (admin, validator, member)."""
    created = create_user(session, email=data.email, password=data.password, role=data.role, actor_id=user.id,
                          first_name=data.first_name, last_name=data.last_name, member_type=data.member_type)
    session.commit()
    session.refresh(created)
    return created


@router.patch("/users/{user_id}", response_model=UserRead)
def patch_user(user_id: int, data: UserPatch, user: User = Depends(admin), session: Session = Depends(get_session)):
    """Gestión de permisos: cambiar rol o activar/desactivar."""
    target = session.get(User, user_id)
    if not target:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Usuario no encontrado")
    changes = data.model_dump(exclude_none=True)
    if target.id == user.id and (changes.get("role", Role.admin) != Role.admin or changes.get("is_active") is False):
        raise HTTPException(status.HTTP_409_CONFLICT, "No puedes quitarte tus propios permisos de administrador")
    if changes.get("role") == Role.member and target.profile is None:
        raise HTTPException(status.HTTP_409_CONFLICT, "Este usuario no tiene perfil académico; crea una cuenta de miembro")
    target.sqlmodel_update(changes)
    audit(session, user.id, "update", "user", target.id, data.model_dump_json(exclude_none=True))
    session.commit()
    session.refresh(target)
    return target


class PasswordReset(SQLModel):
    password: str = Field(min_length=8, max_length=72)


@router.post("/users/{user_id}/password", status_code=status.HTTP_204_NO_CONTENT)
def reset_password(user_id: int, data: PasswordReset, user: User = Depends(admin), session: Session = Depends(get_session)):
    """Recuperación de acceso: el admin asigna una contraseña nueva a quien la olvidó.
    Va aparte de PATCH para que la contraseña nunca llegue al detalle de la auditoría."""
    target = session.get(User, user_id)
    if not target:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Usuario no encontrado")
    target.hashed_password = hash_password(data.password)
    audit(session, user.id, "reset_password", "user", target.id)
    session.commit()


@router.get("/reports")
def reports(_: User = Depends(admin), session: Session = Depends(get_session)):
    def count_by(column, *where):
        rows = session.exec(select(column, func.count()).where(*where).group_by(column)).all()
        return {(k.value if isinstance(k, Enum) else k) or "sin dato": n for k, n in rows}

    approved = Profile.status == ProfileStatus.approved
    by_area = session.exec(
        select(KnowledgeArea.name, func.count()).join(Profile, Profile.main_area_id == KnowledgeArea.id)
        .where(approved).group_by(KnowledgeArea.name)
    ).all()
    return {
        "users_by_role": count_by(User.role),
        "profiles_by_status": count_by(Profile.status),
        "approved_by_country": count_by(Profile.country, approved),
        "approved_by_institution": count_by(Profile.institution, approved),
        "approved_by_member_type": count_by(Profile.member_type, approved),
        "approved_by_main_area": dict(by_area),
        "education_by_level": count_by(Education.level),
        "publications_by_kind": count_by(Publication.kind),
    }


@router.get("/audit", response_model=list[AuditLog])
def audit_log(entity: str | None = None, user_id: int | None = None, limit: int = Query(100, ge=1, le=1000),
              _: User = Depends(admin), session: Session = Depends(get_session)):
    stmt = select(AuditLog).order_by(AuditLog.created_at.desc()).limit(limit)
    if entity:
        stmt = stmt.where(AuditLog.entity == entity)
    if user_id:
        stmt = stmt.where(AuditLog.user_id == user_id)
    return session.exec(stmt).all()
