from flask import render_template, redirect, render_template_string, request, url_for, flash, session
from app import app, db
from app.forms import LoginForm, FinanceForm, ActiviteForm
from datetime import datetime
from app.models import Membre, Finance, Activite
from collections import defaultdict
from werkzeug.utils import secure_filename
import os, uuid
import csv
from io import StringIO


@app.route('/')
def home():
    return redirect(url_for('login'))


# page de connexion
@app.route('/login', methods=['GET', 'POST'])
def login():
    form = LoginForm()
    error = None

    if form.validate_on_submit():
        if form.username.data == "admin" and form.password.data == "shammah2025":
            session['user'] = form.username.data
            return redirect(url_for('dashboard'))
        else:
            error = "Nom d'utilisateur ou mot de passe incorrect."
    return render_template('login.html', form=form, error=error)


@app.route('/dashboard')
def dashboard():
    if 'user' not in session:
        return redirect(url_for('login'))

    # Indicateurs
    membres_count = Membre.query.count()
    finances = Finance.query.all()
    total_entrees = sum(f.montant for f in finances if (f.type or '').lower().startswith('entr'))
    total_sorties = sum(f.montant for f in finances if (f.type or '').lower() == 'sortie')
    solde_total = total_entrees - total_sorties

    # Mois courant
    today = datetime.now().date()
    start_month = today.replace(day=1)
    month_rows = Finance.query.filter(Finance.date >= start_month, Finance.date <= today).all()
    mois_entrees = sum(f.montant for f in month_rows if (f.type or '').lower().startswith('entr'))
    mois_sorties = sum(f.montant for f in month_rows if (f.type or '').lower() == 'sortie')

    # Activités
    activites_count = Activite.query.count()
    try:
        avg_avancement = round(sum((a.avancement or 0) for a in Activite.query.all()) / max(activites_count, 1), 1)
    except Exception:
        avg_avancement = 0

    # Mini‑graphiques: 6 derniers mois
    from collections import defaultdict
    monthly = defaultdict(lambda: {'E': 0.0, 'S': 0.0})
    for f in finances:
        if not f.date:
            continue
        ym = (f.date.year, f.date.month)
        if (f.type or '').lower().startswith('entr'):
            monthly[ym]['E'] += float(f.montant or 0)
        elif (f.type or '').lower() == 'sortie':
            monthly[ym]['S'] += float(f.montant or 0)

    # build last 6 months list
    labels = []
    serie_e = []
    serie_s = []
    mnames = ['', 'Jan', 'Fev', 'Mar', 'Avr', 'Mai', 'Juin', 'Juil', 'Aout', 'Sep', 'Oct', 'Nov', 'Dec']
    y, m = today.year, today.month
    last6 = []
    for _ in range(6):
        last6.append((y, m))
        m -= 1
        if m == 0:
            m = 12
            y -= 1
    last6 = list(reversed(last6))
    for (yy, mm) in last6:
        labels.append(f"{mnames[mm]} {str(yy)[2:]}")
        d = monthly.get((yy, mm), {'E': 0.0, 'S': 0.0})
        serie_e.append(d['E'])
        serie_s.append(d['S'])

    return render_template(
        'dashboard.html',
        membres_count=membres_count,
        activites_count=activites_count,
        solde_total=solde_total,
        mois_entrees=mois_entrees,
        mois_sorties=mois_sorties,
        avg_avancement=avg_avancement,
        d_labels=labels,
        d_entrees=serie_e,
        d_sorties=serie_s,
    )


@app.route('/logout')
def logout():
    session.pop('user', None)
    return redirect(url_for('login'))


@app.route('/membres')
def membres():
    if 'user' not in session:
        return redirect(url_for('login'))

    q = (request.args.get('q') or '').strip()
    try:
        page = max(int(request.args.get('page', 1)), 1)
    except ValueError:
        page = 1
    try:
        per_page = max(min(int(request.args.get('per_page', 10)), 50), 1)
    except ValueError:
        per_page = 10

    query = Membre.query
    if q:
        like = f"%{q}%"
        query = query.filter(
            (Membre.nom.ilike(like)) |
            (Membre.prenom.ilike(like)) |
            (Membre.adresse.ilike(like)) |
            (Membre.role.ilike(like))
        )

    total = query.count()
    items = (
        query.order_by(Membre.id.desc())
        .offset((page - 1) * per_page)
        .limit(per_page)
        .all()
    )
    pages = (total + per_page - 1) // per_page

    return render_template(
        'membres.html',
        members=items,
        pagination={
            'page': page, 'per_page': per_page, 'total': total, 'pages': pages,
            'q': q,
        },
    )


