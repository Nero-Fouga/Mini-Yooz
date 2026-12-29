from decimal import Decimal

def verifier_facture(fournisseur, montant_ht, taux_tva, montant_ttc_declare):
    """Vérifie la cohérence mathématique d'une facture sans erreur d'arrondi."""
    # Conversion en Decimal pour un calcul financier exact
    ht = Decimal(str(montant_ht))
    tva_taux = Decimal(str(taux_tva))
    ttc_declare = Decimal(str(montant_ttc_declare))

    # Calcul de la TVA et du TTC (arrondi au centime près)
    montant_tva = ht * tva_taux
    ttc_calcule = round(ht + montant_tva, 2)

    # Vérification
    if ttc_calcule == ttc_declare:
        print(f"OK : {fournisseur} | {ttc_calcule} € TTC")
    else:
        ecart = ttc_declare - ttc_calcule
        print(f"ALERTE : {fournisseur} | Attendu : {ttc_calcule} € | Déclaré : {ttc_declare} € (Écart : {ecart} €)")

# --- Zone de test ---
verifier_facture("Papeterie Centrale", 100.0, 0.20, 120.0)
verifier_facture("Fournisseur B", 33.33, 0.20, 40.00)
verifier_facture("Électricité Pro", 100.0, 0.20, 125.0)
verifier_facture("Bouygues", 60.0, 0.20, 72.0)