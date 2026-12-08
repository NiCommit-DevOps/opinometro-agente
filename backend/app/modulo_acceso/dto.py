"""Datos que entran y salen de los endpoints de acceso."""

import re

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.modulo_acceso.entidad import Rol


class LoginRequest(BaseModel):
    correo: str = Field(examples=["recepcion@opinometro.bo"])
    contrasena: str

    @field_validator("correo")
    @classmethod
    def validar_correo(cls, valor: str) -> str:
        valor = valor.strip().lower()
        if len(valor) > 150 or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", valor):
            raise ValueError("Escribe un correo válido.")
        return valor

    @field_validator("contrasena")
    @classmethod
    def validar_contrasena(cls, valor: str) -> str:
        if not 1 <= len(valor) <= 128:
            raise ValueError("Escribe tu contraseña (hasta 128 caracteres).")
        return valor


class UsuarioResponse(BaseModel):
    """Datos públicos del usuario: nunca incluye el hash de la contraseña."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    nombre: str
    correo: str
    rol: Rol


class LoginResponse(BaseModel):
    token: str
    usuario: UsuarioResponse
