from app import db, app  # Importer l'application Flask et SQLAlchemy
from sqlalchemy import inspect

try:
    with app.app_context():  # Active le contexte de l'application Flask
        inspector = inspect(db.engine)
        tables = inspector.get_table_names()

        if not tables:
            print("⚠️ Aucune table trouvée dans la base de données. Vérifie si elle existe et si elle est bien migrée.")

        print("📌 Tables présentes :", tables)

        for table in tables:
            columns = inspector.get_columns(table)
            print(f"\n🔍 Structure de la table '{table}':")
            for column in columns:
                print(f" - {column['name']} ({column['type']})")

except Exception as e:
    print(f"❌ Erreur lors de l'inspection de la base de données : {e}")
