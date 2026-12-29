import json
from flask import Flask, render_template, request
from calculs import verifier_facture

app = Flask(__name__)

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
                        resultats.append({
                            "fournisseur": facture["fournisseur"],
                            "statut": "OK",
                            "detail": f"{facture['ttc']} € TTC"
                        })
                    else:
                        nb_alertes += 1
                        detail = anomalie.get("motif") or f"Attendu : {anomalie['ttc_attendu']} € | Déclaré : {anomalie['ttc_declare']} € (Écart : {anomalie['ecart']} €)"
                        resultats.append({
                            "fournisseur": facture["fournisseur"],
                            "statut": "ALERTE",
                            "detail": detail
                        })

                bilan = {"ok": nb_ok, "alertes": nb_alertes}

            except json.JSONDecodeError:
                erreur = "Le fichier envoyé n'est pas un JSON valide."
            except KeyError as e:
                erreur = f"Colonne manquante dans le fichier JSON : {e}"

    return render_template("index.html", resultats=resultats, bilan=bilan, erreur=erreur)

if __name__ == "__main__":
    app.run(debug=True)