"""Tests du bot, sans internet : python -m unittest"""

import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import bot
from bot import Bougie, Portefeuille


def bougies(prix):
    return [Bougie(i * 3600, p, p) for i, p in enumerate(prix)]


class TestBot(unittest.TestCase):
    def test_achat_puis_vente_avec_frais(self):
        p = Portefeuille(1000)
        self.assertAlmostEqual(p.acheter(100, 1), 10)
        self.assertAlmostEqual(p.crypto, 9.9)
        self.assertEqual(p.argent, 0)
        self.assertAlmostEqual(p.vendre(100, 1), 9.9)
        self.assertAlmostEqual(p.argent, 980.1)
        self.assertEqual(p.crypto, 0)

    def test_decisions(self):
        self.assertIsNone(bot.decider([1, 2], 2, 3, False))
        self.assertEqual(bot.decider([1, 2, 3], 2, 3, False), "ACHAT")
        self.assertIsNone(bot.decider([1, 2, 3], 2, 3, True))
        self.assertEqual(bot.decider([3, 2, 1], 2, 3, True), "VENTE")
        self.assertIsNone(bot.decider([3, 2, 1], 2, 3, False))
        self.assertIsNone(bot.decider([2, 2, 2], 2, 3, True))

    def test_historique_achete_a_l_ouverture_suivante(self):
        b = bougies([1, 2, 3]) + [Bougie(4, 10, 20)]
        p, ordres, _ = bot.tester_historique(b, 2, 3, 1000, 0)
        self.assertEqual(ordres, 1)
        self.assertAlmostEqual(p.crypto, 100)

    def test_reponse_kraken(self):
        ligne = [1700000000, "10.0", "12.0", "9.0", "11.5", "10.5", "3.2", 7]
        lues = bot.lire_reponse({"error": [], "result": {"last": 1, "XXBTZUSD": [ligne]}})
        self.assertEqual(lues, [Bougie(1700000000, 10.0, 11.5)])
        for mauvaise in ({"error": ["EQuery:Unknown asset pair"]}, {"error": []},
                         {"error": [], "result": {"last": 1}}):
            with self.assertRaises(bot.ErreurPrix):
                bot.lire_reponse(mauvaise)

    def test_direct_ignore_la_bougie_en_cours_et_reprend(self):
        with tempfile.TemporaryDirectory() as d, \
             mock.patch.object(bot, "DOSSIER", Path(d)), \
             mock.patch.multiple(bot.config, MOYENNE_RAPIDE=2, MOYENNE_LENTE=3), \
             mock.patch.object(bot, "telecharger_bougies") as prix, \
             contextlib.redirect_stdout(io.StringIO()):
            p, capital = bot.charger_etat()
            prix.return_value = bougies([3, 2, 1, 50])  # seule la bougie en cours monte
            bot.une_etape(p, capital)
            self.assertEqual(p.crypto, 0)
            prix.return_value = bougies([1, 2, 3, 4])
            bot.une_etape(p, capital)
            self.assertGreater(p.crypto, 0)
            self.assertEqual(bot.charger_etat(), (p, capital))
            prix.return_value = bougies([3, 2, 1, 1])
            bot.une_etape(p, capital)
            self.assertEqual(p.crypto, 0)
            lignes = (Path(d) / "ordres.csv").read_text(encoding="utf-8-sig").splitlines()
            self.assertEqual(len(lignes), 3)


if __name__ == "__main__":
    unittest.main()
