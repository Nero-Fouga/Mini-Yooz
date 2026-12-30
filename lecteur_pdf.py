import io
import json
import os
import re
import time
from pypdf import PdfReader


def nettoyer_montant(texte_montant):
  """Transforme '3 666,67' en 3666.67 (float Python)."""
  propre = texte_montant.replace(" ", "").replace("\xa0", "").replace(",", ".")
  return float(propre)


def _extraire_avec_regex(contenu_pdf):
  """Méthode de secours 100% locale avec pypdf + Regex."""
  reader = PdfReader(contenu_pdf)
  texte = ""
  for page in reader.pages:
    texte += (page.extract_text() or "") + "\n"

  match_ht = re.search(
      r"(?:Total\s+HT|Montant\s+HT|Sous[-"
      r" ]total\s+HT)\s*:?\s*([\d\s\xa0]+[.,]\d{2})",
      texte,
      re.IGNORECASE,
  )
  ht = nettoyer_montant(match_ht.group(1)) if match_ht else None

  match_tva = re.search(
      r"TVA\s*\(?\s*:?\s*([\d.,]+)\s*%\s*\)?",
      texte,
      re.IGNORECASE,
  )
  tva_taux = (
      float(match_tva.group(1).replace(",", ".")) / 100 if match_tva else 0.0
  )

  match_ttc = re.search(
      r"(?:Total\s+TTC|Montant\s+TTC|Net\s+[àa]\s+payer(?:\s+TTC)?)\s*:?\s*([\d\s\xa0]+[.,]\d{2})",
      texte,
      re.IGNORECASE,
  )
  ttc = nettoyer_montant(match_ttc.group(1)) if match_ttc else None

  match_ref = re.search(
      r"((?:QUITTANCE DE LOYER|FACTURE)\s*N°?\s*[\w-]+)",
      texte,
      re.IGNORECASE,
  )
  fournisseur = (
      match_ref.group(1).strip() if match_ref else "Facture PDF importée"
  )

  return {
      "fournisseur": fournisseur,
      "ht": ht,
      "tva_taux": tva_taux,
      "ttc": ttc,
  }


def _extraire_avec_gemini(pdf_bytes, api_key):
  """Extrait les données de n'importe quel PDF (même scanné) via Gemini gratuit."""
  from google import genai
  from google.genai import types

  client = genai.Client(api_key=api_key)

  prompt = (
      "Tu es un assistant comptable expert. Analyse cette facture PDF "
      "et renvoie UNIQUEMENT un objet JSON valide (sans texte autour ni balises"
      " markdown) "
      "avec ces 4 clés exactes :\n"
      "- fournisseur : nom de l'émetteur ou référence de la facture (texte)\n"
      "- ht : montant total HT (nombre décimal, ou null si absent)\n"
      "- tva_taux : taux de TVA en décimal (ex: 0.20 pour 20%, 0.10 pour 10%,"
      " 0.0 si exonéré)\n"
      "- ttc : montant total TTC / Net à payer (nombre décimal, ou null si"
      " absent)"
  )

  reponse = None
  for tentative in range(2):
    try:
      reponse = client.models.generate_content(
          model="gemini-3.5-flash-lite",
          contents=[
              types.Part.from_bytes(data=pdf_bytes, mime_type="application/pdf"),
              prompt,
          ],
      )
      break
    except Exception as e:
      if "503" in str(e) and tentative == 0:
        time.sleep(2)
        continue
      raise

  texte_json = reponse.text.strip()
  texte_json = re.sub(
      r"^```(?:json)?\s*|\s*```$", "", texte_json, flags=re.IGNORECASE
  ).strip()
  data = json.loads(texte_json)

  tva = float(data.get("tva_taux") or 0.0)
  if tva > 1:
    tva = tva / 100

  return {
      "fournisseur": str(data.get("fournisseur") or "Facture PDF importée"),
      "ht": float(data["ht"]) if data.get("ht") is not None else None,
      "tva_taux": tva,
      "ttc": float(data["ttc"]) if data.get("ttc") is not None else None,
  }


def extraire_donnees_pdf(flux_ou_chemin):
  """Tente l'extraction via Gemini (si GEMINI_API_KEY est définie), sinon via Regex."""
  if hasattr(flux_ou_chemin, "read"):
    pdf_bytes = flux_ou_chemin.read()
    if hasattr(flux_ou_chemin, "seek"):
      flux_ou_chemin.seek(0)
  else:
    with open(flux_ou_chemin, "rb") as f:
      pdf_bytes = f.read()

  api_key = os.environ.get("GEMINI_API_KEY")
  if api_key:
    try:
      return _extraire_avec_gemini(pdf_bytes, api_key)
    except Exception as e:
      print(f"[Fallback Regex] Erreur Gemini : {e}")

  return _extraire_avec_regex(io.BytesIO(pdf_bytes))