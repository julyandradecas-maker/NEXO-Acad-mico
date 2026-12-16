from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import String, cast, func, or_
from sqlalchemy.orm import selectinload
from sqlmodel import Session, SQLModel, select

from ..db import get_session, sin_tildes
from ..models import (AcademicLevel, Education, Language, Profile, ProfileRead, ProfileStatus,
                      ProfileSubArea, Publication, PublicationKind, User)

router = APIRouter(prefix="/directory", tags=["directorio"])

BUSCABLES = (Profile.first_name, Profile.last_name, Profile.institution, Profile.country, Profile.position,
             cast(Profile.keywords, String), cast(Profile.research_lines, String))
# Lo que el público puede ver: perfiles aprobados de cuentas que el administrador no desactivó.
PUBLICO = (Profile.status == ProfileStatus.approved, Profile.user.has(User.is_active == True))  # noqa: E712


def contiene(columna, texto: str):
    return func.sin_tildes(columna).like(f"%{sin_tildes(texto)}%")


class ProfileCard(SQLModel):
    id: int
    photo_url: str | None
    first_name: str
    last_name: str
    institution: str | None
    position: str | None
    main_area: str | None
    languages: list[str]
    keywords: list[str]
    profile_url: str

    @classmethod
    def from_profile(cls, p: Profile) -> "ProfileCard":
        return cls(id=p.id, photo_url=p.photo_url, first_name=p.first_name, last_name=p.last_name,
                   institution=p.institution, position=p.position,
                   main_area=p.main_area.name if p.main_area else None,
                   languages=[lang.language for lang in p.languages], keywords=p.keywords,
                   profile_url=f"/directory/{p.id}")


class Page(SQLModel):
    total: int
    page: int
    size: int
    items: list[ProfileCard]


@router.get("", response_model=Page)
def search(
    q: str | None = Query(None, description="Búsqueda simple: nombre, apellido, institución, país, cargo, "
                                            "palabra clave o línea de investigación"),
    country: str | None = None,
    institution: str | None = None,
    area_id: int | None = Query(None, description="Área de conocimiento principal"),
    subarea_id: int | None = None,
    level: AcademicLevel | None = Query(None, description="Nivel académico"),
    degree: str | None = Query(None, description="Título obtenido (formación académica)"),
    language: str | None = None,
    keyword: str | None = Query(None, description="Palabra clave o línea de investigación"),
    publication_kind: PublicationKind | None = Query(None, description="Tipo de producción científica"),
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    session: Session = Depends(get_session),
):
    stmt = select(Profile).where(*PUBLICO)
    for palabra in (q or "").split():  # cada palabra en algún campo: «Ana Pérez» encuentra nombre + apellido
        stmt = stmt.where(or_(*(contiene(campo, palabra) for campo in BUSCABLES)))
    if country:
        stmt = stmt.where(func.sin_tildes(Profile.country) == sin_tildes(country))
    if institution:
        stmt = stmt.where(contiene(Profile.institution, institution))
    if area_id:
        stmt = stmt.where(Profile.main_area_id == area_id)
    if subarea_id:
        stmt = stmt.where(Profile.id.in_(
            select(ProfileSubArea.profile_id).where(ProfileSubArea.area_id == subarea_id)))
    if level:
        stmt = stmt.where(Profile.id.in_(select(Education.profile_id).where(Education.level == level)))
    if degree:
        stmt = stmt.where(Profile.id.in_(
            select(Education.profile_id).where(contiene(Education.degree_title, degree))))
    if language:
        stmt = stmt.where(Profile.id.in_(select(Language.profile_id).where(contiene(Language.language, language))))
    if publication_kind:
        stmt = stmt.where(Profile.id.in_(
            select(Publication.profile_id).where(Publication.kind == publication_kind)))
    if keyword:
        # shortcut: LIKE sobre el JSON serializado; pasar a tabla propia si hacen falta facetas exactas
        stmt = stmt.where(or_(contiene(cast(Profile.keywords, String), keyword),
                              contiene(cast(Profile.research_lines, String), keyword)))

    total = session.exec(select(func.count()).select_from(stmt.subquery())).one()
    profiles = session.exec(
        stmt.options(selectinload(Profile.main_area), selectinload(Profile.languages))
        .order_by(Profile.last_name, Profile.first_name)
        .offset((page - 1) * size).limit(size)
    ).all()
    return Page(total=total, page=page, size=size, items=[ProfileCard.from_profile(p) for p in profiles])


@router.get("/stats")
def stats(session: Session = Depends(get_session)):
    """Cifras de la portada, contadas sobre lo mismo que el directorio muestra."""
    def distintos(columna):
        return func.count(func.distinct(func.sin_tildes(columna)))  # «Perú» y «peru» cuentan una vez
    perfiles, instituciones, paises = session.exec(
        select(func.count(), distintos(Profile.institution), distintos(Profile.country)).where(*PUBLICO)).one()
    return {"profiles": perfiles, "institutions": instituciones, "countries": paises}


@router.get("/{profile_id}", response_model=ProfileRead)
def public_profile(profile_id: int, session: Session = Depends(get_session)):
    profile = session.get(Profile, profile_id)
    if not profile or profile.status != ProfileStatus.approved or not profile.user.is_active:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Perfil no encontrado")
    return profile
