from datetime import datetime, timezone
from enum import Enum
from typing import Optional

from pydantic import EmailStr
from sqlalchemy import JSON, Column
from sqlmodel import Field, Relationship, SQLModel


def now() -> datetime:
    return datetime.now(timezone.utc)


class Role(str, Enum):
    admin = "admin"
    validator = "validator"
    member = "member"


class MemberType(str, Enum):
    docente = "docente"
    investigador = "investigador"
    estudiante = "estudiante"
    graduado = "graduado"


class AcademicLevel(str, Enum):
    licenciatura = "licenciatura"
    especializacion = "especializacion"
    maestria = "maestria"
    doctorado = "doctorado"
    posdoctorado = "posdoctorado"


class LangLevel(str, Enum):
    basico = "basico"
    intermedio = "intermedio"
    avanzado = "avanzado"
    nativo = "nativo"


class PublicationKind(str, Enum):
    articulo = "articulo"
    libro = "libro"
    capitulo_libro = "capitulo_libro"
    patente = "patente"
    proyecto = "proyecto"
    direccion_tesis = "direccion_tesis"


class ProfileStatus(str, Enum):
    draft = "draft"
    submitted = "submitted"
    changes_requested = "changes_requested"
    approved = "approved"
    rejected = "rejected"


class ReviewAction(str, Enum):
    approve = "approve"
    reject = "reject"
    request_changes = "request_changes"


class User(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    email: str = Field(unique=True, index=True)
    hashed_password: str
    role: Role = Field(default=Role.member, index=True)
    is_active: bool = True
    is_institutional: bool = False
    created_at: datetime = Field(default_factory=now)

    profile: Optional["Profile"] = Relationship(
        back_populates="user", sa_relationship_kwargs={"uselist": False}
    )


class KnowledgeAreaBase(SQLModel):
    name: str = Field(min_length=1, index=True)
    parent_id: int | None = Field(default=None, foreign_key="knowledgearea.id")


class KnowledgeArea(KnowledgeAreaBase, table=True):
    id: int | None = Field(default=None, primary_key=True)


class ProfileSubArea(SQLModel, table=True):
    profile_id: int = Field(foreign_key="profile.id", primary_key=True)
    area_id: int = Field(foreign_key="knowledgearea.id", primary_key=True)


class ProfileBase(SQLModel):
    first_name: str = Field(min_length=1, index=True)
    last_name: str = Field(min_length=1, index=True)
    member_type: MemberType = MemberType.docente
    country: str | None = Field(default=None, index=True)
    city: str | None = None
    institution: str | None = Field(default=None, index=True)
    position: str | None = None  # cargo académico
    bio: str | None = Field(default=None, max_length=1000)  # descripción visible en el perfil público
    main_area_id: int | None = Field(default=None, foreign_key="knowledgearea.id")
    keywords: list[str] = Field(default_factory=list, sa_column=Column(JSON))
    research_lines: list[str] = Field(default_factory=list, sa_column=Column(JSON))
    competencies: list[str] = Field(default_factory=list, sa_column=Column(JSON))
    # Redes académicas
    orcid: str | None = None
    google_scholar: str | None = None
    scopus_id: str | None = None
    researchgate: str | None = None
    linkedin: str | None = None


class Profile(ProfileBase, table=True):
    id: int | None = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id", unique=True)
    photo_url: str | None = None
    status: ProfileStatus = Field(default=ProfileStatus.draft, index=True)
    updated_at: datetime = Field(default_factory=now)

    user: User = Relationship(back_populates="profile")
    main_area: KnowledgeArea | None = Relationship()
    subareas: list[KnowledgeArea] = Relationship(link_model=ProfileSubArea)
    education: list["Education"] = Relationship(back_populates="profile", cascade_delete=True)
    languages: list["Language"] = Relationship(back_populates="profile", cascade_delete=True)
    publications: list["Publication"] = Relationship(back_populates="profile", cascade_delete=True)

    @property
    def email(self) -> str:
        return self.user.email


class EducationBase(SQLModel):
    degree_title: str = Field(min_length=1)
    level: AcademicLevel
    university: str = Field(min_length=1)
    country: str | None = None
    graduation_year: int | None = Field(default=None, ge=1900, le=2100)
    knowledge_area: str | None = None


class Education(EducationBase, table=True):
    id: int | None = Field(default=None, primary_key=True)
    profile_id: int = Field(foreign_key="profile.id", index=True)
    profile: Profile = Relationship(back_populates="education")


class LanguageBase(SQLModel):
    language: str = Field(min_length=1, max_length=40)
    reading: LangLevel
    writing: LangLevel
    speaking: LangLevel


class Language(LanguageBase, table=True):
    id: int | None = Field(default=None, primary_key=True)
    profile_id: int = Field(foreign_key="profile.id", index=True)
    profile: Profile = Relationship(back_populates="languages")


class PublicationBase(SQLModel):
    kind: PublicationKind
    title: str = Field(min_length=1)
    year: int | None = Field(default=None, ge=1900, le=2100)
    venue: str | None = None 
    url: str | None = None
    description: str | None = None


class Publication(PublicationBase, table=True):
    id: int | None = Field(default=None, primary_key=True)
    profile_id: int = Field(foreign_key="profile.id", index=True)
    profile: Profile = Relationship(back_populates="publications")


class Review(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    profile_id: int = Field(foreign_key="profile.id", index=True)
    validator_id: int = Field(foreign_key="user.id")
    action: ReviewAction
    comment: str | None = None
    created_at: datetime = Field(default_factory=now)


class Notification(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id", index=True)
    message: str
    read: bool = False
    created_at: datetime = Field(default_factory=now)


class AuditLog(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    user_id: int | None = Field(default=None, foreign_key="user.id", index=True)
    action: str
    entity: str = Field(index=True)
    entity_id: int | None = None
    detail: str | None = None
    created_at: datetime = Field(default_factory=now)


class UserRead(SQLModel):
    id: int
    email: str
    role: Role
    is_active: bool
    is_institutional: bool
    created_at: datetime


class UserCreate(SQLModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=72)
    role: Role = Role.member
    first_name: str | None = None
    last_name: str | None = None
    member_type: MemberType = MemberType.docente


class ProfileUpdate(ProfileBase):
    subarea_ids: list[int] = []


class ProfileRead(ProfileBase):
    id: int
    user_id: int
    email: str
    photo_url: str | None
    status: ProfileStatus
    updated_at: datetime
    main_area: KnowledgeArea | None
    subareas: list[KnowledgeArea]
    education: list[Education]
    languages: list[Language]
    publications: list[Publication]
