"""Bot de trading en SIMULATION : vrais prix, argent fictif, aucun ordre réel.

    python bot.py --historique   teste la stratégie sur les prix passés
    python bot.py                suit le prix en direct (Ctrl+C pour arrêter)
"""

import argparse
import csv
import json
import os
import time
import urllib.parse
import urllib.request
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path

import config

DOSSIER = Path(__file__).resolve().parent
URL_PRIX = "https://api.kraken.com/0/public/OHLC"


class ErreurPrix(Exception):
    """Le prix n'a pas pu être lu."""


@dataclass
class Bougie:
    debut: int  # heure de début, en secondes Unix
    ouverture: float
    cloture: float


@dataclass
class Portefeuille:
    """L'argent fictif, et la quantité de crypto fictive."""

    argent: float
    crypto: float = 0.0

    def valeur(self, prix):
        return self.argent + self.crypto * prix

    def acheter(self, prix, frais_pourcent):
        """Achète avec tout l'argent disponible. Renvoie les frais payés."""
        frais = self.argent * frais_pourcent / 100
        self.crypto += (self.argent - frais) / prix
        self.argent = 0.0
        return frais

    def vendre(self, prix, frais_pourcent):
        """Vend toute la crypto. Renvoie les frais payés."""
        montant = self.crypto * prix
        frais = montant * frais_pourcent / 100
        self.argent += montant - frais
        self.crypto = 0.0
        return frais


def lire_reponse(donnees):
    """Transforme la réponse de Kraken en liste de bougies."""
    if donnees.get("error"):
        raise ErreurPrix(", ".join(donnees["error"]))
    try:
        lignes = next(v for k, v in donnees["result"].items() if k != "last")
        # Une ligne : heure, ouverture, haut, bas, clôture, ...
        return [Bougie(int(l[0]), float(l[1]), float(l[4])) for l in lignes]
    except (KeyError, StopIteration, IndexError, TypeError, ValueError) as erreur:
        raise ErreurPrix("réponse de Kraken incompréhensible") from erreur


def telecharger_bougies(marche, minutes):
    """Renvoie les bougies récentes (720 au plus). La dernière est encore en cours."""
    question = urllib.parse.urlencode({"pair": marche, "interval": minutes})
    try:
        with urllib.request.urlopen(f"{URL_PRIX}?{question}", timeout=20) as reponse:
            donnees = json.load(reponse)
    except (OSError, ValueError) as erreur:
        raise ErreurPrix(f"connexion à Kraken impossible ({erreur})") from erreur
    return lire_reponse(donnees)


def decider(clotures, rapide, lente, en_position):
    """Renvoie "ACHAT", "VENTE" ou None.

    Moyenne rapide au-dessus de la lente : le prix monte, on veut être acheteur.
    Moyenne rapide en dessous : le prix baisse, on veut garder l'argent.
    """
    if len(clotures) < lente:
        return None
    moyenne_rapide = sum(clotures[-rapide:]) / rapide
    moyenne_lente = sum(clotures[-lente:]) / lente
    if moyenne_rapide > moyenne_lente and not en_position:
        return "ACHAT"
    if moyenne_rapide < moyenne_lente and en_position:
        return "VENTE"
    return None


def executer(ordre, portefeuille, prix, frais_pourcent):
    if ordre == "ACHAT":
        return portefeuille.acheter(prix, frais_pourcent)
    return portefeuille.vendre(prix, frais_pourcent)


def tester_historique(bougies, rapide, lente, capital, frais_pourcent):
    """Rejoue la stratégie. Renvoie (portefeuille, nombre d'ordres, total des frais).

    La décision utilise seulement les bougies terminées, et l'ordre passe au prix
    d'ouverture de la bougie suivante : le bot ne connaît jamais le futur.
    """
    portefeuille = Portefeuille(capital)
    ordres, total_frais = 0, 0.0
    clotures = [b.cloture for b in bougies]
    for i in range(lente, len(bougies)):
        ordre = decider(clotures[:i], rapide, lente, portefeuille.crypto > 0)
        if ordre:
            total_frais += executer(ordre, portefeuille, bougies[i].ouverture, frais_pourcent)
            ordres += 1
    return portefeuille, ordres, total_frais


def verifier_config():
    if not 0 < config.MOYENNE_RAPIDE < config.MOYENNE_LENTE < 720:
        raise SystemExit("config.py : il faut 0 < MOYENNE_RAPIDE < MOYENNE_LENTE < 720.")
    if config.CAPITAL_DEPART <= 0 or not 0 <= config.FRAIS_POURCENT < 100:
        raise SystemExit("config.py : vérifie CAPITAL_DEPART et FRAIS_POURCENT.")
    if config.PAUSE_SECONDES < 5:
        raise SystemExit("config.py : PAUSE_SECONDES doit être au moins 5.")


def evolution(valeur, capital):
    return f"{valeur:.2f} ({(valeur / capital - 1) * 100:+.2f} %)"


