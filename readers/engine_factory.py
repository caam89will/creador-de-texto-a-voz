from .local_engine import LocalEngine
from .google_engine import GoogleEngine
from .base_engine import BaseEngine

class EngineFactory:
    """Fábrica para obtener instancias de motores de voz desde la carpeta readers."""

    @staticmethod
    def get_engine(engine_type: str = "local", **kwargs) -> BaseEngine:
        """Retorna una instancia del motor solicitado."""
        engines = {
            "local": LocalEngine,
            "google": GoogleEngine
        }
        
        engine_class = engines.get(engine_type.lower())
        if not engine_class:
            raise ValueError(f"El motor '{engine_type}' no está soportado.")
        
        return engine_class(**kwargs)