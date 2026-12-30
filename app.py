import csv
import io
import json
from flask import Flask, render_template, request, Response, redirect, url_for
from calculs import verifier_facture
from lecteur_pdf import extraire_donnees_pdf
from database import (
    initialiser_bdd,
    recuperer_societes,
    ajouter_societe,
    enregistrer_facture,
    recuperer_historique,
    recuperer_tout_historique,
    obtenir_statistiques,
    vider_historique,
)

app = Flask(__name__)

# S'assure que la base de données et les tables existent dès le lancement
initialiser_bdd()


def obtenir_societe_active_id():
    """Récupère l'ID de la société sélectionnée (par défaut : 1)."""
    valeur = request.values.get("societe_id", "1")
    try:
        return int(valeur)
    except ValueError:
        return 1


@app.route("/", methods=["GET", "POST"])
def accueil():
    resultats = None
    bilan = None
    erreur = None

    societes = recuperer_societes()
    societe_active_id = obtenir_societe_active_id()

    # Vérifie que l'ID existe bien dans la base
    ids_valides = [s["id"] for s in societes]
    if societe_active_id not in ids_valides and ids_valides:
        societe_active_id = ids_valides[0]

    if request.method == "POST":
        fichier = request.files.get("fichier_json")
        if not fichier or fichier.filename == "":
            erreur = "Veuillez sélectionner un fichier .json ou .pdf."
        else:
            nom_fichier = fichier.filename.lower()

            # --- CAS 1 : FICHIER PDF ---
            if nom_fichier.endswith(".pdf"):
                try:
                    donnees = extraire_donnees_pdf(fichier)
                    if donnees["ht"] is None or donnees["ttc"] is None:
                        erreur = (
                            "Impossible de repérer les montants HT et TTC dans ce PDF. "
                            "Vérifiez qu'il contient bien 'Total HT' et 'Total TTC'."
                        )
                    else:
                        est_valide, anomalie = verifier_facture(
                            donnees["fournisseur"],
                            donnees["ht"],
                            donnees["tva_taux"],
                            donnees["ttc"]
                        )
                        if est_valide:
                            nb_ok, nb_alertes = 1, 0
                            statut = "OK"
                            detail = f"{donnees['ttc']} € TTC"
                        else:
                            nb_ok, nb_alertes = 0, 1
                            statut = "ALERTE"
                            detail = anomalie.get("motif") or (
                                f"Attendu : {anomalie['ttc_attendu']} € | "
                                f"Déclaré : {anomalie['ttc_declare']} € (Écart : {anomalie['ecart']} €)"
                            )

                        enregistrer_facture(
                            donnees["fournisseur"],
                            donnees["ht"],
                            donnees["tva_taux"],
                            donnees["ttc"],
                            statut,
                            detail,
                            societe_id=societe_active_id,
                        )

                        resultats = [{
                            "fournisseur": donnees["fournisseur"],
                            "statut": statut,
                            "detail": detail
                        }]
                        bilan = {"ok": nb_ok, "alertes": nb_alertes}

                except Exception as e:
                    erreur = f"Erreur lors de la lecture du PDF : {e}"

            # --- CAS 2 : FICHIER JSON ---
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
                            detail,
                            societe_id=societe_active_id,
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

    historique = recuperer_historique(limite=20, societe_id=societe_active_id)
    stats = obtenir_statistiques(societe_id=societe_active_id)

    return render_template(
        "index.html",
        resultats=resultats,
        bilan=bilan,
        erreur=erreur,
        historique=historique,
        stats=stats,
        societes=societes,
        societe_active_id=societe_active_id,
    )


@app.route("/ajouter-societe", methods=["POST"])
def creer_societe():
    """Crée une nouvelle société et bascule l'interface dessus."""
    nom = request.form.get("nom_societe", "").strip()
    nouvel_id = ajouter_societe(nom) if nom else None
    if nouvel_id:
        return redirect(url_for("accueil", societe_id=nouvel_id))
    return redirect(url_for("accueil"))


@app.route("/export-csv")
def export_csv():
    """Exporte l'historique de la société active au format CSV compatible Excel."""
    societe_active_id = obtenir_societe_active_id()
    lignes = recuperer_tout_historique(societe_id=societe_active_id)
    tampon = io.StringIO()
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
        headers={"Content-Disposition": f"attachment; filename=historique_societe_{societe_active_id}.csv"}
    )


@app.route("/vider-historique", methods=["POST"])
def effacer_historique():
    """Vide l'historique de la société active puis recharge la page."""
    societe_active_id = obtenir_societe_active_id()
    vider_historique(societe_id=societe_active_id)
    return redirect(url_for("accueil", societe_id=societe_active_id))


@app.route("/ajouter-manuel", methods=["POST"])
def ajouter_manuel():
    """Vérifie et enregistre une seule facture saisie à la main pour la société active."""
    societe_active_id = obtenir_societe_active_id()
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

        enregistrer_facture(fournisseur, ht, tva, ttc, statut, detail, societe_id=societe_active_id)

    return redirect(url_for("accueil", societe_id=societe_active_id))


if __name__ == "__main__":
    app.run(debug=True)