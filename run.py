from connect import create_app
import os
from dotenv import load_dotenv

# Carga las variables de entorno desde el archivo .env
# En Cloud Run esto es opcional porque usas Secret Manager
load_dotenv()

app = create_app()

if __name__ == '__main__':
    # Lee el puerto desde las variables de entorno
    # Cloud Run establece PORT=8080 automáticamente
    port = int(os.environ.get('PORT', 5000))
    
    # Determina si estamos en producción o desarrollo
    is_production = os.environ.get('ENVIRONMENT', 'development') == 'production'
    
    # Ejecuta la aplicación
    # debug=False en producción para mejor rendimiento y seguridad
    app.run(
        host='0.0.0.0', 
        port=port, 
        debug=not is_production
    )