import cloudinary
import cloudinary.uploader
import os
import logging

# Configurar logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Variable global para controlar si Cloudinary está configurado
_cloudinary_configured = False

def configure_cloudinary():
    """
    Configura Cloudinary de forma lazy (solo cuando se necesita).
    Esto asegura que las variables de entorno estén disponibles.
    """
    global _cloudinary_configured
    
    # Forzar reconfiguración para debug
    # if _cloudinary_configured:
    #     return True
    
    try:
        # IMPORTANTE: Usar os.environ.get() (igual que config.py)
        cloud_name = os.environ.get('CLOUDINARY_CLOUD_NAME')
        api_key = os.environ.get('CLOUDINARY_API_KEY')
        api_secret = os.environ.get('CLOUDINARY_API_SECRET')
        
        # Log detallado para debugging
        logger.info("Intentando configurar Cloudinary...")
        logger.info(f"Cloud Name presente: {bool(cloud_name)} - Valor: {cloud_name[:10] + '...' if cloud_name else 'None'}")
        logger.info(f"API Key presente: {bool(api_key)} - Valor: {api_key[:10] + '...' if api_key else 'None'}")
        logger.info(f"API Secret presente: {bool(api_secret)} - Valor: {api_secret[:10] + '...' if api_secret else 'None'}")
        logger.info(f"Variables de entorno disponibles: {[k for k in os.environ.keys() if 'CLOUDINARY' in k]}")
        
        if not cloud_name:
            raise ValueError("CLOUDINARY_CLOUD_NAME no está definida")
        if not api_key:
            raise ValueError("CLOUDINARY_API_KEY no está definida")
        if not api_secret:
            raise ValueError("CLOUDINARY_API_SECRET no está definida")
        
        cloudinary.config(
            cloud_name=cloud_name,
            api_key=api_key,
            api_secret=api_secret,
            secure=True  # Forzar HTTPS
        )
        
        # Verificar que la configuración se aplicó correctamente
        current_config = cloudinary.config()
        logger.info(f"Configuración aplicada - Cloud: {current_config.cloud_name}, API Key: {current_config.api_key}")
        
        _cloudinary_configured = True
        logger.info(f"Configurado exitosamente - Cloud: {cloud_name}")
        return True
        
    except Exception as e:
        logger.error(f"ERROR al configurar: {str(e)}")
        logger.error(f"Variables disponibles: {list(os.environ.keys())}")
        return False


def upload_image(file_data, folder_name="connect_posts"):
    """
    Sube un archivo a Cloudinary.
    :param file_data: El objeto de archivo (ej. de Flask request.files).
    :param folder_name: Carpeta de destino en Cloudinary.
    :return: URL segura del archivo subido o None si hay error.
    """
    try:
        # Configurar Cloudinary si no está configurado
        if not configure_cloudinary():
            logger.error("Cloudinary no está configurado")
            return None
        
        # Validar que el archivo existe
        if not file_data or not hasattr(file_data, 'read'):
            logger.error("Archivo inválido")
            return None
        
        # Resetear el puntero del archivo al inicio
        file_data.seek(0)
        
        logger.info(f"Subiendo imagen a carpeta: {folder_name}")
        
        # Subir a Cloudinary
        upload_result = cloudinary.uploader.upload(
            file_data,
            folder=folder_name,
            transformation={
                "width": 1080, 
                "height": 1080, 
                "crop": "limit", 
                "quality": "auto"
            },
            resource_type="image",
            unique_filename=True,
            overwrite=False
        )
        
        secure_url = upload_result.get('secure_url')
        
        if not secure_url:
            logger.error("No se recibió URL de Cloudinary")
            logger.error(f"Respuesta: {upload_result}")
            return None
        
        logger.info(f"Éxito: {secure_url}")
        return secure_url
        
    except cloudinary.exceptions.Error as e:
        logger.error(f"Error de Cloudinary: {str(e)}")
        return None
    except Exception as e:
        logger.error(f"Error inesperado: {str(e)}")
        import traceback
        logger.error(traceback.format_exc())
        return None