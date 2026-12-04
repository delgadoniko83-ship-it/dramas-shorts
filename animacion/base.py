"""Contrato común. No genera contenido por sí solo ni simula animación."""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path
from typing import Any

class ErrorProveedor(RuntimeError):
    """Error claro de configuración, capacidad o ejecución del motor."""

@dataclass
class ResultadoPlano:
    archivo: Path
    duracion_segundos: float
    proveedor: str
    metadatos: dict[str, Any]

class ProveedorAnimacion(ABC):
    """Interfaz que deberá implementar un motor real de imagen-a-video/animación."""
    nombre = "proveedor-no-configurado"

    @abstractmethod
    def comprobar_requisitos(self) -> dict[str, Any]:
        """Devuelve disponibilidad, requisitos y límites sin consumir créditos."""
        raise NotImplementedError

    @abstractmethod
    def animar_plano(self, *, imagen_referencia: Path, prompt_movimiento: str,
                     duracion_segundos: float, salida: Path,
                     referencias_personajes: list[Path] | None = None) -> ResultadoPlano:
        """Genera un plano con movimiento real; nunca reemplazar por zoom de imagen fija."""
        raise NotImplementedError


def validar_resultado(resultado: ResultadoPlano) -> None:
    if not resultado.archivo.is_file():
        raise ErrorProveedor(f"El proveedor no creó el archivo: {resultado.archivo}")
    if resultado.archivo.stat().st_size < 10_000:
        raise ErrorProveedor("El archivo generado es demasiado pequeño para considerarse un plano válido.")
    if resultado.duracion_segundos <= 0:
        raise ErrorProveedor("La duración del plano debe ser mayor que cero.")
