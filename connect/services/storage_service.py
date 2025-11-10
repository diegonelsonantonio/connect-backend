import os
import logging
import uuid
from datetime import datetime
import requests
import base64
import hashlib

# Configurar logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Variables globales para B2
_b2_configured = False
_b2_auth_token = None
_b2_api_url = None
_b2_download_url = None
_b2_account_id = None

def configure_b2():
    """
    Configura Backblaze B2 y obtiene el token de autorización.
    """
    global _b2_configured, _b2_auth_token, _b2_api_url, _b2_download_url, _b2_account_id
    
    if _b2_configured and _b2_auth_token:
        return True
    
    try:
        # Obtener credenciales de B2
        key_id = os.environ.get('B2_KEY_ID')
        application_key = os.environ.get('B2_APPLICATION_KEY')
        bucket_name = os.environ.get('B2_BUCKET_NAME')
        
        logger.info("Configurando Backblaze B2...")
        logger.info(f"Key ID presente: {key_id}")
        logger.info(f"Application Key presente: {application_key}")
        logger.info(f"Bucket Name: {bucket_name}")
        
        if not key_id or not application_key or not bucket_name:
            raise ValueError("Faltan credenciales de B2")
        
        # Autorizar con B2
        auth_url = "https://api.backblazeb2.com/b2api/v4/b2_authorize_account"
        
        # Crear header de autorización
        credentials = f"{key_id}:{application_key}"
        encoded_credentials = base64.b64encode(credentials.encode()).decode()
        
        headers = {
            'Authorization': f'Basic {encoded_credentials}'
        }
        
        logger.info(f"Headers blackblaze: {headers}")  
        
        logger.info("Autorizando con Backblaze B2...")
        response = requests.get(auth_url, headers=headers)
        # logger.error(f"res: {response.text}")
        if response.status_code != 200:
            logger.error(f"Error de autorización B2: {response.status_code} - {response.text}")
            return False
        
        auth_data = response.json()
        _b2_auth_token = auth_data['authorizationToken']
        _b2_api_url = auth_data['apiInfo']['storageApi']['apiUrl']
        _b2_download_url = auth_data['apiInfo']['storageApi']['downloadUrl']
        _b2_account_id = auth_data['accountId']
        
        _b2_configured = True
        logger.info(f"B2 configurado exitosamente - Account ID: {_b2_account_id}")
        return True
        
    except Exception as e:
        logger.error(f"Error configurando B2: {str(e)}")
        return False

def get_upload_url():
    """
    Obtiene una URL de subida para el bucket.
    """
    try:
        bucket_name = os.environ.get('B2_BUCKET_NAME')
        
        # Primero obtener el bucket ID
        bucket_url = f"{_b2_api_url}/b2api/v2/b2_list_buckets"
        headers = {
            'Authorization': _b2_auth_token,
            'Content-Type': 'application/json'
        }
        
        data = {
            'accountId': _b2_account_id
        }
        
        response = requests.post(bucket_url, headers=headers, json=data)
        if response.status_code != 200:
            logger.error(f"Error obteniendo bucket: {response.text}")
            return None, None
        
        buckets = response.json()['buckets']
        if not buckets:
            logger.error(f"Bucket {bucket_name} no encontrado")
            return None, None
        
        bucket_id = buckets[0]['bucketId']
                
        # Obtener URL de subida
        upload_url_endpoint = f"{_b2_api_url}/b2api/v2/b2_get_upload_url"
        data = {'bucketId': bucket_id}
        
        response = requests.post(upload_url_endpoint, headers=headers, json=data)
        if response.status_code != 200:
            logger.error(f"Error obteniendo upload URL: {response.text}")
            return None, None
        
        upload_data = response.json()
        return upload_data['uploadUrl'], upload_data['authorizationToken']
        
    except Exception as e:
        logger.error(f"Error obteniendo upload URL: {str(e)}")
        return None, None

def upload_image(file_data, folder_name="connect_posts"):
    """
    Sube un archivo a Backblaze B2.
    :param file_data: El objeto de archivo (ej. de Flask request.files).
    :param folder_name: Carpeta de destino (prefijo del nombre).
    :return: URL pública del archivo subido o None si hay error.
    """
    try:
        # Configurar B2 si no está configurado
        if not configure_b2():
            logger.error("B2 no está configurado")
            return None
        
        # Validar que el archivo existe
        if not file_data or not hasattr(file_data, 'read'):
            logger.error("Archivo inválido")
            return None
        
        # Resetear el puntero del archivo al inicio
        file_data.seek(0)
        file_content = file_data.read()
        file_data.seek(0)
        
        # Generar nombre único para el archivo
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        unique_id = str(uuid.uuid4())[:8]
        file_extension = file_data.filename.split('.')[-1] if '.' in file_data.filename else 'jpg'
        file_name = f"{folder_name}/{timestamp}_{unique_id}.{file_extension}"
        
        logger.info(f"Subiendo imagen: {file_name}")
        
        # Obtener URL de subida
        upload_url, upload_auth_token = get_upload_url()
        logger.info(f"upload_url: {upload_url}")
        logger.info(f"upload_auth_token: {upload_auth_token}")
        
        if not upload_url:
            logger.error("No se pudo obtener URL de subida")
            return None
        
        # Calcular SHA1 del archivo
        sha1_hash = hashlib.sha1(file_content).hexdigest()
        
        # Headers para la subida
        headers = {
            'Authorization': upload_auth_token,
            'X-Bz-File-Name': file_name,
            'Content-Type': file_data.content_type or 'image/jpeg',
            'X-Bz-Content-Sha1': sha1_hash,
            'X-Bz-Info-src_last_modified_millis': str(int(datetime.now().timestamp() * 1000))
        }
        
        # Subir archivo
        logger.info("Subiendo archivo a B2...")
        response = requests.post(upload_url, headers=headers, data=file_content)
        
        if response.status_code != 200:
            logger.error(f"Error subiendo archivo: {response.status_code} - {response.text}")
            return None
        
        upload_result = response.json()
        
        # Construir URL pública
        bucket_name = os.environ.get('B2_BUCKET_NAME')
        public_url = f"{_b2_download_url}/file/{bucket_name}/{file_name}"
        
        logger.info(f"Archivo subido exitosamente: {public_url}")
        return public_url
        
    except Exception as e:
        logger.error(f"Error inesperado subiendo a B2: {str(e)}")
        import traceback
        logger.error(traceback.format_exc())
        return None