@app.route('/add_member', methods=['GET', 'POST'])
def add_member():
    if request.method == 'POST':
        print(request.form)

        required_fields = ['nom', 'prenom', 'date_naissance', 'adresse', 'date_adhesion']
        if not all(field in request.form for field in required_fields):
            flash("Tous les champs sont requis !", "danger")
            return redirect(url_for('add_member'))

        nom = request.form['nom']
        prenom = request.form['prenom']
        date_naissance = datetime.strptime(request.form['date_naissance'], '%Y-%m-%d')
        adresse = request.form['adresse']
        date_adhesion = datetime.strptime(request.form['date_adhesion'], '%Y-%m-%d')
        role = request.form.get('role', '')
        commentaires = request.form.get('commentaires', '')

        new_member = Membre(
            nom=nom,
            prenom=prenom,
            date_naissance=date_naissance,
            adresse=adresse,
            date_adhesion=date_adhesion,
            role=role,
            commentaires=commentaires,
        )

        db.session.add(new_member)
        db.session.commit()

        flash('Membre ajouté avec succès !', 'success')
        return redirect(url_for('membres'))

    return render_template('add_member.html')


# Supprimer un membre
@app.route('/delete_member/<int:id>')
def delete_member(id):
    member = Membre.query.get(id)
    if member:
        db.session.delete(member)
        db.session.commit()
        flash('Membre supprimé avec succès !', 'danger')

    return redirect(url_for('membres'))


@app.route("/activites")
def activites():
    if "user" not in session:
        return redirect(url_for("login"))

    # Filtres
    q = request.args.get('q', '').strip()
    responsable = request.args.get('responsable', '').strip()
    date_debut_str = request.args.get('date_debut', '').strip()
    date_fin_str = request.args.get('date_fin', '').strip()
    av_min_str = request.args.get('av_min', '').strip()
    av_max_str = request.args.get('av_max', '').strip()
    try:
        page = max(int(request.args.get('page', 1)), 1)
    except ValueError:
        page = 1
    try:
        per_page = max(min(int(request.args.get('per_page', 10)), 50), 1)
    except ValueError:
        per_page = 10

    query = Activite.query
    if q:
        like = f"%{q}%"
        query = query.filter((Activite.nom.ilike(like)) | (Activite.responsable.ilike(like)))
    if responsable:
        query = query.filter(Activite.responsable.ilike(f"%{responsable}%"))
    if date_debut_str:
        try:
            dd = datetime.strptime(date_debut_str, '%Y-%m-%d').date()
            query = query.filter(Activite.date >= dd)
        except ValueError:
            flash('Date début invalide', 'warning')
    if date_fin_str:
        try:
            df = datetime.strptime(date_fin_str, '%Y-%m-%d').date()
            query = query.filter(Activite.date <= df)
        except ValueError:
            flash('Date fin invalide', 'warning')
    try:
        if av_min_str != '':
            query = query.filter(Activite.avancement >= int(av_min_str))
        if av_max_str != '':
            query = query.filter(Activite.avancement <= int(av_max_str))
    except ValueError:
        flash('Avancement min/max invalide', 'warning')

    total = query.count()
    activites_liste = (
        query.order_by(Activite.date.desc())
        .offset((page - 1) * per_page)
        .limit(per_page)
        .all()
    )
    budget_total = sum(a.budget or 0 for a in activites_liste)
    pages = (total + per_page - 1) // per_page

    return render_template(
        'activites.html',
        activites=activites_liste,
        budget_total=budget_total,
        filtre={
            'q': q,
            'responsable': responsable,
            'date_debut': date_debut_str,
            'date_fin': date_fin_str,
            'av_min': av_min_str,
            'av_max': av_max_str,
        },
        pagination={ 'page': page, 'per_page': per_page, 'total': total, 'pages': pages },
    )


