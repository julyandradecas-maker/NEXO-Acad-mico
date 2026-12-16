from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import EmailStr
from sqlmodel import Field, Session, SQLModel, select

from ..auth import create_token, create_user, current_user, verify_password
from ..db import get_session
from ..models import MemberType, Role, User, UserRead

router = APIRouter(prefix="/auth", tags=["auth"])


class RegisterIn(SQLModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=72)
    first_name: str = Field(min_length=1)
    last_name: str = Field(min_length=1)
    member_type: MemberType = MemberType.docente


class Token(SQLModel):
    access_token: str
    token_type: str = "bearer"


@router.post("/register", response_model=Token, status_code=status.HTTP_201_CREATED)
def register(data: RegisterIn, session: Session = Depends(get_session)):
    """Registro de académicos, estudiantes y graduados (rol member, perfil en borrador)."""
    user = create_user(session, email=data.email, password=data.password, role=Role.member, actor_id=None,
                       first_name=data.first_name, last_name=data.last_name, member_type=data.member_type)
    session.commit()
    return Token(access_token=create_token(user))


@router.post("/login", response_model=Token)
def login(form: OAuth2PasswordRequestForm = Depends(), session: Session = Depends(get_session)):
    user = session.exec(select(User).where(User.email == form.username.lower())).first()
    if not user or not verify_password(form.password, user.hashed_password):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Correo o contraseña incorrectos")
    if not user.is_active:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Usuario desactivado")
    return Token(access_token=create_token(user))


@router.get("/me", response_model=UserRead)
def me(user: User = Depends(current_user)):
    return user
