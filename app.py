import os  # Módulo para manejar rutas de archivos y variables de entorno
from flask import Flask, render_template, request, send_from_directory  # Framework web para la interfaz
from readers.engine_factory import EngineFactory  # Fábrica que gestiona los diferentes motores de voz (IA/Local)
import uuid  # Generador de nombres únicos para evitar conflictos de archivos
from PyPDF2 import PdfReader  # Extractor de texto para archivos PDF
import pyttsx3  # Motor para detectar voces instaladas en el sistema local
import re  # Expresiones regulares para limpiar y normalizar el texto
import docx  # Extractor de texto para archivos de Microsoft Word
import requests  # Realiza peticiones HTTP para descargar imágenes de APIs externas
try:
    # Intento de importación para MoviePy v2.0+
    from moviepy import ImageClip, concatenate_videoclips, AudioFileClip
except ImportError:
    # Caída para versiones antiguas (v1.0.3)
    from moviepy.editor import ImageClip, concatenate_videoclips, AudioFileClip

# Configuración de carpetas de almacenamiento
app = Flask(__name__) 
AUDIO_FOLDER = os.path.join('static', 'audio')
VIDEO_FOLDER = os.path.join('static', 'videos')
UPLOAD_FOLDER = os.path.join('static', 'uploads')

# Crea las carpetas automáticamente si no existen para evitar errores
os.makedirs(AUDIO_FOLDER, exist_ok=True)
os.makedirs(VIDEO_FOLDER, exist_ok=True)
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

def download_pexels_images(query, api_key, folder, limit=10):
    """Busca y descarga imágenes de Pexels automáticamente."""
    headers = {"Authorization": api_key}
    url = f"https://api.pexels.com/v1/search?query={query}&per_page={limit}"
    try:
        response = requests.get(url, headers=headers)
        if response.status_code == 200:
            data = response.json()
            downloaded_paths = []
            for photo in data.get('photos', []):
                img_url = photo['src']['large']
                img_data = requests.get(img_url).content
                img_filename = f"pexels_{uuid.uuid4()}.jpg"
                img_path = os.path.join(folder, img_filename)
                with open(img_path, 'wb') as handler:
                    handler.write(img_data)
                downloaded_paths.append(img_path)
            return downloaded_paths
    except Exception as e:
        print(f"Error al conectar con Pexels: {e}")
    return []

def download_pixabay_images(query, api_key, folder, limit=5):
    """Busca y descarga imágenes de Pixabay automáticamente."""
    url = "https://pixabay.com/api/"
    params = {
        "key": api_key,
        "q": query,
        "per_page": limit,
        "image_type": "photo"
    }
    try:
        response = requests.get(url, params=params)
        if response.status_code == 200:
            data = response.json()
            downloaded_paths = []
            for hit in data.get('hits', []):
                img_url = hit.get('largeImageURL')
                if not img_url: continue
                img_data = requests.get(img_url).content
                img_filename = f"pixabay_{uuid.uuid4()}.jpg"
                img_path = os.path.join(folder, img_filename)
                with open(img_path, 'wb') as handler:
                    handler.write(img_data)
                downloaded_paths.append(img_path)
            return downloaded_paths
    except Exception as e:
        print(f"Error al conectar con Pixabay: {e}")
    return []

