import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY', 'classcheck_secure_production_secret_key_spring_2026_xyz')
    JWT_SECRET_KEY = os.environ.get('JWT_SECRET_KEY', 'classcheck_jwt_signing_key_secure_spring_2026_32bytes_minimum')
    JWT_ALGORITHM = 'HS256'
    JWT_EXPIRATION_HOURS = 24
    
    # Database
    DATABASE_PATH = BASE_DIR / 'instance' / 'classcheck.db'
    SQLALCHEMY_DATABASE_URI = f"sqlite:///{DATABASE_PATH.as_posix()}"
    
    # Uploads
    UPLOAD_FOLDER = BASE_DIR / 'uploads'
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16 MB max
    ALLOWED_EXTENSIONS = {'pdf', 'doc', 'docx', 'png', 'jpg', 'jpeg'}
    
    # Timezone
    TIMEZONE = 'Asia/Kolkata'
