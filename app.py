import os  # Módulo para manejar rutas de archivos y variables de entorno
from flask import Flask, render_template, request, send_from_directory  # Framework web para la interfaz
from readers.engine_factory import EngineFactory  # Fábrica que gestiona los diferentes motores de voz (IA/Local)
import uuid  # Generador de nombres únicos para evitar conflictos de archivos
from PyPDF2 import PdfReader  # Extractor de texto para archivos PDF
import pyttsx3  # Motor para detectar voces instaladas en el sistema local
import re  # Expresiones regulares para limpiar y normalizar el texto
import docx  # Extractor de texto para archivos de Microsoft Word

# Configuración de carpetas de almacenamiento
app = Flask(__name__) 
AUDIO_FOLDER = os.path.join('static', 'audio')
UPLOAD_FOLDER = os.path.join('static', 'uploads')

# Crea las carpetas automáticamente si no existen para evitar errores
os.makedirs(AUDIO_FOLDER, exist_ok=True)
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

def sanitize_text(text):
    """Limpia el texto para mejorar la fluidez del audio."""
    # Elimina caracteres no deseados y normaliza espacios
    text = text.replace('\r', ' ')
    # Mantenemos puntuación clave (guiones, comillas, paréntesis) para el storytelling
    text = re.sub(r'[^\w\s.,!?;:áéíóúÁÉÍÓÚñÑ\-\"\']', '', text)
    text = re.sub(r'\s+', ' ', text)
    return text.strip()

def extract_text(file):
    """Extrae texto de archivos .txt, .pdf o .docx"""
    filename = file.filename.lower()
    if filename.endswith('.txt'):
        return file.read().decode('utf-8')
    elif filename.endswith('.pdf'):
        reader = PdfReader(file)
        # Unimos con espacio para evitar que las palabras de fin e inicio de página se peguen
        return " ".join([page.extract_text() or "" for page in reader.pages])
    elif filename.endswith('.docx'):
        doc = docx.Document(file)
        return "\n".join([para.text for para in doc.paragraphs])
    return ""

def get_local_voices():
    """Obtiene una lista de voces disponibles en el sistema."""
    try:
        engine = pyttsx3.init()
        voices = engine.getProperty('voices')
        engine.stop() 
        
        processed_voices = []
        for i, voice in enumerate(voices):
            # Limpiamos el nombre para que se vea como "Dalia" o "Sabina"
            # Quitamos "Microsoft", "Desktop", "Mobile" y los idiomas del paréntesis
            name = voice.name.replace("Microsoft ", "").replace(" Desktop", "").replace(" Mobile", "")
            name = name.split("-")[0].split("(")[0].strip()
            processed_voices.append({'id': i, 'name': f"Voz Local: {name}"})
        return processed_voices
    except:
        return []

def get_google_cloud_voices():
    """Voces de alta calidad de Google Cloud API."""
    return [
        {'id': 'google_es-ES-Studio-F_es-ES', 'name': 'Studio: Narradora Profesional (España)'},
        {'id': 'google_es-ES-Studio-C_es-ES', 'name': 'Studio: Narrador Profundo (España)'},
        {'id': 'google_es-US-Studio-B_es-US', 'name': 'Studio: Voz Radiofónica (Latino)'},
        {'id': 'google_es-US-Neural2-A_es-US', 'name': 'Neural: Voz Suave (US)'},
        {'id': 'google_en-US-Neural2-F_en-US', 'name': 'Google Cloud: English (US) Female'},
        {'id': 'google_en-GB-Neural2-B_en-GB', 'name': 'Google Cloud: English (UK) Male'}
    ]

def wrap_ssml(text):
    """Convierte texto plano en SSML válido para máxima expresividad."""
    # Escapar caracteres reservados de XML para que no rompan la petición
    text = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    # Envolvemos en etiqueta <speak> para activar la prosodia avanzada de Google
    return f"<speak>{text}</speak>"

