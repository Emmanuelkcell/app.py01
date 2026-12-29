# Bot de trading en simulation

Ce bot suit le vrai prix du Bitcoin et achète ou vend avec de l'argent **fictif**.
Il ne passe aucun ordre réel et n'a besoin ni de compte, ni de clé, ni de mot de passe.

> Un bot de trading peut perdre de l'argent. Celui-ci sert à apprendre et à tester. Il ne promet aucun gain.

## Installer sur Windows

1. **Installe Python.** Ouvre <https://www.python.org/downloads/>, télécharge l'installateur pour Windows et lance-le.
2. **Télécharge le bot.** Sur la page GitHub du projet, clique sur le bouton vert **Code**, puis **Download ZIP**.
3. **Décompresse le ZIP.** Clic droit sur le fichier, puis **Extraire tout**.
4. **Prépare VS Code.** Ouvre les extensions (`Ctrl+Maj+X`), cherche **Python** et installe celle de **Microsoft**.
5. **Ouvre le bot dans VS Code.** Menu **Fichier > Ouvrir le dossier**, puis choisis le dossier qui contient `bot.py`. Si VS Code demande si tu fais confiance aux auteurs, réponds oui.
6. **Ouvre le terminal.** Menu **Terminal > Nouveau terminal**.
7. **Vérifie Python.** Écris `python --version` et appuie sur Entrée. Un numéro de version doit s'afficher. Sinon, essaie `py --version`, et utilise `py` à la place de `python` dans la suite.

**Il n'y a aucune bibliothèque à télécharger**, donc pas de commande `pip install` : tout ce que le bot utilise est déjà dans Python.

## Utiliser le bot

**D'abord, teste la stratégie sur le passé** (environ 30 jours avec les réglages de départ) :

```
python bot.py --historique
```

Le bot affiche son résultat, et celui de quelqu'un qui aurait acheté au début sans plus rien faire.

**Ensuite, lance le bot en direct :**

```
python bot.py
```

Il lit le prix chaque minute. Laisse la fenêtre ouverte et appuie sur `Ctrl+C` pour l'arrêter.
Il retrouve son portefeuille fictif au prochain lancement. Il peut se passer plusieurs jours sans aucun ordre, c'est normal.

- `ordres.csv` contient la liste des ordres fictifs. Il s'ouvre avec Excel.
- `etat_XBTUSD.json` contient le portefeuille fictif. Supprime-le pour repartir à zéro.

## La stratégie

Le bot calcule deux moyennes du prix : une rapide (les 10 dernières heures) et une lente (les 30 dernières heures).

- Moyenne rapide **au-dessus** de la lente : le prix a tendance à monter, le bot achète.
- Moyenne rapide **en dessous** de la lente : le prix a tendance à baisser, le bot vend.

Cette stratégie est simple, mais elle perd souvent quand le prix monte et descend sans direction, surtout à cause des frais.

## Changer les réglages

Ouvre `config.py` dans VS Code et enregistre avec `Ctrl+S`. Tu peux changer le marché, les moyennes, le capital fictif et les frais.

## Limites de la simulation

Les ordres fictifs passent toujours au prix affiché. En réel, le prix obtenu peut être un peu moins bon.

Les prix viennent de l'[API publique de Kraken](https://docs.kraken.com/api-reference/market-data/get-ohlc-data).

Pour lancer les tests du code : `python -m unittest`
