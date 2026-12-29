"""Les réglages du bot. C'est le seul fichier à modifier pour faire des essais."""

# Marché suivi, avec le nom utilisé par Kraken : "XBTUSD" = Bitcoin en dollars.
# Autres exemples : "ETHUSD" (Ethereum), "XBTEUR" (Bitcoin en euros).
MARCHE = "XBTUSD"

# Durée d'une bougie en minutes : 1, 5, 15, 30, 60, 240 ou 1440.
BOUGIE_MINUTES = 60

# Stratégie : on compare la moyenne des derniers prix à une moyenne plus longue.
MOYENNE_RAPIDE = 10  # nombre de bougies
MOYENNE_LENTE = 30   # nombre de bougies, plus grand que MOYENNE_RAPIDE

# Argent fictif au départ, dans la monnaie du marché (dollars pour XBTUSD).
CAPITAL_DEPART = 1000.0

# Frais fictifs pris à chaque achat et à chaque vente, en pourcentage.
# 0.80 = tarif Kraken Pro d'un petit compte pour un ordre immédiat (décembre 2026).
FRAIS_POURCENT = 0.80

# Temps d'attente entre deux lectures du prix, en secondes.
PAUSE_SECONDES = 60
