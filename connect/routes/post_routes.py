from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from .. import mongo
from bson.objectid import ObjectId
import datetime
import logging
from ..services.storage_service import upload_image

# Configurar logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

post_bp = Blueprint('post_bp', __name__)

# Función auxiliar para crear notificaciones
def create_notification(user_id, type, message, related_post_id=None, from_user_id=None):
    try:
        notification = {
            "user_id": ObjectId(user_id),
            "type": type,
            "message": message,
            "related_post_id": ObjectId(related_post_id) if related_post_id else None,
            "from_user_id": ObjectId(from_user_id) if from_user_id else None,
            "read": False,
            "createdAt": datetime.datetime.utcnow()
        }
        mongo.db.notifications.insert_one(notification)
    except Exception as e:
        print(f"Error creando notificación: {str(e)}")

@post_bp.route('/posts', methods=['POST'])
@jwt_required()
def create_post():
    try:
        logger.info("=== Iniciando creación de post ===")
        
        current_user_id = get_jwt_identity()
        logger.info(f"Usuario: {current_user_id}")
        
        user = mongo.db.users.find_one({"_id": ObjectId(current_user_id)})
        
        if not user:
            logger.error(f"Usuario {current_user_id} no encontrado")
            return jsonify({"msg": "Usuario no encontrado"}), 404

        logger.info(f"Usuario encontrado: {user.get('username')}")

        # Log de debugging para request
        logger.info(f"Content-Type: {request.content_type}")
        logger.info(f"Files en request: {list(request.files.keys())}")
        logger.info(f"Form data en request: {list(request.form.keys())}")
        
        # Validar que venga el archivo
        if 'photo' not in request.files:
            logger.error("No se encontró 'photo' en request.files")
            logger.error(f"Files recibidos: {list(request.files.keys())}")
            logger.error(f"Form recibido: {dict(request.form)}")
            return jsonify({"msg": "No se encontró el archivo de la foto"}), 400
    
        file = request.files['photo']
        description = request.form.get('description', '')
        
        logger.info(f"Archivo: {file.filename}")
        logger.info(f"Descripción: {description[:50] if description else '(vacía)'}...")

        if file.filename == '':
            logger.error("Nombre de archivo vacío")
            return jsonify({"msg": "No se seleccionó ningún archivo"}), 400

        # Validar tipo de archivo por extensión y MIME type
        allowed_extensions = {'png', 'jpg', 'jpeg', 'gif', 'webp'}
        allowed_mime_types = {'image/png', 'image/jpg', 'image/jpeg', 'image/gif', 'image/webp'}
        
        file_extension = file.filename.rsplit('.', 1)[1].lower() if '.' in file.filename else ''
        mime_type = file.content_type or ''
        
        logger.info(f"Archivo: {file.filename}, Extensión: {file_extension}, MIME: {mime_type}")
        
        if file_extension not in allowed_extensions:
            logger.error(f"Extensión no permitida: {file_extension}")
            return jsonify({"msg": f"Extensión de archivo no permitida: {file_extension}. Use PNG, JPG, JPEG, GIF o WEBP"}), 400
            
        if mime_type and mime_type not in allowed_mime_types:
            logger.error(f"MIME type no permitido: {mime_type}")
            return jsonify({"msg": f"Tipo MIME no permitido: {mime_type}. Use imágenes válidas"}), 400

        logger.info(f"Archivo válido - Extensión: {file_extension}, MIME: {mime_type}")

        # Validar tamaño del archivo (máximo 10MB)
        file.seek(0, 2)  # Ir al final del archivo
        file_size = file.tell()  # Obtener el tamaño
        file.seek(0)  # Volver al inicio
        
        max_size = 10 * 1024 * 1024  # 10MB
        if file_size > max_size:
            logger.error(f"Archivo demasiado grande: {file_size} bytes (máximo: {max_size})")
            return jsonify({"msg": f"El archivo es demasiado grande ({file_size // (1024*1024)}MB). Máximo permitido: 10MB"}), 413
        
        logger.info(f"Tamaño del archivo válido: {file_size} bytes ({file_size // (1024*1024)}MB)")

        # Intentar subir la imagen a Backblaze B2
        logger.info("Subiendo imagen a Backblaze B2...")
        image_url = upload_image(file)
        
        if not image_url:
            logger.error("upload_image() retornó None")
            return jsonify({
                "msg": "Error al subir la imagen a Backblaze B2",
                "detail": "Verifica las credenciales de B2 en las variables de entorno"
            }), 500
        
        logger.info(f"Imagen subida exitosamente: {image_url}")
        
        # Crear el post en MongoDB
        post = {
            "user_id": ObjectId(current_user_id),
            "username": user['username'],
            "image_url": image_url,
            "description": description,
            "createdAt": datetime.datetime.utcnow(),
            "likes": [],
            "comments": []
        }
        
        logger.info("Guardando post en MongoDB...")
        result = mongo.db.posts.insert_one(post)
        logger.info(f"Post guardado con ID: {result.inserted_id}")
        
        return jsonify({
            "msg": "Publicación creada exitosamente", 
            "image_url": image_url,
            "post_id": str(result.inserted_id)
        }), 201

    except Exception as e:
        logger.error("===== ERROR CRÍTICO =====")
        logger.error(f"Tipo: {type(e).__name__}")
        logger.error(f"Mensaje: {str(e)}")
        import traceback
        logger.error("Traceback:")
        logger.error(traceback.format_exc())
        logger.error("========================")
        
        return jsonify({
            "msg": "Error al crear la publicación",
            "error": str(e),
            "type": type(e).__name__
        }), 500