@app.route('/activites/add', methods=['GET', 'POST'])
def ajouter_activite():
    if 'user' not in session:
        return redirect(url_for('login'))

    form = ActiviteForm()
    if form.validate_on_submit():
        image_rel = None
        if form.image.data:
            upload_dir = app.config.get('UPLOAD_FOLDER')
            os.makedirs(upload_dir, exist_ok=True)
            fname = secure_filename(form.image.data.filename)
            if fname:
                unique = uuid.uuid4().hex[:8]
                base, ext = os.path.splitext(fname)
                final_name = f"{base}-{unique}{ext}"
                abs_path = os.path.join(upload_dir, final_name)
                form.image.data.save(abs_path)
                # stocke chemin relatif à static
                image_rel = os.path.join('uploads', 'activites', final_name).replace('\\','/')
                # Optionnel: redimensionner si Pillow dispo
                try:
                    from PIL import Image
                    with Image.open(abs_path) as im:
                        im.thumbnail((1600, 1600))
                        im.save(abs_path)
                except Exception:
                    pass

        a = Activite(
            nom=form.nom.data,
            date=form.date.data,
            responsable=form.responsable.data,
            budget=form.budget.data,
            avancement=form.avancement.data or 0,
            image_path=image_rel,
            commentaires=form.commentaires.data,
        )
        db.session.add(a)
        db.session.commit()
        flash('Activité ajoutée', 'success')
        return redirect(url_for('activites'))
    return render_template('ajouter_activite.html', form=form)


@app.route('/activites/<int:id>/edit', methods=['GET', 'POST'])
def editer_activite(id):
    if 'user' not in session:
        return redirect(url_for('login'))
    a = Activite.query.get_or_404(id)
    form = ActiviteForm(obj=a)
    if form.validate_on_submit():
        a.nom = form.nom.data
        a.date = form.date.data
        a.responsable = form.responsable.data
        a.budget = form.budget.data
        a.avancement = form.avancement.data or 0
        a.commentaires = form.commentaires.data
        # Upload nouveau fichier si fourni
        if form.image.data:
            upload_dir = app.config.get('UPLOAD_FOLDER')
            os.makedirs(upload_dir, exist_ok=True)
            fname = secure_filename(form.image.data.filename)
            if fname:
                unique = uuid.uuid4().hex[:8]
                base, ext = os.path.splitext(fname)
                final_name = f"{base}-{unique}{ext}"
                abs_path = os.path.join(upload_dir, final_name)
                form.image.data.save(abs_path)
                # supprimer l'ancien fichier si local
                if a.image_path:
                    old_abs = os.path.join(app.root_path, 'static', a.image_path)
                    try:
                        if os.path.exists(old_abs):
                            os.remove(old_abs)
                    except Exception:
                        pass
                # Optionnel: redimensionner si Pillow dispo
                try:
                    from PIL import Image
                    with Image.open(abs_path) as im:
                        im.thumbnail((1600, 1600))
                        im.save(abs_path)
                except Exception:
                    pass
                a.image_path = os.path.join('uploads', 'activites', final_name).replace('\\','/')
        db.session.commit()
        flash('Activité mise à jour', 'success')
        return redirect(url_for('activites'))
    return render_template('editer_activite.html', form=form, activite=a)


@app.route('/activites/<int:id>/delete', methods=['POST', 'GET'])
def supprimer_activite(id):
    if 'user' not in session:
        return redirect(url_for('login'))
    a = Activite.query.get_or_404(id)
    # Effacer le fichier associé si présent
    if a.image_path:
        try:
            abs_path = os.path.join(app.root_path, 'static', a.image_path)
            if os.path.exists(abs_path):
                os.remove(abs_path)
        except Exception:
            pass
    db.session.delete(a)
    db.session.commit()
    flash('Activité supprimée', 'success')
    return redirect(url_for('activites'))


