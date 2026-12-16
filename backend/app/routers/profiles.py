from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, UploadFile, status
from sqlmodel import Session

from ..auth import current_profile
from ..config import settings
from ..db import audit, get_session
from ..models import (Education, EducationBase, KnowledgeArea, Language, LanguageBase, Profile,
                      ProfileRead, ProfileStatus, ProfileUpdate, Publication, PublicationBase, now)
from .applications import avisar_validadores

router = APIRouter(prefix="/profiles", tags=["perfiles"])

MAX_PHOTO_BYTES = 2_000_000


def volver_a_revision(session: Session, profile: Profile) -> None:
    """Un perfil publicado que cambia sale del directorio hasta que un validador revise lo nuevo."""
    if profile.status == ProfileStatus.approved:
        profile.status = ProfileStatus.submitted
        profile.updated_at = now()
        avisar_validadores(session, f"Cambios en un perfil publicado: {profile.first_name} {profile.last_name}")
        audit(session, profile.user_id, "submit", "profile", profile.id, "Cambios en un perfil publicado")


@router.get("/me", response_model=ProfileRead)
def read_my_profile(profile: Profile = Depends(current_profile)):
    return profile


@router.put("/me", response_model=ProfileRead)
def update_my_profile(data: ProfileUpdate, profile: Profile = Depends(current_profile),
                      session: Session = Depends(get_session)):
    """Información personal, redes académicas y áreas de conocimiento (reemplazo completo)."""
    if data.main_area_id and not session.get(KnowledgeArea, data.main_area_id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Área principal no existe")
    subareas = [session.get(KnowledgeArea, area_id) for area_id in data.subarea_ids]
    if None in subareas:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Alguna subárea no existe")
    profile.sqlmodel_update(data.model_dump(exclude={"subarea_ids"}))
    profile.subareas = subareas
    profile.updated_at = now()
    audit(session, profile.user_id, "update", "profile", profile.id)
    volver_a_revision(session, profile)
    session.commit()
    session.refresh(profile)
    return profile


def image_extension(data: bytes) -> str | None:
    if data[:3] == b"\xff\xd8\xff":
        return "jpg"
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return "png"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "webp"
    return None


@router.post("/me/photo", response_model=ProfileRead)
async def upload_photo(file: UploadFile, profile: Profile = Depends(current_profile),
                       session: Session = Depends(get_session)):
    data = await file.read(MAX_PHOTO_BYTES + 1)  # no carga en memoria más de lo permitido
    if len(data) > MAX_PHOTO_BYTES:
        raise HTTPException(status.HTTP_413_CONTENT_TOO_LARGE, "La fotografía supera 2 MB")
    ext = image_extension(data)  # se valida el contenido, no el content-type declarado
    if not ext:
        raise HTTPException(status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, "Solo se admite JPG, PNG o WebP")
    # Nombre nuevo en cada cambio: con el mismo nombre el navegador seguiría mostrando la foto vieja de su caché
    name = f"profile_{profile.id}_{uuid4().hex[:8]}.{ext}"
    (settings.upload_dir / name).write_bytes(data)
    anterior = profile.photo_url
    profile.photo_url = f"/uploads/{name}"
    profile.updated_at = now()
    audit(session, profile.user_id, "update", "profile", profile.id, "photo")
    volver_a_revision(session, profile)
    session.commit()
    if anterior:  # se borra solo cuando la nueva ya quedó guardada
        (settings.upload_dir / Path(anterior).name).unlink(missing_ok=True)
    session.refresh(profile)
    return profile


@router.post("/me/unpublish", response_model=ProfileRead)
def unpublish(profile: Profile = Depends(current_profile), session: Session = Depends(get_session)):
    """El usuario retira su perfil del directorio. Vuelve a borrador; para volver debe postular otra vez."""
    profile.status = ProfileStatus.draft
    profile.updated_at = now()
    audit(session, profile.user_id, "unpublish", "profile", profile.id)
    session.commit()
    session.refresh(profile)
    return profile


def nested_crud(path: str, Table, Base):
    """Alta/edición/baja de ítems que cuelgan del perfil (formación, idiomas, producción)."""

    @router.post(f"/me/{path}", response_model=Table, status_code=status.HTTP_201_CREATED, name=f"create_{path}")
    def create(data: Base, profile: Profile = Depends(current_profile), session: Session = Depends(get_session)): # pyright: ignore[reportInvalidTypeForm]
        item = Table.model_validate(data, update={"profile_id": profile.id})
        session.add(item)
        session.flush()
        audit(session, profile.user_id, "create", path, item.id)
        volver_a_revision(session, profile)
        session.commit()
        session.refresh(item)
        return item

    def get_item(item_id: int, profile: Profile = Depends(current_profile),
                 session: Session = Depends(get_session)):
        item = session.get(Table, item_id)
        if not item or item.profile_id != profile.id:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "No encontrado")
        return item

    @router.put(f"/me/{path}/{{item_id}}", response_model=Table, name=f"update_{path}")
    def update(data: Base, item=Depends(get_item), session: Session = Depends(get_session)): # pyright: ignore[reportInvalidTypeForm]
        item.sqlmodel_update(data.model_dump())
        audit(session, item.profile.user_id, "update", path, item.id)
        volver_a_revision(session, item.profile)
        session.commit()
        session.refresh(item)
        return item

    @router.delete(f"/me/{path}/{{item_id}}", status_code=status.HTTP_204_NO_CONTENT, name=f"delete_{path}")
    def delete(item=Depends(get_item), session: Session = Depends(get_session)):
        audit(session, item.profile.user_id, "delete", path, item.id)
        volver_a_revision(session, item.profile)
        session.delete(item)
        session.commit()


nested_crud("education", Education, EducationBase)
nested_crud("languages", Language, LanguageBase)
nested_crud("publications", Publication, PublicationBase)
