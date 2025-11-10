from flask import Blueprint, request, jsonify
from .. import mongo
import bcrypt
from flask_jwt_extended import create_access_token
from bson.objectid import ObjectId
import datetime

auth_bp = Blueprint('auth_bp', __name__)

@auth_bp.route('/register', methods=['POST'])
def register():
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({"msg": "No se recibieron datos JSON"}), 400
        
        username = data.get('username')
        email = data.get('email')
        password = data.get('password')

        if not username or not email or not password:
            return jsonify({"msg": "Faltan campos requeridos"}), 400

        if mongo.db.users.find_one({"email": email}):
            return jsonify({"msg": "El correo electrónico ya está registrado"}), 409

        hashed_password = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())
        
        user_id = mongo.db.users.insert_one({
            "username": username,
            "email": email,
            "password": hashed_password,
            "profile_pic_url": "url_a_imagen_default.jpg",
            "createdAt": datetime.datetime.utcnow()
        }).inserted_id

        return jsonify({"msg": "Usuario registrado exitosamente", "user_id": str(user_id)}), 201
        
    except Exception as e:
        print(f"Error en register: {str(e)}")
        return jsonify({"msg": "Error interno del servidor"}), 500

@auth_bp.route('/login', methods=['POST'])
def login():
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({"msg": "No se recibieron datos JSON"}), 400
        
        email = data.get('email')
        password = data.get('password')

        if not email or not password:
            return jsonify({"msg": "Faltan campos requeridos"}), 400

        user = mongo.db.users.find_one({"email": email})

        if user and bcrypt.checkpw(password.encode('utf-8'), user['password']):
            access_token = create_access_token(identity=str(user['_id']))
            return jsonify(access_token=access_token, username=user['username']), 200
        else:
            return jsonify({"msg": "Credenciales incorrectas"}), 401
            
    except Exception as e:
        print(f"Error en login: {str(e)}")
        return jsonify({"msg": "Error interno del servidor"}), 500

