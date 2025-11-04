from app import db

class Membre(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    prenom = db.Column(db.String(50), nullable=False)  # Changement de first_name → prenom
    nom = db.Column(db.String(50), nullable=False)  # Changement de last_name → nom
    date_naissance = db.Column(db.Date, nullable=False)  # Changement de birth_date → date_naissance
    date_adhesion = db.Column(db.Date, nullable=False)  # Changement de join_date → date_adhesion
    adresse = db.Column(db.String(200), nullable=False)  # Changement de address → adresse
    employe = db.Column(db.Boolean, default=False)  # Pas de changement ici
    role= db.Column(db.String(50),nullable=True)
    commentaires= db.Column(db.Text, nullable=True)

class Finance(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    type = db.Column(db.String(20), nullable=False)  # entrée ou sortie
    categorie = db.Column(db.String(100), nullable=False)  # dîme, offrande
    montant = db.Column(db.Float, nullable=False)
    description = db.Column(db.String(200), nullable=False)
    date = db.Column(db.Date, nullable=False)

class Activite(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nom = db.Column(db.String(100), nullable=False)
    date = db.Column(db.Date, nullable=False)
    responsable = db.Column(db.String(100), nullable=False)
    budget = db.Column(db.Float, nullable=False)
    avancement = db.Column(db.Integer, nullable=False, default=0)  # 0-100
    image_path = db.Column(db.String(255), nullable=True)  # chemin relatif sous static/
    commentaires = db.Column(db.Text, nullable=True)
