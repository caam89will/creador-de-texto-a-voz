import pyttsx3
from .base_engine import BaseEngine

class LocalEngine(BaseEngine):
    """Motor de voz local usando pyttsx3."""
    
    def __init__(self, rate: int = 150, volume: float = 1.0, voice_index: int = 0, **kwargs):
        self.engine = pyttsx3.init()
        self.engine.setProperty('rate', rate)
        self.engine.setProperty('volume', volume)
        
        # Intentar establecer la voz por índice
        voices = self.engine.getProperty('voices')
        if voices and len(voices) > voice_index:
            self.engine.setProperty('voice', voices[voice_index].id)

    def speak(self, text: str) -> None:
        """Habla el texto usando el motor del sistema operativo."""
        self.engine.say(text)
        self.engine.runAndWait()

    def save_to_file(self, text: str, filename: str) -> None:
        """Guarda el audio en un archivo MP3."""
        self.engine.save_to_file(text, filename)
        self.engine.runAndWait()