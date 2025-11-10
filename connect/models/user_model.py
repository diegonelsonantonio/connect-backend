# Este archivo es conceptual para definir la estructura del documento.
# MongoDB es schemaless, pero esto ayuda a mantener la consistencia.
# No contiene código ejecutable, es una guía.

"""
Estructura del documento de Usuario en la colección 'users':

{
  "_id": ObjectId(),
  "username": "string",
  "email": "string (único)",
  "password": "string (hash con bcrypt)",
  "profile_pic_url": "string (URL a una imagen por defecto)",
  "createdAt": "datetime"
}
"""

