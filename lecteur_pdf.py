import re
from pypdf import PdfReader


def nettoyer_montant(texte_montant):
    """Transforme '3 666,67' en 3666.67 (float Python)."""
    propre = texte_montant.replace(" ", "").replace("\xa0", "").replace(",", ".")
    return float(propre)


def extraire_donnees_pdf(flux_ou_chemin):
    """Extrait fournisseur, HT, taux de TVA (décimal) et TTC d'un PDF."""
    reader = PdfReader(flux_ou_chemin)
    texte = ""
    for page in reader.pages:
        texte += (page.extract_text() or "") + "\n"

    # 1. HT : accepte "Total HT", "Montant HT", "Sous-total HT" avec ou sans ":"
    match_ht = re.search(
        r"(?:Total\s+HT|Montant\s+HT|Sous[- ]total\s+HT)\s*:?\s*([\d\s\xa0]+[.,]\d{2})",
        texte,
        re.IGNORECASE,
    )
    ht = nettoyer_montant(match_ht.group(1)) if match_ht else None

    # 2. TVA (%) : accepte "TVA (20%)", "TVA 20%", "TVA : 20,0%"
    match_tva = re.search(
        r"TVA\s*\(?\s*:?\s*([\d.,]+)\s*%\s*\)?",
        texte,
        re.IGNORECASE,
    )
    tva_taux = float(match_tva.group(1).replace(",", ".")) / 100 if match_tva else 0.0

    # 3. TTC : accepte "Total TTC", "Net à payer", "Montant TTC" avec ou sans ":"
    match_ttc = re.search(
        r"(?:Total\s+TTC|Montant\s+TTC|Net\s+[àa]\s+payer(?:\s+TTC)?)\s*:?\s*([\d\s\xa0]+[.,]\d{2})",
        texte,
        re.IGNORECASE,
    )
    ttc = nettoyer_montant(match_ttc.group(1)) if match_ttc else None

    # 4. Référence / titre de la pièce
    match_ref = re.search(
        r"((?:QUITTANCE DE LOYER|FACTURE)\s*N°?\s*[\w-]+)",
        texte,
        re.IGNORECASE,
    )
    fournisseur = match_ref.group(1).strip() if match_ref else "Facture PDF importée"

    return {
        "fournisseur": fournisseur,
        "ht": ht,
        "tva_taux": tva_taux,
        "ttc": ttc,
    }