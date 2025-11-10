import os
from dotenv import load_dotenv

# Carga las variables del archivo .env al entorno
load_dotenv()

class Config:
    """
    Clase para manejar la configuración de la aplicación.
    Lee las variables de entorno para mantener la información sensible segura.
    """
    SECRET_KEY = os.environ.get('SECRET_KEY')
    JWT_SECRET_KEY = os.environ.get('JWT_SECRET_KEY')
    MONGO_URI = os.environ.get('MONGO_URI')
    
    # Configuración para Google Cloud Storage
    GCS_BUCKET_NAME = os.environ.get('GCS_BUCKET_NAME')
    # Las credenciales de GCS se leen automáticamente por la librería
    # si la variable de entorno GOOGLE_APPLICATION_CREDENTIALS está configurada.

