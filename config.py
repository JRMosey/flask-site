import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

class Config:
    SECRET_KEY = 'shammah2025'  # Clé secrète pour les sessions Flask
    SQLALCHEMY_DATABASE_URI = f'sqlite:///{os.path.join(BASE_DIR, "myshammah.db")}'  # Base de données SQLite
    SQLALCHEMY_TRACK_MODIFICATIONS = False  # Désactiver les notifications de modification SQLAlchemy
    # Dossier d'upload pour les affiches d'activités (sous static)
    UPLOAD_FOLDER = os.path.join(BASE_DIR, 'app', 'static', 'uploads', 'activites')
    MAX_CONTENT_LENGTH = 8 * 1024 * 1024  # 8 Mo