def download_freepik_images(query, api_key, folder, limit=5):
    """Busca y descarga imágenes de Freepik automáticamente."""
    url = "https://api.freepik.com/v1/resources"
    headers = {"x-freepik-api-key": api_key}
    params = {"term": query, "limit": limit, "filters[content_type]": "photo"}
    try:
        response = requests.get(url, headers=headers, params=params)
        if response.status_code == 200:
            data = response.json()
            downloaded_paths = []
            for item in data.get('data', []):
                img_url = item.get('image', {}).get('source', {}).get('url')
                if not img_url: continue
                img_data = requests.get(img_url).content
                img_filename = f"freepik_{uuid.uuid4()}.jpg"
                img_path = os.path.join(folder, img_filename)
                with open(img_path, 'wb') as handler:
                    handler.write(img_data)
                downloaded_paths.append(img_path)
            return downloaded_paths
    except Exception as e:
        print(f"Error al conectar con Freepik: {e}")
    return []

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
    # Las credenciales de Google se manejan ahora por variable de entorno o config interna
    credentials_path = os.environ.get('GOOGLE_APPLICATION_CREDENTIALS', '')
    
    search_query = request.form.get('search_query', '').strip() # Tema para buscar fotos
    show_images = request.form.get('show_images') == 'on' # Estado del switch de imágenes
    pitch = request.form.get('pitch', '0.0') # Tono de voz
    
    if request.method == 'POST':
        parts = selected_voice.split('_') # Divide el ID de la voz para saber el tipo (google, local, etc)
        engine_type = parts[0]

        # Validación de credenciales para Google
        if engine_type == 'google':
            if not credentials_path:
                error_message = "Error: Configura GOOGLE_APPLICATION_CREDENTIALS en el servidor."
            elif not os.path.exists(credentials_path):
                error_message = f"Error: No se encontró el archivo en la ruta: {credentials_path}"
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
        image_files = request.files.getlist('images') # Archivos de imagen manuales
        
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

                # --- Lógica de Creación de Video (Solo si está activado) ---
                temp_images = []
                
                if show_images and search_query:
                    # Las API Keys se obtienen ahora del entorno (Entorno Seguro)
                    pex_key = os.environ.get('PEXELS_API_KEY')
                    pix_key = os.environ.get('PIXABAY_API_KEY')
                    fre_key = os.environ.get('FREEPIK_API_KEY')
                    
                    if pex_key: temp_images.extend(download_pexels_images(search_query, pex_key, UPLOAD_FOLDER, limit=5)) # Descarga de Pexels
                    if pix_key: temp_images.extend(download_pixabay_images(search_query, pix_key, UPLOAD_FOLDER, limit=5))
                    if fre_key: temp_images.extend(download_freepik_images(search_query, fre_key, UPLOAD_FOLDER, limit=5))
                
                # Opción B: Imágenes subidas por el usuario
                if not temp_images and image_files and image_files[0].filename != '':
                    for img in image_files:
                        img_path = os.path.join(UPLOAD_FOLDER, img.filename)
                        img.save(img_path)
                        temp_images.append(img_path)

                if temp_images:
                    try:
                        audio_clip = AudioFileClip(filepath) # Carga el audio recién creado
                        duration_per_image = audio_clip.duration / len(temp_images) # Calcula tiempo por foto
                        
                        clips = []
                        for m in temp_images:
                            clip = ImageClip(m)
                            # Compatibilidad con MoviePy v2.0+ (with_duration, resized) 
                            # y versiones anteriores (set_duration, resize)
                            if hasattr(clip, "with_duration"):
                                # Redimensionamos y centramos para un look profesional
                                clip = clip.with_duration(duration_per_image).resized(height=720)
                            else:
                                clip = clip.set_duration(duration_per_image).resize(height=720)
                            clips.append(clip)
                        
                        video = concatenate_videoclips(clips, method="compose") # Une todas las fotos
                        
                        if hasattr(video, "with_audio"):
                            video = video.with_audio(audio_clip)
                        else:
                            video = video.set_audio(audio_clip)
                        
                        v_filename = f"{uuid.uuid4()}.mp4"
                        v_filepath = os.path.join(VIDEO_FOLDER, v_filename)
                        video.write_videofile(v_filepath, fps=24, codec="libx264")
                        
                        video_file = v_filename
                    except Exception as ve:
                        error_message = f"Error al crear video: {ve}"

            except Exception as e:
                error_message = f"Error al generar audio: {e}"
                print(error_message)

    return render_template( # Envía todos los datos a la interfaz HTML
        'index.html', 
        audio_file=audio_file, 
        video_file=video_file,
        local_voices=local_voices, 
        google_voices=google_voices,
        selected_voice=selected_voice,
        error_message=error_message,
        credentials_path=credentials_path,
        search_query=search_query,
        pitch=pitch
    )

# Rutas para permitir la descarga de los archivos procesados
@app.route('/download/<filename>')
def download_file(filename):
    return send_from_directory(AUDIO_FOLDER, filename)

@app.route('/download_video/<filename>')
def download_video(filename):
    return send_from_directory(VIDEO_FOLDER, filename)

# Punto de entrada del programa
if __name__ == '__main__':
    app.run(debug=True, port=5001)