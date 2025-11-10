# Usa una imagen base de Python oficial y ligera
FROM python:3.9-slim

# Force rebuild - cambia este número para forzar reconstrucción
ARG CACHEBUST=1

# Establece el directorio de trabajo dentro del contenedor
WORKDIR /app

# Copia el archivo de dependencias
COPY requirements.txt requirements.txt

# Instala las dependencias
RUN pip install --no-cache-dir -r requirements.txt

# Copia el resto del código de la aplicación al contenedor
COPY . .

# Expone el puerto 8080 (Cloud Run usa este puerto por defecto)
EXPOSE 8080

# Configura variables de entorno para producción
ENV PORT=8080
ENV ENVIRONMENT=production

# El comando para ejecutar la aplicación cuando se inicie el contenedor
CMD ["python", "run.py"]