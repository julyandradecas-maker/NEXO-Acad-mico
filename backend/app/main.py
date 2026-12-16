import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlmodel import Session, select

from .auth import hash_password
from .config import DEFAULT_SECRET, settings
from .db import engine, init_db
from .models import KnowledgeArea, Role, User
from .routers import admin, applications, auth, catalogs, directory, notifications, profiles

log = logging.getLogger("uvicorn.error")

SEED_AREAS = {
    "Tecnología e Ingeniería": ["Inteligencia Artificial", "Ciencia de Datos", "Machine Learning",
                                "Ciberseguridad", "Computación en la Nube", "Ingeniería de Software"],
    "Ciencias de la Salud": ["Medicina", "Enfermería", "Salud Pública", "Odontología", "Nutrición y Dietética",
                             "Psicología Clínica", "Farmacia", "Biotecnología Médica"],
    "Ciencias Sociales y Humanidades": ["Sociología", "Psicología", "Educación", "Derecho", "Comunicación",
                                        "Historia", "Filosofía", "Relaciones Internacionales"],
    "Negocios, Administración y Economía": ["Administración de Empresas", "Economía", "Finanzas", "Marketing",
                                            "Contabilidad y Auditoría", "Emprendimiento e Innovación",
                                            "Gestión del Talento Humano", "Comercio Internacional"],
    "Arte y Diseño": ["Diseño Gráfico", "Arquitectura", "Diseño de Interiores", "Artes Visuales", "Música",
                      "Cine y Producción Audiovisual", "Diseño de Modas", "Diseño UX/UI"],
    "Ciencias Básicas y Exactas": ["Matemáticas", "Física", "Química", "Biología", "Estadística",
                                   "Ciencias de la Tierra", "Ciencias Ambientales", "Astronomía"],
}


def seed(session: Session) -> None:
    if not session.exec(select(User).where(User.role == Role.admin)).first():
        session.add(User(email=settings.admin_email, hashed_password=hash_password(settings.admin_password),
                         role=Role.admin, is_institutional=True))
    # Solo con el catálogo vacío: después lo administra el admin y lo que renombre o borre no debe volver al reiniciar
    if not session.exec(select(KnowledgeArea)).first():
        for name, subareas in SEED_AREAS.items():
            area = KnowledgeArea(name=name)
            session.add(area)
            session.flush()
            session.add_all(KnowledgeArea(name=sub, parent_id=area.id) for sub in subareas)
    session.commit()


@asynccontextmanager
async def lifespan(app: FastAPI):
    if settings.secret_key == DEFAULT_SECRET:
        log.warning("SECRET_KEY por defecto: define una en backend/.env antes de desplegar")
    init_db()
    with Session(engine) as session:
        seed(session)
    yield


app = FastAPI(title="NEXO Académico API", version="0.1.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins, allow_methods=["*"], allow_headers=["*"])

settings.upload_dir.mkdir(parents=True, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=settings.upload_dir), name="uploads")

for r in (auth, profiles, directory, applications, catalogs, admin, notifications):
    app.include_router(r.router)


@app.get("/health", tags=["salud"])
def health():
    return {"status": "ok"}
