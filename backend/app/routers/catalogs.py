from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session, select

from ..auth import require
from ..db import audit, get_session
from ..models import (AcademicLevel, KnowledgeArea, KnowledgeAreaBase, LangLevel, MemberType, Profile,
                      ProfileStatus, ProfileSubArea, PublicationKind, Role, User)

router = APIRouter(prefix="/catalogs", tags=["catálogos"])

admin = require(Role.admin)


@router.get("/enums")
def enums():
    """Valores fijos para los selectores del frontend."""
    return {
        "member_types": [e.value for e in MemberType],
        "academic_levels": [e.value for e in AcademicLevel],
        "language_levels": [e.value for e in LangLevel],
        "publication_kinds": [e.value for e in PublicationKind],
        "profile_statuses": [e.value for e in ProfileStatus],
        "suggested_languages": ["Español", "Inglés", "Francés"],
    }


@router.get("/knowledge-areas", response_model=list[KnowledgeArea])
def list_areas(parent_id: int | None = None, only_main: bool = False, session: Session = Depends(get_session)):
    stmt = select(KnowledgeArea).order_by(KnowledgeArea.name)
    if only_main:
        stmt = stmt.where(KnowledgeArea.parent_id == None)  # noqa: E711
    elif parent_id:
        stmt = stmt.where(KnowledgeArea.parent_id == parent_id)
    return session.exec(stmt).all()


def check_parent(session: Session, parent_id: int | None, self_id: int | None = None) -> None:
    if parent_id is None:
        return
    if parent_id == self_id or not session.get(KnowledgeArea, parent_id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Área padre no válida")


@router.post("/knowledge-areas", response_model=KnowledgeArea, status_code=status.HTTP_201_CREATED)
def create_area(data: KnowledgeAreaBase, user: User = Depends(admin), session: Session = Depends(get_session)):
    check_parent(session, data.parent_id)
    area = KnowledgeArea.model_validate(data)
    session.add(area)
    session.flush()
    audit(session, user.id, "create", "knowledge_area", area.id, area.name)
    session.commit()
    session.refresh(area)
    return area


@router.put("/knowledge-areas/{area_id}", response_model=KnowledgeArea)
def update_area(area_id: int, data: KnowledgeAreaBase, user: User = Depends(admin),
                session: Session = Depends(get_session)):
    area = session.get(KnowledgeArea, area_id)
    if not area:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Área no encontrada")
    check_parent(session, data.parent_id, area_id)
    area.sqlmodel_update(data.model_dump())
    audit(session, user.id, "update", "knowledge_area", area.id, area.name)
    session.commit()
    session.refresh(area)
    return area


@router.delete("/knowledge-areas/{area_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_area(area_id: int, user: User = Depends(admin), session: Session = Depends(get_session)):
    area = session.get(KnowledgeArea, area_id)
    if not area:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Área no encontrada")
    in_use = (
        session.exec(select(Profile.id).where(Profile.main_area_id == area_id)).first()
        or session.exec(select(ProfileSubArea.profile_id).where(ProfileSubArea.area_id == area_id)).first()
        or session.exec(select(KnowledgeArea.id).where(KnowledgeArea.parent_id == area_id)).first()
    )
    if in_use:
        raise HTTPException(status.HTTP_409_CONFLICT, "El área está en uso por perfiles o subáreas")
    audit(session, user.id, "delete", "knowledge_area", area.id, area.name)
    session.delete(area)
    session.commit()