@app.route('/ajouter_finance', methods=['GET', 'POST'])
def ajouter_finance():
    if 'user' not in session:
        return redirect(url_for('login'))

    form = FinanceForm()
    if form.validate_on_submit():
        nouvelle_entree = Finance(
            type=form.type.data,
            categorie=form.categorie.data,
            montant=form.montant.data,
            description=form.description.data,
            date=(form.date.data or datetime.now().date()),
        )
        db.session.add(nouvelle_entree)
        db.session.commit()
        flash("Finance enregistrée avec succès !", "success")
        return redirect(url_for('finances'))

    return render_template('ajouter_finance.html', form=form)


@app.route("/finances")
def finances():
    if "user" not in session:
        return redirect(url_for("login"))

    # Filtres (GET)
    type_filtre = request.args.get('type') or ''
    categorie_filtre = request.args.get('categorie') or ''
    date_debut_str = request.args.get('date_debut') or ''
    date_fin_str = request.args.get('date_fin') or ''

    query = Finance.query
    if type_filtre:
        query = query.filter(Finance.type == type_filtre)
    if categorie_filtre:
        query = query.filter(Finance.categorie == categorie_filtre)
    if date_debut_str:
        try:
            date_debut = datetime.strptime(date_debut_str, '%Y-%m-%d').date()
            query = query.filter(Finance.date >= date_debut)
        except ValueError:
            flash("Date de début invalide", "warning")
    if date_fin_str:
        try:
            date_fin = datetime.strptime(date_fin_str, '%Y-%m-%d').date()
            query = query.filter(Finance.date <= date_fin)
        except ValueError:
            flash("Date de fin invalide", "warning")

    finances_liste = query.order_by(Finance.date.desc()).all()

    total_entrees = sum(f.montant for f in finances_liste if (f.type or '').lower().startswith('entr'))
    total_sorties = sum(f.montant for f in finances_liste if (f.type or '').lower() == 'sortie')
    solde = total_entrees - total_sorties

    # Agrégation mensuelle sur le jeu filtré
    monthly = defaultdict(lambda: {'entrees': 0.0, 'sorties': 0.0})
    for f in finances_liste:
        if not f.date:
            continue
        ym = (f.date.year, f.date.month)
        if (f.type or '').lower().startswith('entr'):
            monthly[ym]['entrees'] += float(f.montant or 0)
        elif (f.type or '').lower() == 'sortie':
            monthly[ym]['sorties'] += float(f.montant or 0)

    months_sorted = sorted(monthly.keys())
    mois = ['', 'Jan', 'Fev', 'Mar', 'Avr', 'Mai', 'Juin', 'Juil', 'Aout', 'Sep', 'Oct', 'Nov', 'Dec']
    chart_labels = [f"{mois[m]} {y}" for (y, m) in months_sorted]
    chart_entrees = [monthly[(y, m)]['entrees'] for (y, m) in months_sorted]
    chart_sorties = [monthly[(y, m)]['sorties'] for (y, m) in months_sorted]
    chart_soldes = [e - s for e, s in zip(chart_entrees, chart_sorties)]
    cumul = 0.0
    chart_cumul = []
    for s in chart_soldes:
        cumul += s
        chart_cumul.append(cumul)

    return render_template(
        "finances.html",
        finances=finances_liste,
        total_entrees=total_entrees,
        total_sorties=total_sorties,
        solde=solde,
        chart_labels=chart_labels,
        chart_entrees=chart_entrees,
        chart_sorties=chart_sorties,
        chart_cumul=chart_cumul,
        filtre={
            'type': type_filtre,
            'categorie': categorie_filtre,
            'date_debut': date_debut_str,
            'date_fin': date_fin_str,
        },
    )


