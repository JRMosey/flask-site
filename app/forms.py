from flask_wtf import FlaskForm
from wtforms import (
    StringField,
    PasswordField,
    SubmitField,
    SelectField,
    TextAreaField,
    FloatField,
    DateField,
)
from wtforms.validators import DataRequired
from wtforms import IntegerField
from wtforms.validators import NumberRange
from flask_wtf.file import FileField, FileAllowed


class LoginForm(FlaskForm):
    username = StringField('Nom d�?Tutilisateur', validators=[DataRequired()])
    password = PasswordField('Mot de passe', validators=[DataRequired()])
    submit = SubmitField('Se connecter')


class FinanceForm(FlaskForm):
    # Conserver les libellés/valeurs existants pour cohérence avec les données
    type = SelectField('Type', choices=[('entrǸe', 'EntrǸe'), ('sortie', 'Sortie')], validators=[DataRequired()])
    categorie = SelectField('CatǸgorie', choices=[
        ('dime', 'Dǩme'),
        ('offrande_ordinaire', 'Offrande ordinaire'),
        ('offrande_prophete', 'Offrande du proph��te'),
        ('action_grace', 'Action de grǽce'),
        ('action_grace_speciale', 'Action de grǽce spǸciale'),
        ('contribution', 'Contribution ACC'),
        ('offrande_speciale', 'Offrande spǸciale'),
        ('autre', 'Autres')
    ], validators=[DataRequired()])
    montant = FloatField('Montant', validators=[DataRequired()])
    description = TextAreaField('Description', validators=[DataRequired()])
    # Date facultative (par défaut aujourd'hui côté route si vide)
    date = DateField('Date', format='%Y-%m-%d')
    submit = SubmitField('Enregistrer')


class ActiviteForm(FlaskForm):
    nom = StringField('Nom', validators=[DataRequired()])
    date = DateField('Date', format='%Y-%m-%d', validators=[DataRequired()])
    responsable = StringField('Responsable', validators=[DataRequired()])
    budget = FloatField('Budget', validators=[DataRequired()])
    avancement = IntegerField('Avancement (%)', validators=[NumberRange(min=0, max=100)])
    image = FileField('Affiche (JPG/PNG/GIF/WEBP)', validators=[FileAllowed(['jpg','jpeg','png','gif','webp'], 'Formats acceptés: JPG, PNG, GIF, WEBP')])
    commentaires = TextAreaField('Commentaires')
    submit = SubmitField('Enregistrer')
