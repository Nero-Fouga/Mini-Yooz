import json
import logging
from calculs import verifier_facture

# Configuration du journal de bord (fichier mini_yooz.log)
logging.basicConfig(
    filename="mini_yooz.log",
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    encoding="utf-8"
)

logging.info("Démarrage du traitement Mini-Yooz")

# 1. Lecture sécurisée des données
try:
    with open("factures.json", "r", encoding="utf-8") as fichier:
        lot_factures = json.load(fichier)
except FileNotFoundError:
    logging.error("Fichier 'factures.json' introuvable.")
    print("ERREUR CRITIQUE : Le fichier 'factures.json' est introuvable.")
    exit()
except json.JSONDecodeError:
    logging.error("Fichier 'factures.json' mal formé (syntaxe JSON invalide).")
    print("ERREUR CRITIQUE : Le fichier 'factures.json' est mal formé (vérifiez la syntaxe JSON).")
    exit()

# 2. Traitement
nb_ok = 0
nb_alertes = 0
liste_alertes = []

print("--- Début du contrôle automatique ---")

for facture in lot_factures:
    est_valide, anomalie = verifier_facture(
        facture["fournisseur"],
        facture["ht"],
        facture["tva"],
        facture["ttc"]
    )
    if est_valide:
        nb_ok += 1
    else:
        nb_alertes += 1
        liste_alertes.append(anomalie)

# 3. Sauvegarde du rapport
with open("alertes.json", "w", encoding="utf-8") as fichier_sortie:
    json.dump(liste_alertes, fichier_sortie, indent=4, ensure_ascii=False)

print("-------------------------------------")
print(f"BILAN : {nb_ok} facture(s) valide(s) | {nb_alertes} alerte(s) détectée(s).")
print("Rapport généré : alertes.json")
logging.info(f"Traitement terminé : {nb_ok} valide(s), {nb_alertes} alerte(s).")