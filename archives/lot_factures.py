import json
from decimal import Decimal

def verifier_facture(fournisseur, montant_ht, taux_tva, montant_ttc_declare):
    ht = Decimal(str(montant_ht))
    tva_taux = Decimal(str(taux_tva))
    ttc_declare = Decimal(str(montant_ttc_declare))

    ttc_calcule = round(ht + (ht * tva_taux), 2)

    if ttc_calcule == ttc_declare:
        print(f"OK : {fournisseur} | {ttc_calcule} € TTC")
        return True, None
    else:
        ecart = ttc_declare - ttc_calcule
        print(f"ALERTE : {fournisseur} | Attendu : {ttc_calcule} € | Déclaré : {ttc_declare} € (Écart : {ecart} €)")
        # On prépare une fiche d'anomalie complète
        anomalie = {
            "fournisseur": fournisseur,
            "ttc_attendu": str(ttc_calcule),
            "ttc_declare": str(ttc_declare),
            "ecart": str(ecart)
        }
        return False, anomalie

# 1. Lecture automatique du fichier factures.json
with open("factures.json", "r", encoding="utf-8") as fichier:
    lot_factures = json.load(fichier)

# 2. Compteurs et liste des anomalies
nb_ok = 0
nb_alertes = 0
liste_alertes = []

print("--- Début du contrôle automatique ---")

# 3. Boucle de traitement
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
        liste_alertes.append(anomalie)  # On range l'anomalie dans la liste

# 4. Sauvegarde automatique du rapport d'anomalies
with open("alertes.json", "w", encoding="utf-8") as fichier_sortie:
    json.dump(liste_alertes, fichier_sortie, indent=4, ensure_ascii=False)

print("-------------------------------------")
print(f"BILAN : {nb_ok} facture(s) valide(s) | {nb_alertes} alerte(s) détectée(s).")
print("Rapport généré : alertes.json")