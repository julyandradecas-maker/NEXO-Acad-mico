import secrets

from sqlmodel import Session, select

from app.auth import hash_password
from app.db import audit, engine, init_db, sin_tildes
from app.main import seed
from app.models import (AcademicLevel, Education, KnowledgeArea, Language, LangLevel, MemberType, Profile,
                        ProfileStatus, Publication, PublicationKind, Role, User)
from app.routers.applications import avisar_validadores

DOMINIO = "@demo.uide.edu.ec"
TEC, SALUD, SOCIALES = "Tecnología e Ingeniería", "Ciencias de la Salud", "Ciencias Sociales y Humanidades"
NEGOCIOS, ARTE, BASICAS = "Negocios, Administración y Economía", "Arte y Diseño", "Ciencias Básicas y Exactas"
PERSONAS = [
    dict(first_name="Ana Lucía", last_name="Torres Vega", member_type="docente", country="Ecuador", city="Quito",
         institution="UIDE", position="Docente titular de Ingeniería de Software", area=TEC,
         subareas=["Ingeniería de Software", "Inteligencia Artificial"],
         keywords=["inteligencia artificial", "ingeniería de software"],
         research_lines=["Calidad del software con aprendizaje automático"],
         competencies=["Scrum Master certificada"],
         bio="Enseña ingeniería de software e investiga cómo detectar errores antes de que lleguen a producción.",
         orcid="0000-0002-1825-0097", scopus_id="0000000000",
         education=[("Ingeniería en Sistemas", "licenciatura", "Universidad Central del Ecuador", "Ecuador", 2008),
                    ("Maestría en Ingeniería de Software", "maestria", "Universidad Politécnica de Madrid", "España", 2012),
                    ("Doctorado en Informática", "doctorado", "Universidad de Alicante", "España", 2018)],
         languages=[("Español", "nativo"), ("Inglés", "avanzado")],
         publications=[("articulo", "Detección temprana de defectos con modelos de lenguaje", 2023, "Revista de Ingeniería de Software"),
                       ("direccion_tesis", "Pruebas automáticas en aplicaciones móviles", 2024, "UIDE")]),
    dict(first_name="Carlos Andrés", last_name="Mejía Ruiz", member_type="investigador", country="Colombia", city="Bogotá",
         institution="Universidad de los Andes", position="Investigador asociado", area=SALUD,
         subareas=["Salud Pública", "Nutrición y Dietética"], keywords=["salud pública", "epidemiología"],
         research_lines=["Obesidad infantil en zonas urbanas"],
         education=[("Medicina", "licenciatura", "Universidad Nacional de Colombia", "Colombia", 2010),
                    ("Maestría en Salud Pública", "maestria", "Universidad de los Andes", "Colombia", 2014),
                    ("Doctorado en Epidemiología", "doctorado", "Universidad de São Paulo", "Brasil", 2019)],
         languages=[("Español", "nativo"), ("Inglés", "avanzado"), ("Portugués", "intermedio")],
         publications=[("articulo", "Hábitos alimentarios de escolares en tres ciudades andinas", 2022, "Revista de Salud Pública"),
                       ("proyecto", "Comedores escolares saludables", 2024, None)]),
    dict(first_name="María José", last_name="Paredes Salazar", member_type="estudiante", country="Ecuador", city="Guayaquil",
         institution="UIDE", position="Estudiante de octavo semestre", area=TEC,
         subareas=["Ciencia de Datos", "Machine Learning"], keywords=["ciencia de datos", "visualización"],
         research_lines=["Predicción de la deserción estudiantil"],
         education=[("Ingeniería en Ciencia de Datos (en curso)", "licenciatura", "UIDE", "Ecuador", 2027)],
         languages=[("Español", "nativo"), ("Inglés", "intermedio")],
         publications=[("proyecto", "Tablero de seguimiento académico", 2025, "Semillero de investigación UIDE")]),
    dict(first_name="Javier Ernesto", last_name="Cevallos Andrade", member_type="graduado", country="Ecuador", city="Cuenca",
         institution="UIDE", position="Analista de datos financieros", area=NEGOCIOS,
         subareas=["Finanzas", "Economía"], keywords=["finanzas", "ciencia de datos"],
         research_lines=["Riesgo de crédito en cooperativas de ahorro"],
         education=[("Ingeniería Comercial", "licenciatura", "UIDE", "Ecuador", 2021),
                    ("Maestría en Finanzas", "maestria", "Escuela Superior Politécnica del Litoral", "Ecuador", 2024)],
         languages=[("Español", "nativo"), ("Inglés", "avanzado")],
         publications=[("articulo", "Señales tempranas de impago en microcréditos", 2024, "Revista de Economía y Finanzas")]),
    dict(first_name="Gabriela Fernanda", last_name="Ortiz Molina", member_type="docente", country="México",
         city="Ciudad de México", institution="Universidad Nacional Autónoma de México", position="Profesora de Diseño",
         area=ARTE, subareas=["Diseño UX/UI", "Diseño Gráfico"], keywords=["diseño de experiencia", "accesibilidad"],
         research_lines=["Accesibilidad en servicios digitales públicos"],
         education=[("Licenciatura en Diseño Gráfico", "licenciatura", "Universidad Nacional Autónoma de México", "México", 2009),
                    ("Maestría en Diseño de Interacción", "maestria", "Universitat Pompeu Fabra", "España", 2013)],
         languages=[("Español", "nativo"), ("Inglés", "avanzado"), ("Francés", "basico")],
         publications=[("libro", "Diseñar para todas las personas", 2021, "Editorial universitaria"),
                       ("capitulo_libro", "Formularios que cualquiera puede llenar", 2023, "Diseño y ciudadanía digital")]),
    dict(first_name="Diego Alejandro", last_name="Ramírez Castro", member_type="investigador", country="Chile",
         city="Santiago", institution="Universidad de Chile", position="Investigador posdoctoral", area=BASICAS,
         subareas=["Ciencias Ambientales", "Química"], keywords=["cambio climático", "calidad del agua"],
         research_lines=["Metales pesados en ríos andinos"],
         education=[("Licenciatura en Química", "licenciatura", "Universidad de Concepción", "Chile", 2011),
                    ("Doctorado en Ciencias Ambientales", "doctorado", "Universidad de Chile", "Chile", 2019),
                    ("Estancia posdoctoral en hidroquímica", "posdoctorado", "Universidad de Barcelona", "España", 2022)],
         languages=[("Español", "nativo"), ("Inglés", "avanzado"), ("Alemán", "intermedio")],
         publications=[("articulo", "Arsénico en cuencas del norte de Chile", 2021, "Revista de Química Ambiental"),
                       ("patente", "Filtro de bajo costo para retirar arsénico del agua", 2024, None)]),
    dict(first_name="Valeria Sofía", last_name="Benítez Ruiz", member_type="estudiante", country="Perú", city="Lima",
         institution="Pontificia Universidad Católica del Perú", position="Estudiante de Psicología", area=SOCIALES,
         subareas=["Psicología", "Educación"], keywords=["psicología educativa", "bienestar estudiantil"],
         research_lines=["Ansiedad ante los exámenes en universitarios"],
         education=[("Licenciatura en Psicología (en curso)", "licenciatura", "Pontificia Universidad Católica del Perú", "Perú", 2026)],
         languages=[("Español", "nativo"), ("Inglés", "intermedio"), ("Quechua", "basico")], publications=[]),
    dict(first_name="Luis Fernando", last_name="Guamán Quishpe", member_type="docente", country="Ecuador", city="Otavalo",
         institution="UIDE", position="Docente de Educación Intercultural", area=SOCIALES,
         subareas=["Educación", "Comunicación"], keywords=["educación intercultural", "lenguas originarias"],
         research_lines=["Enseñanza del kichwa en la universidad"],
         education=[("Licenciatura en Ciencias de la Educación", "licenciatura", "Universidad Politécnica Salesiana", "Ecuador", 2006),
                    ("Maestría en Educación Intercultural", "maestria", "FLACSO Ecuador", "Ecuador", 2011)],
         languages=[("Kichwa", "nativo"), ("Español", "nativo"), ("Inglés", "intermedio")],
         publications=[("libro", "Aprender kichwa en el aula universitaria", 2019, "Editorial universitaria"),
                       ("direccion_tesis", "Materiales bilingües para escuelas rurales", 2023, "UIDE")]),
    dict(first_name="Camila Andrea", last_name="Rojas Herrera", member_type="graduado", country="Argentina",
         city="Buenos Aires", institution="Universidad de Buenos Aires", position="Arquitecta independiente", area=ARTE,
         subareas=["Arquitectura"], keywords=["arquitectura sostenible", "vivienda social"],
         research_lines=["Vivienda social con materiales locales"],
         education=[("Arquitectura", "licenciatura", "Universidad de Buenos Aires", "Argentina", 2017),
                    ("Especialización en Construcción Sostenible", "especializacion", "Universidad de Buenos Aires", "Argentina", 2020)],
         languages=[("Español", "nativo"), ("Inglés", "avanzado"), ("Italiano", "intermedio")],
         publications=[("proyecto", "Prototipo de vivienda con tierra y bambú", 2022, None)]),
    dict(first_name="Andrés Felipe", last_name="Morales Vega", member_type="docente", country="Ecuador", city="Quito",
         institution="UIDE", position="Docente de Ciberseguridad", area=TEC,
         subareas=["Ciberseguridad", "Computación en la Nube"], keywords=["ciberseguridad", "inteligencia artificial"],
         research_lines=["Detección de intrusiones con aprendizaje automático"],
         education=[("Ingeniería en Electrónica y Redes", "licenciatura", "Escuela Politécnica Nacional", "Ecuador", 2009),
                    ("Maestría en Seguridad Informática", "maestria", "Universidad de León", "España", 2014)],
         languages=[("Español", "nativo"), ("Inglés", "avanzado")],
         publications=[("articulo", "Ataques a redes universitarias: un estudio de dos años", 2022, "Revista de Seguridad Informática"),
                       ("capitulo_libro", "Buenas prácticas de seguridad en la nube", 2024, "Computación en la nube para pymes")]),
    dict(first_name="Paula Cristina", last_name="Navarro Silva", member_type="investigador", country="España",
         city="Salamanca", institution="Universidad de Salamanca", position="Investigadora en historia contemporánea",
         area=SOCIALES, subareas=["Historia", "Relaciones Internacionales"], keywords=["historia de América Latina", "migraciones"],
         research_lines=["Migración andina hacia España (1990-2010)"],
         education=[("Grado en Historia", "licenciatura", "Universidad de Salamanca", "España", 2008),
                    ("Doctorado en Historia", "doctorado", "Universidad Complutense de Madrid", "España", 2015)],
         languages=[("Español", "nativo"), ("Inglés", "avanzado"), ("Francés", "avanzado"), ("Portugués", "intermedio")],
         publications=[("libro", "Cruzar el océano: migrantes andinos en España", 2020, "Editorial universitaria"),
                       ("articulo", "Redes familiares y remesas", 2023, "Revista de Historia Contemporánea")]),
    dict(first_name="Sebastián Ignacio", last_name="Vargas León", member_type="estudiante", country="Ecuador", city="Quito",
         institution="UIDE", position="Estudiante de Administración de Empresas", area=NEGOCIOS,
         subareas=["Emprendimiento e Innovación", "Marketing"], keywords=["emprendimiento", "marketing digital"],
         research_lines=["Emprendimientos universitarios de base tecnológica"],
         education=[("Administración de Empresas (en curso)", "licenciatura", "UIDE", "Ecuador", 2026)],
         languages=[("Español", "nativo"), ("Inglés", "avanzado")],
         publications=[("proyecto", "Feria de emprendimiento estudiantil", 2025, "UIDE")]),
    dict(first_name="Daniela Patricia", last_name="Suárez Ponce", member_type="graduado", country="Ecuador", city="Guayaquil",
         institution="Universidad de Guayaquil", position="Enfermera de atención primaria", area=SALUD,
         subareas=["Enfermería", "Salud Pública"], keywords=["enfermería", "salud pública"],
         research_lines=["Cuidados paliativos en atención primaria"],
         education=[("Licenciatura en Enfermería", "licenciatura", "Universidad de Guayaquil", "Ecuador", 2019),
                    ("Especialización en Cuidados Paliativos", "especializacion", "Universidad Católica de Santiago de Guayaquil", "Ecuador", 2022)],
         languages=[("Español", "nativo"), ("Inglés", "intermedio")],
         publications=[("articulo", "Acompañar en casa: cuidados paliativos en barrios populares", 2023, "Revista de Enfermería")]),
    # Pendientes de revisión: no deben aparecer en el directorio hasta que un validador los apruebe
    dict(first_name="Roberto Carlos", last_name="Espinoza Mena", member_type="investigador", country="Ecuador", city="Loja",
         institution="Universidad Técnica Particular de Loja", position="Investigador en energías renovables",
         area=BASICAS, subareas=["Física", "Ciencias de la Tierra"], keywords=["energía solar", "cambio climático"],
         research_lines=["Potencial fotovoltaico en el sur del Ecuador"], status="submitted",
         education=[("Ingeniería Eléctrica", "licenciatura", "Universidad Técnica Particular de Loja", "Ecuador", 2012),
                    ("Maestría en Energías Renovables", "maestria", "Universidad de Jaén", "España", 2016)],
         languages=[("Español", "nativo"), ("Inglés", "avanzado")],
         publications=[("articulo", "Mapa solar de la provincia de Loja", 2022, "Revista de Energías Renovables")]),
    dict(first_name="Natalia Isabel", last_name="Cárdenas Ríos", member_type="docente", country="Colombia", city="Medellín",
         institution="Universidad de Antioquia", position="Docente de Estadística", area=BASICAS,
         subareas=["Estadística", "Matemáticas"], keywords=["estadística bayesiana", "ciencia de datos"],
         research_lines=["Modelos bayesianos para muestras pequeñas"], status="submitted",
         education=[("Estadística", "licenciatura", "Universidad Nacional de Colombia", "Colombia", 2007),
                    ("Doctorado en Estadística", "doctorado", "Universidad de Antioquia", "Colombia", 2016)],
         languages=[("Español", "nativo"), ("Inglés", "avanzado")],
         publications=[("articulo", "Encuestas pequeñas, conclusiones grandes", 2021, "Revista de Estadística")]),
]