@post_bp.route('/posts', methods=['GET'])
@jwt_required()
def get_posts():
    try:
        # Ordena los posts del más reciente al más antiguo
        posts = mongo.db.posts.find().sort("createdAt", -1)
        result = []
        for post in posts:
            post['_id'] = str(post['_id'])
            post['user_id'] = str(post['user_id'])
            # Convierte ObjectIds en los likes y comments a strings si es necesario
            post['likes'] = [str(like) for like in post.get('likes', [])]
            for comment in post.get('comments', []):
                comment['comment_id'] = str(comment['comment_id'])
                comment['user_id'] = str(comment['user_id'])
            result.append(post)
        return jsonify(result), 200
    except Exception as e:
        print(f"Error en get_posts: {str(e)}")
        return jsonify({"msg": "Error interno del servidor"}), 500

@post_bp.route('/posts/<post_id>/like', methods=['POST'])
@jwt_required()
def like_post(post_id):
    try:
        current_user_id = ObjectId(get_jwt_identity())
        
        # Verificar que el post existe
        post = mongo.db.posts.find_one({"_id": ObjectId(post_id)})
        if not post:
            return jsonify({"msg": "Publicación no encontrada"}), 404
        
        # Añade el usuario al array de likes si no está, o lo quita si ya está
        if current_user_id in post.get('likes', []):
            mongo.db.posts.update_one(
                {"_id": ObjectId(post_id)},
                {"$pull": {"likes": current_user_id}}
            )
            return jsonify({"msg": "Like removido"}), 200
        else:
            mongo.db.posts.update_one(
                {"_id": ObjectId(post_id)},
                {"$addToSet": {"likes": current_user_id}}
            )
            return jsonify({"msg": "Like añadido"}), 200
            
    except Exception as e:
        print(f"Error en like_post: {str(e)}")
        return jsonify({"msg": "Error interno del servidor"}), 500

@post_bp.route('/posts/<post_id>/comment', methods=['POST'])
@jwt_required()
def comment_on_post(post_id):
    try:
        current_user_id = get_jwt_identity()
        user = mongo.db.users.find_one({"_id": ObjectId(current_user_id)})
        
        if not user:
            return jsonify({"msg": "Usuario no encontrado"}), 404
        
        data = request.get_json()
        comment_text = data.get('text') if data else None
        
        if not comment_text or not comment_text.strip():
            return jsonify({"msg": "El comentario no puede estar vacío"}), 400

        # Verificar que el post existe
        post = mongo.db.posts.find_one({"_id": ObjectId(post_id)})
        if not post:
            return jsonify({"msg": "Publicación no encontrada"}), 404

        comment = {
            "comment_id": ObjectId(),
            "user_id": ObjectId(current_user_id),
            "username": user['username'],
            "text": comment_text.strip(),
            "createdAt": datetime.datetime.utcnow()
        }
        
        mongo.db.posts.update_one(
            {"_id": ObjectId(post_id)},
            {"$push": {"comments": comment}}
        )

        return jsonify({"msg": "Comentario añadido"}), 201
        
    except Exception as e:
        print(f"Error en comment_on_post: {str(e)}")
        return jsonify({"msg": "Error interno del servidor"}), 500

