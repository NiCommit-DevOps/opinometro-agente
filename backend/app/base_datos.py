"""Conexión a PostgreSQL. Las tablas se crean con base_datos/01_tablas.sql."""

from collections.abc import Iterator

from sqlalchemy import MetaData, create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import url_base_datos

# pool_pre_ping: si PostgreSQL se reinicia, descarta las conexiones muertas.
motor = create_engine(
    url_base_datos(), pool_pre_ping=True, connect_args={"connect_timeout": 5}
)
CrearSesion = sessionmaker(motor, expire_on_commit=False)


class Entidad(DeclarativeBase):
    """Base de todas las entidades: viven en el esquema `backend`."""

    metadata = MetaData(schema="backend")


def obtener_sesion() -> Iterator[Session]:
    """Dependencia de FastAPI: una sesión por petición, que se cierra al terminar."""
    with CrearSesion() as sesion:
        yield sesion
