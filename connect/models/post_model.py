# Este archivo es conceptual para definir la estructura del documento.
# No contiene código ejecutable, es una guía.

"""
Estructura del documento de Post en la colección 'posts':

{
  "_id": ObjectId(),
  "user_id": ObjectId(),      // Referencia al _id del usuario que lo creó
  "username": "string",         // Se duplica para un acceso más rápido
  "image_url": "string",      // URL pública de la imagen en GCS
  "description": "string",
  "createdAt": "datetime",
  "likes": [ObjectId(), ...], // Array con los user_id de quienes dieron like
  "comments": [
    {
      "comment_id": ObjectId(),
      "user_id": ObjectId(),
      "username": "string",
      "text": "string",
      "createdAt": "datetime"
    },
    ...
  ]
}
"""

