import sqlite3
from datetime import datetime

NOM_BDD = "mini_yooz.db"


def initialiser_bdd():
    """Crée les tables societes et historique_factures et assure la migration."""
    connexion = sqlite3.connect(NOM_BDD)
    curseur = connexion.cursor()

    # 1. Table des sociétés
    curseur.execute("""
        CREATE TABLE IF NOT EXISTS societes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nom TEXT NOT NULL UNIQUE
        )
    """)

    # Crée une société par défaut si la table est vide
    curseur.execute("INSERT OR IGNORE INTO societes (id, nom) VALUES (1, 'Société par défaut')")

    # 2. Table des factures
    curseur.execute("""
        CREATE TABLE IF NOT EXISTS historique_factures (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date_analyse TEXT NOT NULL,
            fournisseur TEXT NOT NULL,
            ht TEXT NOT NULL,
            tva TEXT NOT NULL,
            ttc TEXT NOT NULL,
            statut TEXT NOT NULL,
            detail TEXT NOT NULL,
            societe_id INTEGER DEFAULT 1
        )
    """)

    # 3. Migration douce : ajoute societe_id si la table existait déjà sans cette colonne
    curseur.execute("PRAGMA table_info(historique_factures)")
    colonnes = [col[1] for col in curseur.fetchall()]
    if "societe_id" not in colonnes:
        curseur.execute("ALTER TABLE historique_factures ADD COLUMN societe_id INTEGER DEFAULT 1")

    connexion.commit()
    connexion.close()


def recuperer_societes():
    """Retourne la liste de toutes les sociétés."""
    connexion = sqlite3.connect(NOM_BDD)
    connexion.row_factory = sqlite3.Row
    curseur = connexion.cursor()
    curseur.execute("SELECT id, nom FROM societes ORDER BY id ASC")
    societes = [dict(ligne) for ligne in curseur.fetchall()]
    connexion.close()
    return societes


def ajouter_societe(nom):
    """Ajoute une nouvelle société et retourne son id."""
    nom_propre = nom.strip()
    if not nom_propre:
        return None
    connexion = sqlite3.connect(NOM_BDD)
    curseur = connexion.cursor()
    curseur.execute("INSERT OR IGNORE INTO societes (nom) VALUES (?)", (nom_propre,))
    connexion.commit()
    curseur.execute("SELECT id FROM societes WHERE nom = ?", (nom_propre,))
    ligne = curseur.fetchone()
    connexion.close()
    return ligne[0] if ligne else None


def enregistrer_facture(fournisseur, ht, tva, ttc, statut, detail, societe_id=1):
    """Enregistre le résultat d'une facture analysée dans SQLite."""
    connexion = sqlite3.connect(NOM_BDD)
    curseur = connexion.cursor()
    date_maintenant = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    curseur.execute("""
        INSERT INTO historique_factures (date_analyse, fournisseur, ht, tva, ttc, statut, detail, societe_id)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (date_maintenant, fournisseur, str(ht), str(tva), str(ttc), statut, detail, societe_id or 1))
    connexion.commit()
    connexion.close()


def recuperer_historique(limite=20, societe_id=None):
    """Récupère les dernières factures analysées (filtrées par société si précisé)."""
    connexion = sqlite3.connect(NOM_BDD)
    connexion.row_factory = sqlite3.Row
    curseur = connexion.cursor()
    if societe_id:
        curseur.execute("""
            SELECT * FROM historique_factures
            WHERE societe_id = ?
            ORDER BY id DESC
            LIMIT ?
        """, (societe_id, limite))
    else:
        curseur.execute("""
            SELECT * FROM historique_factures
            ORDER BY id DESC
            LIMIT ?
        """, (limite,))
    lignes = [dict(ligne) for ligne in curseur.fetchall()]
    connexion.close()
    return lignes


def obtenir_statistiques(societe_id=None):
    """Calcule les statistiques globales ou pour une société donnée."""
    connexion = sqlite3.connect(NOM_BDD)
    curseur = connexion.cursor()
    if societe_id:
        curseur.execute("SELECT COUNT(*) FROM historique_factures WHERE societe_id = ?", (societe_id,))
        total = curseur.fetchone()[0]
        curseur.execute("SELECT COUNT(*) FROM historique_factures WHERE statut = 'OK' AND societe_id = ?", (societe_id,))
        nb_ok = curseur.fetchone()[0]
        curseur.execute("SELECT COUNT(*) FROM historique_factures WHERE statut = 'ALERTE' AND societe_id = ?", (societe_id,))
        nb_alertes = curseur.fetchone()[0]
    else:
        curseur.execute("SELECT COUNT(*) FROM historique_factures")
        total = curseur.fetchone()[0]
        curseur.execute("SELECT COUNT(*) FROM historique_factures WHERE statut = 'OK'")
        nb_ok = curseur.fetchone()[0]
        curseur.execute("SELECT COUNT(*) FROM historique_factures WHERE statut = 'ALERTE'")
        nb_alertes = curseur.fetchone()[0]
    connexion.close()

    taux_conformite = round((nb_ok / total) * 100, 1) if total > 0 else 0
    return {
        "total": total,
        "ok": nb_ok,
        "alertes": nb_alertes,
        "taux_conformite": taux_conformite
    }


def recuperer_tout_historique(societe_id=None):
    """Récupère l'intégralité de l'historique pour l'export CSV."""
    connexion = sqlite3.connect(NOM_BDD)
    connexion.row_factory = sqlite3.Row
    curseur = connexion.cursor()
    if societe_id:
        curseur.execute("""
            SELECT * FROM historique_factures
            WHERE societe_id = ?
            ORDER BY id DESC
        """, (societe_id,))
    else:
        curseur.execute("SELECT * FROM historique_factures ORDER BY id DESC")
    lignes = [dict(ligne) for ligne in curseur.fetchall()]
    connexion.close()
    return lignes


def vider_historique(societe_id=None):
    """Supprime l'historique (d'une société ou complet)."""
    connexion = sqlite3.connect(NOM_BDD)
    curseur = connexion.cursor()
    if societe_id:
        curseur.execute("DELETE FROM historique_factures WHERE societe_id = ?", (societe_id,))
    else:
        curseur.execute("DELETE FROM historique_factures")
    connexion.commit()
    connexion.close()