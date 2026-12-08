"""Herramienta `clasificar_sentimiento`: el modelo del primer parcial."""

from pydantic import Field

from app.config import UMBRAL_CLASIFICACION
from app.herramientas.contexto import Clasificacion, Contexto
from app.herramientas.registro import Argumentos, Herramienta


class ArgumentosClasificar(Argumentos):
    texto_resena: str = Field(
        min_length=1, max_length=2000, description="Texto de la reseña, copiado literalmente del mensaje del usuario."
    )


def normalizar(texto: str) -> str:
    """Ignora mayúsculas, espacios y saltos de línea al comparar."""
    return " ".join(texto.casefold().split())


def crear(contexto: Contexto) -> Herramienta:
    def clasificar(datos: ArgumentosClasificar) -> dict:
        resena = normalizar(datos.texto_resena)
        if not any(resena in normalizar(mensaje) for mensaje in contexto.mensajes_usuario):
            raise ValueError("Ese texto no está en los mensajes del usuario. Cópialo literalmente, sin cambiarlo.")
        prediccion = contexto.backend.predecir(datos.texto_resena)
        anterior = contexto.clasificacion
        if anterior and normalizar(anterior.resena) != resena:
            contexto.caso_id = None  # es otra reseña: el caso anterior no le corresponde
        contexto.clasificacion = Clasificacion(
            resena=datos.texto_resena, sentimiento=prediccion.sentimiento, probabilidad=prediccion.probabilidad
        )
        return {
            "sentimiento": prediccion.sentimiento,
            "probabilidad": prediccion.probabilidad,
            "requiere_revision_humana": prediccion.probabilidad < UMBRAL_CLASIFICACION,
        }

    return Herramienta(
        nombre="clasificar_sentimiento",
        descripcion=(
            "Clasifica una reseña de hotel como Positivo o Negativo, con su probabilidad, usando el modelo "
            "entrenado del hotel. Úsala siempre que el usuario comparta una reseña: no deduzcas el sentimiento "
            "por tu cuenta. No sirve para preguntas."
        ),
        argumentos=ArgumentosClasificar,
        funcion=clasificar,
    )
