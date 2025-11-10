# Este archivo está listo para cuando necesites decoradores personalizados.
# Por ahora, @jwt_required() de Flask-JWT-Extended es suficiente.

# Ejemplo de cómo podría ser un decorador personalizado:
"""
from functools import wraps
from flask import jsonify
from flask_jwt_extended import get_jwt_identity
from .. import mongo
from bson.objectid import ObjectId

def admin_required():
    def wrapper(fn):
        @wraps(fn)
        def decorator(*args, **kwargs):
            current_user_id = get_jwt_identity()
            user = mongo.db.users.find_one({"_id": ObjectId(current_user_id)})
            if user and user.get('role') == 'admin':
                return fn(*args, **kwargs)
            else:
                return jsonify(msg="¡Se requieren permisos de administrador!"), 403
        return decorator
    return wrapper
"""

