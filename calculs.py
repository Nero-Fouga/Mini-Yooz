from decimal import Decimal

TAUX_TVA_VALIDES = [Decimal("0"), Decimal("0.021"), Decimal("0.055"), Decimal("0.10"), Decimal("0.20")]

def verifier_facture(fournisseur, montant_ht, taux_tva, montant_ttc_declare):
    """Vérifie la cohérence mathématique d'une facture."""
    ht = Decimal(str(montant_ht))
    tva_taux = Decimal(str(taux_tva))
    ttc_declare = Decimal(str(montant_ttc_declare))

    # Vérification du taux de TVA légal
    if tva_taux not in TAUX_TVA_VALIDES:
        print(f"ALERTE : {fournisseur} | Taux de TVA invalide ({tva_taux * 100}%)")
        anomalie = {
            "fournisseur": fournisseur,
            "motif": f"Taux de TVA non autorisé : {tva_taux}"
        }
        return False, anomalie

    ttc_calcule = round(ht + (ht * tva_taux), 2)

    if ttc_calcule == ttc_declare:
        print(f"OK : {fournisseur} | {ttc_calcule} € TTC")
        return True, None
    else:
        ecart = ttc_declare - ttc_calcule
        print(f"ALERTE : {fournisseur} | Attendu : {ttc_calcule} € | Déclaré : {ttc_declare} € (Écart : {ecart} €)")
        anomalie = {
            "fournisseur": fournisseur,
            "ttc_attendu": str(ttc_calcule),
            "ttc_declare": str(ttc_declare),
            "ecart": str(ecart)
        }
        return False, anomalie