@app.route('/finances/export')
def export_finances():
    if "user" not in session:
        return redirect(url_for("login"))

    # mêmes filtres que la vue principale
    type_filtre = request.args.get('type') or ''
    categorie_filtre = request.args.get('categorie') or ''
    date_debut_str = request.args.get('date_debut') or ''
    date_fin_str = request.args.get('date_fin') or ''

    query = Finance.query
    if type_filtre:
        query = query.filter(Finance.type == type_filtre)
    if categorie_filtre:
        query = query.filter(Finance.categorie == categorie_filtre)
    if date_debut_str:
        try:
            date_debut = datetime.strptime(date_debut_str, '%Y-%m-%d').date()
            query = query.filter(Finance.date >= date_debut)
        except ValueError:
            pass
    if date_fin_str:
        try:
            date_fin = datetime.strptime(date_fin_str, '%Y-%m-%d').date()
            query = query.filter(Finance.date <= date_fin)
        except ValueError:
            pass

    rows = query.order_by(Finance.date.asc()).all()

    # Générer CSV en mémoire
    si = StringIO()
    writer = csv.writer(si)
    writer.writerow(["Date", "Type", "Categorie", "Montant", "Description"]) 
    for f in rows:
        writer.writerow([
            f.date.strftime('%Y-%m-%d') if f.date else '',
            f.type or '',
            f.categorie or '',
            f.montant,
            f.description or '',
        ])

    output = si.getvalue()
    filename = "finances_export.csv"
    return app.response_class(
        output,
        mimetype='text/csv; charset=utf-8',
        headers={'Content-Disposition': f'attachment; filename={filename}'}
    )


@app.route('/finances/rapport')
def rapport_finances():
    if "user" not in session:
        return redirect(url_for("login"))

    type_filtre = request.args.get('type') or ''
    categorie_filtre = request.args.get('categorie') or ''
    date_debut_str = request.args.get('date_debut') or ''
    date_fin_str = request.args.get('date_fin') or ''

    query = Finance.query
    if type_filtre:
        query = query.filter(Finance.type == type_filtre)
    if categorie_filtre:
        query = query.filter(Finance.categorie == categorie_filtre)
    periode_txt = 'Toutes les dates'
    if date_debut_str:
        try:
            dd = datetime.strptime(date_debut_str, '%Y-%m-%d').date()
            query = query.filter(Finance.date >= dd)
            periode_txt = f"du {dd.strftime('%d/%m/%Y')}"
        except ValueError:
            pass
    if date_fin_str:
        try:
            df = datetime.strptime(date_fin_str, '%Y-%m-%d').date()
            query = query.filter(Finance.date <= df)
            periode_txt = (periode_txt + f" au {df.strftime('%d/%m/%Y')}") if periode_txt != 'Toutes les dates' else f"jusqu'au {df.strftime('%d/%m/%Y')}"
        except ValueError:
            pass

    rows = query.order_by(Finance.date.asc()).all()
    total_entrees = sum(f.montant for f in rows if (f.type or '').lower().startswith('entr'))
    total_sorties = sum(f.montant for f in rows if (f.type or '').lower() == 'sortie')
    solde = total_entrees - total_sorties

    return render_template(
        'finances_rapport.html',
        rows=rows,
        periode=periode_txt,
        total_entrees=total_entrees,
        total_sorties=total_sorties,
        solde=solde,
        filtre={
            'type': type_filtre,
            'categorie': categorie_filtre,
            'date_debut': date_debut_str,
            'date_fin': date_fin_str,
        }
    )


@app.route('/finances/<int:id>/edit', methods=['GET', 'POST'])
def editer_finance(id):
    if 'user' not in session:
        return redirect(url_for('login'))

    entree = Finance.query.get_or_404(id)
    form = FinanceForm(obj=entree)
    if request.method == 'GET' and entree.date and not form.date.data:
        form.date.data = entree.date

    if form.validate_on_submit():
        entree.type = form.type.data
        entree.categorie = form.categorie.data
        entree.montant = form.montant.data
        entree.description = form.description.data
        entree.date = form.date.data or entree.date
        db.session.commit()
        flash('Transaction mise à jour', 'success')
        return redirect(url_for('finances'))

    return render_template('editer_finance.html', form=form, entree=entree)


@app.route('/finances/<int:id>/delete', methods=['POST', 'GET'])
def supprimer_finance(id):
    if 'user' not in session:
        return redirect(url_for('login'))

    entree = Finance.query.get_or_404(id)
    db.session.delete(entree)
    db.session.commit()
    flash('Transaction supprimée', 'success')
    return redirect(url_for('finances'))
