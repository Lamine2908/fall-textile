# Fall Textile — Application de Gestion de Boutique

Application web complète Django pour la gestion d'une boutique de tissu.

## 🚀 Installation rapide

```bash
# 1. Cloner le repo
git clone https://github.com/votre-username/fall-textile.git
cd fall-textile

# 2. Environnement virtuel
python -m venv venv
source venv/bin/activate        # Linux/macOS
venv\Scripts\activate           # Windows

# 3. Dépendances
pip install -r requirements.txt

# 4. Migrations (IMPORTANT — à faire obligatoirement)
python manage.py migrate

# 5. Données de démonstration
python manage.py seed_data

# 6. Lancer
python manage.py runserver
# → http://127.0.0.1:8000
```

## 👤 Comptes de démonstration

| Utilisateur | Mot de passe | Rôle       | Accès                              |
|-------------|-------------|------------|-------------------------------------|
| `admin`     | `admin123`  | Admin      | Tout — paramètres, exports, admin  |
| `dg`        | `dg123`     | DG/Président | Stats, exports, lecture complète  |
| `vendeur1`  | `vendeur123`| Vendeur    | Ventes, stocks, prêts, tâches      |
| `vendeur2`  | `vendeur123`| Vendeur    | Ventes, stocks, prêts, tâches      |

## 📦 Modules

| Module       | URL             | Description                                 |
|-------------|----------------|----------------------------------------------|
| Dashboard   | `/`             | KPIs, graphiques CA + bénéfices, Chart.js   |
| Ventes      | `/ventes/`      | Caisse rapide, remise, facture PDF           |
| Stocks      | `/produits/`    | Prix achat/vente/bénéfice, alertes stock     |
| Achats      | `/achats/`      | Factures fournisseurs, MàJ stock auto        |
| Prêts       | `/prets/`       | Sorties temp., retards, → conversion vente   |
| Clients     | `/clients/`     | Répertoire avec historique                   |
| Fournisseurs| `/fournisseurs/`| Répertoire fournisseurs                      |
| Messagerie  | `/messages/`    | Messages internes + email externe SMTP       |
| Tâches      | `/taches/`      | Gestion des tâches par rôle                  |
| Paramètres  | `/parametres/`  | Thème, devise, date, email SMTP              |
| Admin       | `/admin/`       | Interface Django admin                       |

## 🎨 Fonctionnalités

- **4 thèmes** : Or & Sombre, Bleu, Vert, Violet
- **3 rôles** : Admin (tout), DG (lecture + stats), Vendeur (opérationnel)
- **Prix achat + vente + bénéfice/marge** sur chaque produit
- **Export Excel professionnel** (XlsxWriter) avec couleurs et totaux :
  - Stocks avec valeur achat/vente/bénéfice potentiel
  - Ventes avec bénéfice par vente
  - Achats fournisseurs
  - Rapport bénéfices multi-onglets (résumé, par produit, par vendeur)
- **Factures PDF** avec logo et infos boutique (ReportLab)
- **Messagerie** interne + envoi d'emails via SMTP configurable
- **Tâches** assignables avec priorité et statut
- **Calendriers** via `type="date"` HTML5 natifs

## 🛠️ Stack technique

- **Django 4.2** + SQLite
- **XlsxWriter** — exports Excel professionnels
- **ReportLab** — génération PDF
- **Chart.js** (CDN) — graphiques dashboard
- **DM Sans + DM Serif Display** (Google Fonts)

## 📁 Structure

```
fall-textile/
├── manage.py
├── requirements.txt
├── .gitignore
├── fall_textile/          # Configuration Django
│   ├── settings.py
│   └── urls.py
└── boutique/              # App principale
    ├── models.py          # Tous les modèles
    ├── views.py           # Toutes les vues + API
    ├── views_auth.py      # Login / Logout
    ├── decorators.py      # Contrôle d'accès par rôle
    ├── context_processors.py
    ├── migrations/
    │   └── 0001_initial.py  # Migration incluse
    ├── management/commands/seed_data.py
    └── templates/boutique/  # 20+ templates HTML
```