def lancer_historique():
    try:
        bougies = telecharger_bougies(config.MARCHE, config.BOUGIE_MINUTES)
    except ErreurPrix as erreur:
        raise SystemExit(f"Erreur : {erreur}")
    lente, capital = config.MOYENNE_LENTE, config.CAPITAL_DEPART
    if len(bougies) <= lente:
        raise SystemExit("Pas assez de prix passés pour ces réglages.")

    portefeuille, ordres, frais = tester_historique(
        bougies, config.MOYENNE_RAPIDE, lente, capital, config.FRAIS_POURCENT)
    # Comparaison : acheter au premier instant possible, puis ne plus rien faire.
    sans_bot = Portefeuille(capital)
    sans_bot.acheter(bougies[lente].ouverture, config.FRAIS_POURCENT)
    prix = bougies[-1].cloture

    debut, fin = (datetime.fromtimestamp(b.debut) for b in (bougies[lente], bougies[-1]))
    print(f"Test sur le passé : {config.MARCHE}, du {debut:%d/%m/%Y} au {fin:%d/%m/%Y}")
    print(f"Capital fictif de départ : {capital:.2f}")
    print(f"Avec le bot              : {evolution(portefeuille.valeur(prix), capital)}")
    print(f"Acheter et ne rien faire : {evolution(sans_bot.valeur(prix), capital)}")
    print(f"Ordres fictifs : {ordres}, frais payés : {frais:.2f}")
    print("Un bon résultat sur le passé ne garantit rien pour la suite.")


def fichier_etat():
    return DOSSIER / f"etat_{config.MARCHE}.json"


def charger_etat():
    """Reprend le portefeuille de la dernière fois, ou en crée un nouveau."""
    fichier = fichier_etat()
    if not fichier.exists():
        return Portefeuille(config.CAPITAL_DEPART), config.CAPITAL_DEPART
    try:
        etat = json.loads(fichier.read_text(encoding="utf-8"))
        return Portefeuille(**etat["portefeuille"]), etat["capital"]
    except (ValueError, KeyError, TypeError):
        raise SystemExit(f"{fichier.name} est abîmé : supprime-le pour repartir à zéro.")


def sauver_etat(portefeuille, capital):
    contenu = json.dumps({"capital": capital, "portefeuille": asdict(portefeuille)}, indent=2)
    # On écrit à côté puis on remplace : une coupure n'abîme pas le fichier.
    temporaire = fichier_etat().with_suffix(".tmp")
    temporaire.write_text(contenu, encoding="utf-8")
    os.replace(temporaire, fichier_etat())


def noter_ordre(ordre, prix, frais, valeur):
    """Ajoute une ligne à ordres.csv, lisible dans Excel."""
    fichier = DOSSIER / "ordres.csv"
    nouveau = not fichier.exists()
    with fichier.open("a", newline="", encoding="utf-8-sig" if nouveau else "utf-8") as f:
        table = csv.writer(f, delimiter=";")
        if nouveau:
            table.writerow(["date", "marché", "ordre", "prix", "frais", "valeur totale"])
        nombres = [f"{n:.2f}".replace(".", ",") for n in (prix, frais, valeur)]
        table.writerow([f"{datetime.now():%d/%m/%Y %H:%M:%S}", config.MARCHE, ordre, *nombres])


def une_etape(portefeuille, capital):
    """Lit le prix, décide, passe l'ordre fictif s'il y en a un, affiche le résultat."""
    bougies = telecharger_bougies(config.MARCHE, config.BOUGIE_MINUTES)
    if len(bougies) <= config.MOYENNE_LENTE:
        raise ErreurPrix("pas assez de prix reçus")
    prix = bougies[-1].cloture
    terminees = [b.cloture for b in bougies[:-1]]  # sans la bougie en cours
    ordre = decider(terminees, config.MOYENNE_RAPIDE, config.MOYENNE_LENTE,
                    portefeuille.crypto > 0)
    if ordre:
        frais = executer(ordre, portefeuille, prix, config.FRAIS_POURCENT)
        sauver_etat(portefeuille, capital)
        print(f"*** {ordre} FICTIF à {prix:.2f} (frais : {frais:.2f}) ***", flush=True)
        try:
            noter_ordre(ordre, prix, frais, portefeuille.valeur(prix))
        except PermissionError:
            print("ordres.csv est ouvert dans Excel : cet ordre n'y est pas noté.")
    position = "en crypto" if portefeuille.crypto > 0 else "en argent"
    print(f"{datetime.now():%H:%M:%S} | prix {prix:.2f} | {position} | "
          f"valeur {evolution(portefeuille.valeur(prix), capital)}", flush=True)


def lancer_direct():
    portefeuille, capital = charger_etat()
    print(f"SIMULATION sur {config.MARCHE} : argent fictif, aucun ordre réel.")
    print("Pour arrêter : Ctrl+C.")
    try:
        while True:
            try:
                une_etape(portefeuille, capital)
            except ErreurPrix as erreur:
                print(f"Erreur : {erreur}. Nouvel essai dans {config.PAUSE_SECONDES} s.",
                      flush=True)
            time.sleep(config.PAUSE_SECONDES)
    except KeyboardInterrupt:
        print("\nBot arrêté. Il reprendra avec le même portefeuille fictif.")


def main():
    options = argparse.ArgumentParser(description="Bot de trading en simulation")
    options.add_argument("--historique", action="store_true",
                         help="teste la stratégie sur les prix passés")
    choix = options.parse_args()
    verifier_config()
    if choix.historique:
        lancer_historique()
    else:
        lancer_direct()


if __name__ == "__main__":
    main()
