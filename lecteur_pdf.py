import re
from pypdf import PdfReader


def nettoyer_montant(texte_montant):
    """Transforme '3 666,67' en 3666.67 (float Python)."""
    propre = texte_montant.replace(" ", "").replace("\xa0", "").replace(",", ".")
    return float(propre)


def extraire_donnees_pdf(flux_ou_chemin):
    """Extrait fournisseur, HT, taux de TVA (%) et TTC d'un PDF."""
    reader = PdfReader(flux_ou_chemin)
    texte = ""
    for page in reader.pages:
        texte += (page.extract_text() or "") + "\n"

    match_ht = re.search(r"Total\s+HT\s+([\d\s\xa0]+[.,]\d{2})", texte, re.IGNORECASE)
    ht = nettoyer_montant(match_ht.group(1)) if match_ht else None

    match_tva = re.search(r"TVA\s*\(([\d.,]+)\s*%\)", texte, re.IGNORECASE)
    tva_taux = float(match_tva.group(1).replace(",", ".")) / 100 if match_tva else 0.0

    match_ttc = re.search(r"Total\s+TTC\s+([\d\s\xa0]+[.,]\d{2})", texte, re.IGNORECASE)
    ttc = nettoyer_montant(match_ttc.group(1)) if match_ttc else None

    match_ref = re.search(r"(QUITTANCE DE LOYER\s*N°?\s*\d+)", texte, re.IGNORECASE)
    fournisseur = match_ref.group(1) if match_ref else "Facture PDF importée"

    return {
        "fournisseur": fournisseur,
        "ht": ht,
        "tva_taux": tva_taux,
        "ttc": ttc,
    }