from calculs import verifier_facture

def tester_facture_valide():
    est_valide, anomalie = verifier_facture("Test OK", 100.0, 0.20, 120.0)
    assert est_valide is True, "Une facture correcte aurait dû être acceptée !"
    assert anomalie is None, "Une facture correcte ne doit pas générer d'anomalie !"
    print("PASS : tester_facture_valide")

def tester_facture_invalide():
    est_valide, anomalie = verifier_facture("Test Erreur", 100.0, 0.20, 125.0)
    assert est_valide is False, "Une facture fausse aurait dû être refusée !"
    assert anomalie["ecart"] == "5.00", f"Écart attendu '5.00', obtenu '{anomalie['ecart']}'"
    print("PASS : tester_facture_invalide")

def tester_arrondi_centime():
    # Cas réel découvert avec EasyCash (99.99 * 1.20 = 119.988 -> arrondi à 119.99)
    est_valide, anomalie = verifier_facture("Test Arrondi", 99.99, 0.20, 119.99)
    assert est_valide is True, "L'arrondi au centime (119.99) aurait dû passer !"
    print("PASS : tester_arrondi_centime")

def tester_tva_invalide():
    est_valide, anomalie = verifier_facture("Test TVA", 100.0, 0.35, 135.0)
    assert est_valide is False, "Un taux de TVA de 35% aurait dû être refusé !"
    print("PASS : tester_tva_invalide")

if __name__ == "__main__":
    print("--- Lancement des tests automatisés ---")
    tester_facture_valide()
    tester_facture_invalide()
    tester_arrondi_centime()
    tester_tva_invalide()
    print("--- Tous les tests sont passés avec succès ! ---")