def correo(persona: dict) -> str:
    return sin_tildes(f"{persona['first_name'].split()[0]}.{persona['last_name'].split()[0]}") + DOMINIO


def cargar() -> None:
    init_db()
    with Session(engine) as session:
        seed(session)
        if session.exec(select(User).where(User.email.endswith(DOMINIO))).first():
            print("Los datos de demostración ya estaban cargados; no se agregó nada.")
            return
        areas = {a.name: a for a in session.exec(select(KnowledgeArea))}
        clave = hash_password(secrets.token_urlsafe(16))
        for persona in PERSONAS:
            datos = dict(persona)
            educacion, idiomas, obras = datos.pop("education"), datos.pop("languages"), datos.pop("publications")
            area, subareas = datos.pop("area"), datos.pop("subareas")
            datos["member_type"] = MemberType(datos["member_type"])
            datos["status"] = ProfileStatus(datos.get("status", "approved"))
            usuario = User(email=correo(persona), hashed_password=clave, role=Role.member)
            usuario.profile = perfil = Profile(**datos, main_area_id=areas[area].id if area in areas else None)
            perfil.subareas = [areas[s] for s in subareas if s in areas]
            perfil.education = [Education(degree_title=t, level=AcademicLevel(n), university=u, country=p, graduation_year=a)
                                for t, n, u, p, a in educacion]
            perfil.languages = [Language(language=i, reading=LangLevel(n), writing=LangLevel(n), speaking=LangLevel(n))
                                for i, n in idiomas]
            perfil.publications = [Publication(kind=PublicationKind(k), title=t, year=a, venue=v) for k, t, a, v in obras]
            session.add(usuario)
            if perfil.status == ProfileStatus.submitted:
                avisar_validadores(session, f"Nueva postulación: {perfil.first_name} {perfil.last_name}")
        audit(session, None, "create", "demo", detail=f"{len(PERSONAS)} perfiles de demostración")
        session.commit()
    pendientes = sum(p.get("status") == "submitted" for p in PERSONAS)
    print(f"Listo: {len(PERSONAS)} perfiles de demostración ({len(PERSONAS) - pendientes} publicados, "
          f"{pendientes} pendientes de revisión).")


if __name__ == "__main__":
    cargar()
