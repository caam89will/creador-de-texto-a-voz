from google.cloud import texttospeech
from google.api_core import exceptions
import os
from .base_engine import BaseEngine

class GoogleEngine(BaseEngine):
    """Motor de voz profesional usando Google Cloud TTS API."""
    
    def __init__(self, voice_name='es-ES-Neural2-A', language_code='es-ES', **kwargs):
        # Eliminamos el try/except para que el error real llegue a la interfaz web
        self.client = texttospeech.TextToSpeechClient()
        self.voice = texttospeech.VoiceSelectionParams(
            language_code=language_code,
            name=voice_name
        )
        self.audio_config = texttospeech.AudioConfig(
            audio_encoding=texttospeech.AudioEncoding.MP3
        )

    def speak(self, text: str) -> None:
        print(f"Reproduciendo vía Google Cloud: {text[:50]}...")

    def save_to_file(self, text: str, filename: str) -> None:
        try:
            # Google Cloud TTS tiene un límite de 5000 BYTES. 
            # Usamos un límite de 4000 caracteres para estar seguros (buffer de bytes).
            MAX_CHARS = 4000
            audio_content_list = []
            
            # Dividimos el texto en fragmentos para procesar archivos largos completos
            for i in range(0, len(text), MAX_CHARS):
                chunk = text[i:i + MAX_CHARS]
                if not chunk.strip():
                    continue
                
                synthesis_input = texttospeech.SynthesisInput(text=chunk)
                response = self.client.synthesize_speech(
                    input=synthesis_input, 
                    voice=self.voice, 
                    audio_config=self.audio_config
                )
                audio_content_list.append(response.audio_content)

            if audio_content_list:
                with open(filename, "wb") as out:
                    for content in audio_content_list:
                        out.write(content)
                print(f"Audio completo generado exitosamente: {filename}")

        except exceptions.Forbidden as e:
            if "SERVICE_DISABLED" in str(e):
                raise RuntimeError("La API de Text-to-Speech está desactivada. Por favor, haz clic en el enlace de la terminal para activarla en tu consola de Google.")
            raise RuntimeError(f"Acceso denegado a Google Cloud (403): {e.message if hasattr(e, 'message') else e}")
        except Exception as e:
            raise RuntimeError(f"Error en Google Cloud TTS API: {e}")