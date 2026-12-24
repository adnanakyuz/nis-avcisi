"""Görünüm: para ödülü eşikleri, emoji sadeleştirme, menü ve hazır sayfayı yeniden giydirme."""
import os
import sys
import unittest

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, KOK)
import gorunum as G
import nis_avcisi as NA


class Odul(unittest.TestCase):
    def f(self, seviye="bos", pay=.7, toplam=6_000_000):
        return {"seviye": seviye, "pay": pay, "toplam": toplam}

    def test_esikler(self):
        self.assertEqual(G.odul(self.f()), "not")
        self.assertEqual(G.odul(self.f(pay=.55)), "coin")
        self.assertEqual(G.odul(self.f(toplam=2_500_000)), "coin")
        self.assertEqual(G.odul(self.f(toplam=1_900_000)), "")

    def test_bos_olmayan_alana_para_yok(self):
        for s in ("orta", "doymus", "dusuk"):
            self.assertEqual(G.odul(self.f(seviye=s)), "")
        self.assertEqual(G.odul(None), "")
        self.assertEqual(G.odul_html(None), "")

    def test_gorseller_var_ve_kucuk(self):
        for ad in ("coin.webp", "not.webp", "playfair-latin.woff2", "playfair-latin-ext.woff2"):
            boy = os.path.getsize(os.path.join(KOK, "site", "gorsel", ad))
            self.assertTrue(0 < boy < 120_000, (ad, boy))

    def test_alt_sayfada_yol(self):
        self.assertIn('src="../gorsel/not.webp"', G.odul_html(self.f(), "../"))


class Sayfa(unittest.TestCase):
    def test_sade_yalniz_bastaki_emojiyi_siler(self):
        self.assertEqual(G.sade("<h2>🔥 Trend konular</h2>"), "<h2>Trend konular</h2>")
        self.assertEqual(G.sade('<span class="fr bos">🟢 Boş alan</span>'), '<span class="fr bos">Boş alan</span>')
        self.assertEqual(G.sade("<p>🔥 metin</p>"), "<p>🔥 metin</p>")
        self.assertEqual(G.sade("<h3>401k planı</h3>"), "<h3>401k planı</h3>")

    def test_menu_butun_sekmeler(self):
        m = G.menu("../")
        for b in ("bugun", "finans", "kanallar", "sira-disi", "evergreen", "trendler", "benim"):
            self.assertIn(f'href="../index.html#{b}" data-b="{b}"', m)
        self.assertEqual(m.count("<svg"), 7)

    def test_giydir_icerigi_korur_ve_tekrarlanabilir(self):
        with open(os.path.join(KOK, "site", "index.html"), encoding="utf8") as d:
            ilk = d.read()
        bir = G.giydir(ilk, NA.CSS, NA.JS, "")
        self.assertEqual(bir, G.giydir(bir, NA.CSS, NA.JS, ""))
        for parca in ('id="finans"', 'id="kanallar"', 'id="fav-sayi"', 'id="profil-dugme"', 'class="alt-menu"'):
            self.assertEqual(bir.count(parca), ilk.count(parca), parca)
        self.assertEqual(bir.count("data-id="), ilk.count("data-id="))
        self.assertNotIn("@KOK@", bir)


if __name__ == "__main__":
    unittest.main()