@app.route('/', methods=['GET', 'POST'])
def index():
    audio_file = None
    video_file = None
    error_message = None
    local_voices = get_local_voices() # Carga voces del sistema
    google_voices = get_google_cloud_voices() # Carga voces premium
    
    # Si hay un POST, usamos lo enviado, si no, una por defecto
    selected_voice = request.form.get('voice_config', 'google_es-US-Neural2-A_es-US')
    # Intentamos obtener la ruta desde el sistema o buscamos un archivo 'google_key.json' en la carpeta del proyecto
    local_key = os.path.join(os.path.dirname(__file__), 'google_key.json')
    credentials_path = os.environ.get('GOOGLE_APPLICATION_CREDENTIALS', local_key)
    
    search_query = request.form.get('search_query', '').strip() # Tema para buscar fotos
    show_images = request.form.get('show_images') == 'on' # Estado del switch de imágenes
    pitch = request.form.get('pitch', '0.0') # Tono de voz
    
    if request.method == 'POST':
        parts = selected_voice.split('_') # Divide el ID de la voz para saber el tipo (google, local, etc)
        engine_type = parts[0]

        # Validación de credenciales para Google
        if engine_type == 'google':
            if not os.path.exists(credentials_path):
                error_message = "Error: Llave de Google no detectada. Coloca tu archivo JSON como 'google_key.json' en la carpeta del proyecto."
            else:
                os.environ['GOOGLE_APPLICATION_CREDENTIALS'] = credentials_path # Inyecta la ruta de la API Key

        params = { # Diccionario de parámetros para el motor de audio
            'rate': int(request.form.get('rate', 150)), # Default para LocalEngine
            'volume': float(request.form.get('volume', 1.0)), # Default para LocalEngine
            'pitch': float(pitch) # Tono para Google Engine
        }

        if engine_type == 'google':
            # Formato: google_NombreVoz_CodigoIdioma
            params['voice_name'] = parts[1]
            params['language_code'] = parts[2]
        elif engine_type == 'openai':
            # Integración con OpenAI TTS
            params['voice'] = parts[1]
        elif engine_type == 'eleven':
            # Integración con ElevenLabs
            params['voice_id'] = parts[1]
        elif engine_type == 'local':
            params['voice_index'] = int(parts[1])
        
        # Obtener texto del área de texto o del archivo subido
        text = request.form.get('text', '')
        file = request.files.get('file') # Archivo de documento
        
        if file and file.filename != '':
            file_text = extract_text(file) # Extrae el contenido del PDF/Docx
            if file_text:
                text = file_text

        # Solo procedemos si no hay errores previos de configuración
        if not error_message and text and text.strip():
            # Limpiamos el texto antes de enviarlo al motor para mayor fluidez
            text = sanitize_text(text)
            
            # Si es Google, activamos el modo SSML para interpretación humana
            if engine_type == 'google':
                text = wrap_ssml(text)
            
            # Crear un nombre de archivo único
            filename = f"{uuid.uuid4()}.mp3"
            filepath = os.path.join(AUDIO_FOLDER, filename)
            
            try:
                engine = EngineFactory.get_engine(engine_type, **params) # Crea el motor adecuado
                engine.save_to_file(text, filepath) # Genera el archivo MP3
                # Solo si la generación fue exitosa, asignamos el archivo para la web
                audio_file = filename

            except Exception as e:
                error_message = f"Error al generar audio: {e}"
                print(error_message)

    return render_template( # Envía todos los datos a la interfaz HTML
        'index.html', 
        audio_file=audio_file, 
        local_voices=local_voices, 
        google_voices=google_voices,
        selected_voice=selected_voice,
        error_message=error_message,
        pitch=pitch
    )

# Rutas para permitir la descarga de los archivos procesados
@app.route('/download/<filename>')
def download_file(filename):
    return send_from_directory(AUDIO_FOLDER, filename)

# Punto de entrada del programa
if __name__ == '__main__':
    app.run(debug=True, port=5001)