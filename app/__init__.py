from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from config import Config
from flask_migrate import Migrate
# Initialisation de l'application Flask
app = Flask(__name__)
app.config.from_object(Config)  # Charger la configuration depuis config.py

# Initialisation de SQLAlchemy
db = SQLAlchemy(app)
migrate = Migrate(app,db) #initialisation de FLask migrate 
# Importer les routes après avoir défini l'application pour éviter les erreurs de circular import
from app import routes, models  
