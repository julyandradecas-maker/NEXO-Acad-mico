import hashlib
from datetime import timedelta

import bcrypt
import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlmodel import Session, select

from .config import settings
from .db import audit, get_session
from .models import MemberType, Profile, Role, User, now

oauth2 = OAuth2PasswordBearer(tokenUrl="/auth/login", auto_error=False)


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(password: str, hashed: str) -> bool:
    return bcrypt.checkpw(password.encode(), hashed.encode())


def password_stamp(user: User) -> str:
    """Huella de la contraseña actual (no revela el hash). Al cambiar la contraseña cambia la huella
    y todas las sesiones abiertas con la anterior dejan de valer."""
    return hashlib.sha256(user.hashed_password.encode()).hexdigest()[:16]


def create_token(user: User) -> str:
    payload = {"sub": str(user.id), "pwd": password_stamp(user),
               "exp": now() + timedelta(minutes=settings.token_expire_minutes)}
    return jwt.encode(payload, settings.secret_key, algorithm="HS256")


def create_user(session: Session, *, email: str, password: str, role: Role, actor_id: int | None,
                first_name: str | None = None, last_name: str | None = None,
                member_type: MemberType = MemberType.docente) -> User:
    email = email.lower()
    if session.exec(select(User).where(User.email == email)).first():
        raise HTTPException(status.HTTP_409_CONFLICT, "El correo ya está registrado")
    if role == Role.member and not (first_name and last_name):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Nombres y apellidos son obligatorios")
    user = User(
        email=email,
        hashed_password=hash_password(password),
        role=role,
        is_institutional=email.split("@")[1] in settings.institutional_domains,
    )
    if role == Role.member:
        user.profile = Profile(first_name=first_name, last_name=last_name, member_type=member_type)
    session.add(user)
    session.flush()
    audit(session, actor_id or user.id, "create", "user", user.id, f"role={role.value}")
    return user


def current_user(token: str | None = Depends(oauth2), session: Session = Depends(get_session)) -> User:
    unauthorized = HTTPException(status.HTTP_401_UNAUTHORIZED, "Credenciales inválidas",
                                 headers={"WWW-Authenticate": "Bearer"})
    if not token:
        raise unauthorized
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=["HS256"])
    except jwt.PyJWTError:
        raise unauthorized
    user = session.get(User, int(payload["sub"]))
    if not user or not user.is_active or payload.get("pwd") != password_stamp(user):
        raise unauthorized
    return user


def current_profile(user: User = Depends(current_user)) -> Profile:
    if user.profile is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Este usuario no tiene perfil académico")
    return user.profile


def require(*roles: Role):
    def dependency(user: User = Depends(current_user)) -> User:
        if user.role not in roles:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Permiso insuficiente")
        return user
    return dependency
