# Compta-Ntalu — Contrôle automatique de factures

Application web développée en **Python (Flask)** permettant de vérifier automatiquement des factures fournisseurs au format JSON, de détecter les écarts de calcul TTC et de conserver un historique persistant.

## Fonctionnalités
- **Vérification automatique** : Import de fichiers `factures.json` et détection des anomalies de calcul.
- **Historique persistant** : Sauvegarde de chaque analyse dans une base de données locale **SQLite**.
- **Tableau de bord** : Affichage des statistiques globales (total analysé, factures valides, alertes, taux de conformité).
- **Export CSV** : Téléchargement de l'historique complet compatible avec Microsoft Excel.
- **Gestion de l'historique** : Bouton de réinitialisation avec confirmation.

## Technologies utilisées
- Python 3.12+
- Flask (contrôleur web) & Jinja2 (templates HTML)
- SQLite3 (base de données)
- Git & GitHub (versioning)

## Lancer le projet en local
```bash
pip install flask
python app.py