@post_bp.route('/posts/<post_id>', methods=['PUT'])
@jwt_required()
def update_post(post_id):
    try:
        current_user_id = get_jwt_identity()
        
        # Verificar que el post existe y pertenece al usuario
        post = mongo.db.posts.find_one({"_id": ObjectId(post_id)})
        if not post:
            return jsonify({"msg": "Publicación no encontrada"}), 404
            
        if str(post['user_id']) != current_user_id:
            return jsonify({"msg": "No tienes permisos para editar esta publicación"}), 403
        
        # Obtener nueva descripción
        data = request.get_json()
        new_description = data.get('description', '').strip()
        
        if not new_description:
            return jsonify({"msg": "La descripción no puede estar vacía"}), 400
        
        # Actualizar la publicación
        mongo.db.posts.update_one(
            {"_id": ObjectId(post_id)},
            {"$set": {"description": new_description}}
        )
        
        return jsonify({"msg": "Publicación actualizada exitosamente"}), 200
        
    except Exception as e:
        print(f"Error actualizando post: {str(e)}")
        return jsonify({"msg": "Error al actualizar la publicación", "error": str(e)}), 500

@post_bp.route('/posts/<post_id>', methods=['DELETE'])
@jwt_required()
def delete_post(post_id):
    try:
        current_user_id = get_jwt_identity()
        
        # Verificar que el post existe y pertenece al usuario
        post = mongo.db.posts.find_one({"_id": ObjectId(post_id)})
        if not post:
            return jsonify({"msg": "Publicación no encontrada"}), 404
            
        if str(post['user_id']) != current_user_id:
            return jsonify({"msg": "No tienes permisos para eliminar esta publicación"}), 403
        
        # Eliminar la publicación
        mongo.db.posts.delete_one({"_id": ObjectId(post_id)})
        
        # Eliminar notificaciones relacionadas con este post
        mongo.db.notifications.delete_many({"related_post_id": ObjectId(post_id)})
        
        return jsonify({"msg": "Publicación eliminada exitosamente"}), 200
        
    except Exception as e:
        print(f"Error eliminando post: {str(e)}")
        return jsonify({"msg": "Error al eliminar la publicación", "error": str(e)}), 500

@post_bp.route('/notifications', methods=['GET'])
@jwt_required()
def get_notifications():
    try:
        current_user_id = get_jwt_identity()
        
        # Obtener notificaciones del usuario ordenadas por fecha
        notifications = mongo.db.notifications.find(
            {"user_id": ObjectId(current_user_id)}
        ).sort("createdAt", -1).limit(50)
        
        result = []
        for notification in notifications:
            notification['_id'] = str(notification['_id'])
            notification['user_id'] = str(notification['user_id'])
            if notification.get('related_post_id'):
                notification['related_post_id'] = str(notification['related_post_id'])
            if notification.get('from_user_id'):
                notification['from_user_id'] = str(notification['from_user_id'])
            result.append(notification)
        
        return jsonify(result), 200
        
    except Exception as e:
        print(f"Error obteniendo notificaciones: {str(e)}")
        return jsonify({"msg": "Error al obtener notificaciones", "error": str(e)}), 500

@post_bp.route('/notifications/<notification_id>/read', methods=['PUT'])
@jwt_required()
def mark_notification_read(notification_id):
    try:
        current_user_id = get_jwt_identity()
        
        # Marcar notificación como leída
        result = mongo.db.notifications.update_one(
            {
                "_id": ObjectId(notification_id),
                "user_id": ObjectId(current_user_id)
            },
            {"$set": {"read": True}}
        )
        
        if result.matched_count == 0:
            return jsonify({"msg": "Notificación no encontrada"}), 404
        
        return jsonify({"msg": "Notificación marcada como leída"}), 200
        
    except Exception as e:
        print(f"Error marcando notificación: {str(e)}")
        return jsonify({"msg": "Error al marcar notificación", "error": str(e)}), 500