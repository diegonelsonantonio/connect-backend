from flask import Flask, jsonify, request
from flask_pymongo import PyMongo
from flask_jwt_extended import JWTManager
from flask_cors import CORS
from .config import Config
import os

# Inicializa la extensión de PyMongo sin una app
mongo = PyMongo()

def create_app():
    """
    Función de fábrica para crear la instancia de la aplicación Flask.
    """
    app = Flask(__name__)
    
    # Carga la configuración desde el objeto Config
    app.config.from_object(Config)

    # Configura las extensiones
    mongo.init_app(app)
    JWTManager(app)
    # Habilita CORS para permitir peticiones desde el frontend de Angular
    CORS(app, resources={
        r"/api/*": {
            "origins": "*",
            "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS"],
            "allow_headers": ["Content-Type", "Authorization"]
        }
    })

    # Importa y registra los Blueprints (rutas)
    from .routes.auth_routes import auth_bp
    from .routes.post_routes import post_bp

    app.register_blueprint(auth_bp, url_prefix='/api')
    app.register_blueprint(post_bp, url_prefix='/api')

    # Ruta de health check
    @app.route('/api/health', methods=['GET'])
    def health_check():
        return jsonify({
            "status": "healthy",
            "message": "Connect API is running",
            "version": "1.0.0"
        }), 200

    # Ruta raíz para verificar que la API está funcionando
    @app.route('/api', methods=['GET'])
    def api_root():
        return jsonify({
            "message": "Connect API - Red Social",
            "endpoints": {
                "auth": "/api/login, /api/register",
                "posts": "/api/posts",
                "health": "/api/health",
                "test": "/api/test-cloudinary"
            }
        }), 200

    # Ruta de prueba para Backblaze B2
    @app.route('/api/test-b2', methods=['GET'])
    def test_b2():
        from .services.storage_service import configure_b2
        import os
        
        try:
            # Intentar configurar B2
            success = configure_b2()
            
            # Obtener información de las variables
            key_id = os.environ.get('B2_KEY_ID')
            application_key = os.environ.get('B2_APPLICATION_KEY')
            bucket_name = os.environ.get('B2_BUCKET_NAME')
            
            return jsonify({
                "b2_configured": success,
                "key_id_present": bool(key_id),
                "application_key_present": bool(application_key),
                "bucket_name_present": bool(bucket_name),
                "bucket_name": bucket_name,
                "key_id": key_id[:8] + "..." if key_id else None
            }), 200
            
        except Exception as e:
            return jsonify({
                "error": str(e),
                "b2_configured": False
            }), 500

    # Ruta de prueba para subida de imágenes
    @app.route('/api/test-upload', methods=['POST'])
    def test_upload():
        from .services.cloudinary_service import upload_image
        import logging
        
        logger = logging.getLogger(__name__)
        
        try:
            logger.info("=== INICIANDO TEST DE UPLOAD ===")
            
            # Verificar que venga el archivo
            if 'photo' not in request.files:
                logger.error(f"No se encontró 'photo' en request.files. Files disponibles: {list(request.files.keys())}")
                return jsonify({"error": "No se encontró el archivo 'photo'"}), 400
            
            file = request.files['photo']
            logger.info(f"Archivo recibido: {file.filename}, Content-Type: {file.content_type}")
            
            if file.filename == '':
                logger.error("Nombre de archivo vacío")
                return jsonify({"error": "Nombre de archivo vacío"}), 400
            
            # Intentar subir
            logger.info("Intentando subir a Cloudinary...")
            image_url = upload_image(file, "test_uploads")
            
            if image_url:
                logger.info(f"Upload exitoso: {image_url}")
                return jsonify({
                    "success": True,
                    "image_url": image_url,
                    "message": "Imagen subida exitosamente"
                }), 200
            else:
                logger.error("upload_image retornó None")
                return jsonify({
                    "success": False,
                    "error": "Error al subir imagen a Cloudinary"
                }), 500
                
        except Exception as e:
            logger.error(f"Error en test_upload: {str(e)}")
            import traceback
            logger.error(traceback.format_exc())
            return jsonify({
                "success": False,
                "error": str(e),
                "type": type(e).__name__
            }), 500

    # Endpoint de debug para upload sin autenticación
    @app.route('/api/debug-upload', methods=['POST'])
    def debug_upload():
        import logging
        logger = logging.getLogger(__name__)
        
        try:
            logger.info("=== DEBUG UPLOAD ===")
            logger.info(f"Content-Type: {request.content_type}")
            logger.info(f"Files: {list(request.files.keys())}")
            logger.info(f"Form: {list(request.form.keys())}")
            
            if 'photo' in request.files:
                file = request.files['photo']
                logger.info(f"Archivo encontrado: {file.filename}")
                logger.info(f"Content-Type del archivo: {file.content_type}")
                
                # Leer algunos bytes para verificar que es un archivo válido
                file.seek(0)
                first_bytes = file.read(10)
                file.seek(0)
                logger.info(f"Primeros bytes: {first_bytes}")
                
                return jsonify({
                    "success": True,
                    "filename": file.filename,
                    "content_type": file.content_type,
                    "first_bytes": str(first_bytes)
                }), 200
            else:
                return jsonify({
                    "success": False,
                    "error": "No se encontró 'photo'",
                    "files_received": list(request.files.keys()),
                    "form_received": dict(request.form)
                }), 400
                
        except Exception as e:
            logger.error(f"Error en debug_upload: {str(e)}")
            return jsonify({
                "success": False,
                "error": str(e)
            }), 500

    # Endpoint para verificar credenciales de Backblaze B2
    @app.route('/api/verify-b2', methods=['GET'])
    def verify_b2():
        from .services.storage_service import configure_b2
        import logging
        
        logger = logging.getLogger(__name__)
        
        try:
            # Obtener credenciales
            key_id = os.environ.get('B2_KEY_ID')
            application_key = os.environ.get('B2_APPLICATION_KEY')
            bucket_name = os.environ.get('B2_BUCKET_NAME')
            
            logger.info(f"Verificando credenciales B2...")
            
            # Intentar configurar B2
            success = configure_b2()
            
            return jsonify({
                "success": success,
                "message": "B2 configurado correctamente" if success else "Error configurando B2",
                "key_id_present": bool(key_id),
                "application_key_present": bool(application_key),
                "bucket_name": bucket_name,
                "key_id": key_id[:8] + "..." if key_id else None
            }), 200 if success else 500
                
        except Exception as e:
            logger.error(f"Error verificando B2: {str(e)}")
            return jsonify({
                "success": False,
                "error": str(e)
            }), 500

    # Endpoint para probar Cloudinary con más detalle
    @app.route('/api/test-cloudinary-detailed', methods=['POST'])
    def test_cloudinary_detailed():
        from .services.storage_service import upload_image, configure_b2
        import logging
        import cloudinary
        
        logger = logging.getLogger(__name__)
        
        try:
            logger.info("=== TEST CLOUDINARY DETALLADO ===")
            
            # Verificar configuración
            config_success = configure_b2()
            logger.info(f"Configuración B2 exitosa: {config_success}")
            
            if not config_success:
                return jsonify({
                    "success": False,
                    "error": "No se pudo configurar Backblaze B2"
                }), 500
            
            logger.info("B2 configurado correctamente")
            
            # Verificar archivo
            if 'photo' not in request.files:
                return jsonify({
                    "success": False,
                    "error": "No se encontró archivo 'photo'"
                }), 400
            
            file = request.files['photo']
            logger.info(f"Archivo: {file.filename}, Tipo: {file.content_type}")
            
            # Intentar subir
            logger.info("Intentando subir a Backblaze B2...")
            try:
                image_url = upload_image(file, "test_detailed")
                
                if image_url:
                    return jsonify({
                        "success": True,
                        "image_url": image_url,
                        "message": "Upload exitoso"
                    }), 200
                else:
                    return jsonify({
                        "success": False,
                        "error": "upload_image retornó None"
                    }), 500
                    
            except Exception as upload_error:
                logger.error(f"Error específico en upload: {str(upload_error)}")
                return jsonify({
                    "success": False,
                    "error": f"Error en upload: {str(upload_error)}",
                    "error_type": type(upload_error).__name__
                }), 500
                
        except Exception as e:
            logger.error(f"Error general: {str(e)}")
            return jsonify({
                "success": False,
                "error": str(e),
                "error_type": type(e).__name__
            }), 500

    return app
