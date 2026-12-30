import csv
import io
import json
from flask import Flask, render_template, request, Response, redirect, url_for
from calculs import verifier_facture
from database import (
    initialiser_bdd,
    enregistrer_facture,
    recuperer_historique,
    recuperer_tout_historique,
    obtenir_statistiques,
    vider_historique,
)

app = Flask(__name__)

# S'assure que la base de données existe dès le lancement
initialiser_bdd()

@app.route("/", methods=["GET", "POST"])
def accueil():
    resultats = None
    bilan = None
    erreur = None

    if request.method == "POST":
        fichier = request.files.get("fichier_json")
        if not fichier or fichier.filename == "":
            erreur = "Veuillez sélectionner un fichier factures.json."
        else:
            try:
                lot_factures = json.load(fichier)
                resultats = []
                nb_ok = 0
                nb_alertes = 0

                for facture in lot_factures:
                    est_valide, anomalie = verifier_facture(
                        facture["fournisseur"],
                        facture["ht"],
                        facture["tva"],
                        facture["ttc"]
                    )
                    if est_valide:
                        nb_ok += 1
                        statut = "OK"
                        detail = f"{facture['ttc']} € TTC"
                    else:
                        nb_alertes += 1
                        statut = "ALERTE"
                        detail = anomalie.get("motif") or (
                            f"Attendu : {anomalie['ttc_attendu']} € | "
                            f"Déclaré : {anomalie['ttc_declare']} € (Écart : {anomalie['ecart']} €)"
                        )

                    enregistrer_facture(
                        facture["fournisseur"],
                        facture["ht"],
                        facture["tva"],
                        facture["ttc"],
                        statut,
                        detail
                    )

                    resultats.append({
                        "fournisseur": facture["fournisseur"],
                        "statut": statut,
                        "detail": detail
                    })

                bilan = {"ok": nb_ok, "alertes": nb_alertes}

            except json.JSONDecodeError:
                erreur = "Le fichier envoyé n'est pas un JSON valide."
            except KeyError as e:
                erreur = f"Colonne manquante dans le fichier JSON : {e}"

    historique = recuperer_historique(limite=20)
    stats = obtenir_statistiques()
    return render_template(
        "index.html",
        resultats=resultats,
        bilan=bilan,
        erreur=erreur,
        historique=historique,
        stats=stats
    )

@app.route("/export-csv")
def export_csv():
    """Exporte l'historique complet au format CSV compatible Excel."""
    lignes = recuperer_tout_historique()
    tampon = io.StringIO()
    # \ufeff permet à Excel d'ouvrir les accents français correctement
    tampon.write("\ufeff")
    ecrivain = csv.writer(tampon, delimiter=";")
    ecrivain.writerow(["Date", "Fournisseur", "HT", "TVA", "TTC", "Statut", "Détail"])

    for ligne in lignes:
        ecrivain.writerow([
            ligne["date_analyse"],
            ligne["fournisseur"],
            ligne["ht"],
            ligne["tva"],
            ligne["ttc"],
            ligne["statut"],
            ligne["detail"]
        ])

    return Response(
        tampon.getvalue(),
        mimetype="text/csv; charset=utf-8",
        headers={"Content-Disposition": "attachment; filename=historique_mini_yooz.csv"}
    )

@app.route("/vider-historique", methods=["POST"])
def effacer_historique():
    """Vide la table SQLite puis recharge la page d'accueil."""
    vider_historique()
    return redirect(url_for("accueil"))
@app.route("/ajouter-manuel", methods=["POST"])
def ajouter_manuel():
    """Vérifie et enregistre une seule facture saisie à la main."""
    fournisseur = request.form.get("fournisseur", "").strip()
    ht = request.form.get("ht", "0")
    tva = request.form.get("tva", "0")
    ttc = request.form.get("ttc", "0")

    if fournisseur:
        est_valide, anomalie = verifier_facture(fournisseur, ht, tva, ttc)
        if est_valide:
            statut = "OK"
            detail = f"{ttc} € TTC"
        else:
            statut = "ALERTE"
            detail = anomalie.get("motif") or (
                f"Attendu : {anomalie['ttc_attendu']} € | "
                f"Déclaré : {anomalie['ttc_declare']} € (Écart : {anomalie['ecart']} €)"
            )

        enregistrer_facture(fournisseur, ht, tva, ttc, statut, detail)

    return redirect(url_for("accueil"))
if __name__ == "__main__":
    app.run(debug=True)