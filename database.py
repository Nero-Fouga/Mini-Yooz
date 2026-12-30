import sqlite3
from datetime import datetime

NOM_BDD = "mini_yooz.db"

def initialiser_bdd():
    """Crée la table des factures si elle n'existe pas encore."""
    connexion = sqlite3.connect(NOM_BDD)
    curseur = connexion.cursor()
    curseur.execute("""
        CREATE TABLE IF NOT EXISTS historique_factures (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date_analyse TEXT NOT NULL,
            fournisseur TEXT NOT NULL,
            ht TEXT NOT NULL,
            tva TEXT NOT NULL,
            ttc TEXT NOT NULL,
            statut TEXT NOT NULL,
            detail TEXT NOT NULL
        )
    """)
    connexion.commit()
    connexion.close()

def enregistrer_facture(fournisseur, ht, tva, ttc, statut, detail):
    """Enregistre le résultat d'une facture analysée dans SQLite."""
    connexion = sqlite3.connect(NOM_BDD)
    curseur = connexion.cursor()
    date_maintenant = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    curseur.execute("""
        INSERT INTO historique_factures (date_analyse, fournisseur, ht, tva, ttc, statut, detail)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (date_maintenant, fournisseur, str(ht), str(tva), str(ttc), statut, detail))
    connexion.commit()
    connexion.close()

def recuperer_historique(limite=20):
    """Récupère les dernières factures analysées (les plus récentes en premier)."""
    connexion = sqlite3.connect(NOM_BDD)
    connexion.row_factory = sqlite3.Row  # Permet d'accéder aux colonnes par leur nom
    curseur = connexion.cursor()
    curseur.execute("""
        SELECT * FROM historique_factures
        ORDER BY id DESC
        LIMIT ?
    """, (limite,))
    lignes = [dict(ligne) for ligne in curseur.fetchall()]
    connexion.close()
    return lignes