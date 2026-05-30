from abc import ABC, abstractmethod

class BaseEngine(ABC):
    """Clase base para los motores de texto a voz."""
    
    @abstractmethod
    def speak(self, text: str) -> None:
        """Reproduce el texto directamente."""
        pass

    @abstractmethod
    def save_to_file(self, text: str, filename: str) -> None:
        """Guarda el texto convertido a voz en un archivo."""
        pass