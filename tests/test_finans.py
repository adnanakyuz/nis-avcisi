"""finans.py testleri (ek paket gerekmez, internete çıkmaz).

  python -m unittest discover -s tests -v
"""
import argparse, contextlib, datetime as dt, io, json, os, sys, tempfile, unittest
from unittest import mock

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, KOK)
import finans as F  # noqa: E402
import nis_avcisi as NA  # noqa: E402

SIMDI = dt.datetime(2026, 12, 24, 9, 0, tzinfo=dt.timezone.utc)


def video(vid, baslik, izlenme=900_000, kanal="K1", gun=3, sure="PT45S", dil="en", etiket=()):
    return dict(id=vid, snippet=dict(title=baslik, channelId=kanal, tags=list(etiket), defaultAudioLanguage=dil, thumbnails={},
                                     publishedAt=NA.tarih_str(SIMDI - dt.timedelta(days=gun)), liveBroadcastContent="none"),
                statistics=dict(viewCount=str(izlenme), likeCount=str(izlenme // 30), commentCount="10"),
                contentDetails=dict(duration=sure))


def kanal(kid, abone=5_000, ulke="US", gizli=False):
    return dict(id=kid, snippet=dict(title="Kanal " + kid, country=ulke, publishedAt="2024-01-01T00:00:00Z", thumbnails={}),
                statistics=dict(subscriberCount=str(abone), videoCount="50", viewCount="9000000", hiddenSubscriberCount=gizli),
                contentDetails=dict(relatedPlaylists=dict(uploads="UU" + kid)))


class SahteYT:
    def __init__(self, videolar, kanallar, arama_siniri=999):
        self.v, self.k = {x["id"]: x for x in videolar}, {x["id"]: x for x in kanallar}
        self.arama, self.sinir, self.harcanan = 0, arama_siniri, "test"

    def get(self, uc, maliyet=1, **p):
        if uc == "search":
            if self.arama >= self.sinir:
                raise NA.KotaBitti("doldu")
            self.arama += 1
            return dict(items=[dict(id=dict(videoId=i)) for i in self.v], nextPageToken="2")
        if uc == "playlistItems":
            return dict(items=[dict(contentDetails=dict(videoId=i)) for i, x in self.v.items()
                               if "UU" + x["snippet"]["channelId"] == p["playlistId"]])
        kaynak = self.v if uc == "videos" else self.k
        return dict(items=[kaynak[i] for i in p["id"].split(",") if i in kaynak])


def tara(videolar, kanallar=None, eski=None, **k):
    yt = SahteYT(videolar, kanallar or [kanal("K1")], **k)
    with mock.patch.object(NA, "turkceye", lambda l: {}), contextlib.redirect_stdout(io.StringIO()):
        return F.tara(NA, yt, eski, SIMDI), yt


class Suzgec(unittest.TestCase):
    def test_finans_olanlar(self):
        for b in ("How the Rich Avoid Taxes", "He Turned $500 Into an Empire", "Why Banks Want You in Debt",
                  "10 Jobs AI Will Replace First", "Is Social Security Running Out?"):
            self.assertTrue(F.finans_mi(b), b)

    def test_finans_olmayanlar(self):
        for b in ("Learn Guitar in 10 Minutes", "GTA 6 Money Glitch", "Best Cat Moments", "Casino Jackpot $1,000,000 Win",
                  "New AI Robot Dances", "Rich (Official Music Video)"):
            self.assertFalse(F.finans_mi(b), b)

    def test_ilk_gercek_taramada_sizanlar(self):
        for b in ("YE AI FUTURE MEIN JOBS KHA JAYEGA?🔥", "Layoff Due to AI 2027 TCS Infosys Impact Narayan Murthy Sir Advice",
                  "I Pretended to Be a Sandworm in an AI Job Interview", "Bro Asked AI for Help After AI Took His Job 😭",
                  "😂 How Companies Treat Employees After AI 🤖 | Corporate Life Be Like!", "Sheru Bhai's Son Becomes FLIPKART'S NewBoss",
                  "പുടിനൊപ്പം സെൽഫിയെടുത്ത 17-കാരൻ മലയാളി! AI Kid jobs"):
            self.assertFalse(F.finans_mi(b), b)
        for b in ("Social Security at 62 vs 70? I Ran the Numbers", "Anthropic Revealed Which Jobs AI Will Replace First In 2027",
                  '"Gold Will NEVER Make You Rich" - Warren Buffett #investing'):
            self.assertTrue(F.finans_mi(b), b)

    def test_tek_etiket_yetmez(self):
        self.assertFalse(F.finans_mi("A Strange Day", ["money"]))
        self.assertTrue(F.finans_mi("A Strange Day", ["personal finance", "investing"]))

    def test_yapay_zeka_etkisi(self):
        self.assertEqual(F.yz_etkisi("How AI Is Making Billionaires"), "arti")
        self.assertEqual(F.yz_etkisi("AI Will Replace These Jobs"), "eksi")
        self.assertEqual(F.yz_etkisi("The AI Economy Explained"), "karma")
        self.assertEqual(F.yz_etkisi("Who Wins When the AI Bubble Crashes"), "karma")
        self.assertFalse(F.yz_mi("Why Retail Is Dying"))  # "ai" kelime içinde sayılmaz


class Tarama(unittest.TestCase):
    def test_olcutler(self):
        v = [video("iyi", "How Banks Make Money"), video("buyuk", "How Banks Make Money", kanal="BUYUK"),
             video("gizli", "How Banks Make Money", kanal="GIZLI"), video("az", "How Banks Make Money", izlenme=20_000),
             video("hint", "How Banks Make Money", kanal="HINT"), video("hi", "Bank Money", dil="hi"),
             video("kedi", "Best Cat Moments"), video("oyun", "Roblox Money Glitch")]
        sonuc, _ = tara(v, [kanal("K1"), kanal("BUYUK", 5_000_000), kanal("GIZLI", gizli=True), kanal("HINT", ulke="IN")])
        self.assertEqual([x["id"] for x in sonuc["videolar"]], ["iyi"])
        self.assertEqual(sonuc["videolar"][0]["kat"], 180)

    def test_gunluk_arama_sayisi(self):
        _, yt = tara([video("a", "Money")])
        self.assertEqual(yt.arama, 40)  # genel tarama (~27, haftada bir +12) ile birlikte 100'ün altında kalmalı

    def test_kanal_finans_kanali_olmali(self):
        fin = [video(f"f{i}", f"Money Lesson {i}", kanal="FIN") for i in range(4)]
        karisik = [video("m0", "Money Trick", kanal="MIX")] + [video(f"m{i}", "Funny Cats", kanal="MIX") for i in range(1, 5)]
        sonuc, _ = tara(fin + karisik, [kanal("FIN"), kanal("MIX")])
        self.assertEqual([k["id"] for k in sonuc["kanallar"]], ["FIN"])
        self.assertEqual(sum(v["kanal_id"] == "FIN" for v in sonuc["videolar"]), 3)  # kanal başına en çok 3

    def test_kota_yarida_biterse_bulunan_kalir(self):
        sonuc, _ = tara([video("a", "How Banks Make Money")], arama_siniri=2)
        self.assertTrue(sonuc["yarim"])
        self.assertEqual(len(sonuc["videolar"]), 1)

    def test_hic_arama_yoksa_eski_veri(self):
        eski = dict(ts=(SIMDI - dt.timedelta(days=1)).isoformat(), videolar=[], kanallar=[], iz=1)
        self.assertEqual(tara([], eski=eski, arama_siniri=0)[0], eski)

    def test_30_gun_kurali(self):
        def eski(gun, veri_gun=1):
            return dict(ts=(SIMDI - dt.timedelta(days=veri_gun)).isoformat(), kanallar=[],
                        videolar=[dict(id="x", baslik="US Economy Money", konu="Ekonomi", ilk=(SIMDI - dt.timedelta(days=gun)).isoformat())])
        class Bos(SahteYT):
            def get(self, uc, maliyet=1, **p):
                return dict(items=[]) if uc == "search" else super().get(uc, maliyet, **p)
        yt = Bos([video("x", "US Economy Money")], [kanal("K1")])
        with mock.patch.object(NA, "turkceye", lambda l: {}), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(len(F.tara(NA, yt, eski(29), SIMDI)["videolar"]), 1)
            self.assertEqual(len(F.tara(NA, yt, eski(30), SIMDI)["videolar"]), 0)
        self.assertEqual(F.taze(eski(1, veri_gun=30), SIMDI), {})

    def test_ceviri_saklanir_eksik_yeniden_denenir(self):
        v = [dict(baslik="A", tr="Eski"), dict(baslik="B", tr="")]
        with mock.patch.object(NA, "turkceye", return_value={"B": "Yeni"}) as t:
            F.cevir_eksik(NA, v)
            t.assert_called_once_with(["B"])
        self.assertEqual([x["tr"] for x in v], ["Eski", "Yeni"])

    def test_gunde_bir_kez(self):
        self.assertTrue(F.bugun_tarandi(dict(ts="2026-12-24T08:30:00+00:00"), SIMDI))
        self.assertFalse(F.bugun_tarandi(dict(ts="2026-12-24T07:30:00+00:00"), SIMDI))  # kota 08:00 UTC'de yenilenir
        self.assertFalse(F.bugun_tarandi({}, SIMDI))


class Alanlar(unittest.TestCase):
    def test_alt_konu(self):
        for b, ad in (("Social Security at 62 vs 70?", "Social Security (ABD emekli maaşı)"),
                      ("The Exact IRA Balance Where RMDs Become a Problem", "Emeklilik hesapları (401k, IRA)"),
                      ("Retire at 55 NOW If You Answer YES", "Erken emeklilik"),
                      ("Anthropic Revealed Which Jobs AI Will Replace First", "Yapay zekâ ve işler"),
                      ("Gold Will NEVER Make You Rich - Warren Buffett", "Altın ve gümüş")):
            self.assertEqual(F.alt_konu(b, "Yatırım"), ad, b)
        self.assertEqual(F.alt_konu("A Strange Day", "Ekonomi"), "Enflasyon ve faiz")
        adlar = {ad for ad, _, _ in F.ALT_KONULAR}
        self.assertTrue(set(F.YEDEK_ALT.values()) <= adlar)
        self.assertEqual({k for k, _ in F.KONULAR} - set(F.YEDEK_ALT), set())

    def olc(self, veri, videolar, kanallar):
        yt = SahteYT(videolar, kanallar)
        with contextlib.redirect_stdout(io.StringIO()):
            F.alanlari_olc(NA, yt, veri, SIMDI)
        return yt

    def test_gunluk_sinir_ve_oncelik(self):
        veri = dict(videolar=[dict(baslik="Best Dividend Stocks", konu="Yatırım")])
        v, k = [video("a", "Money")], [kanal("K1")]
        self.assertEqual(self.olc(veri, v, k).arama, 10)
        self.assertIn("Hisse, fon ve temettü", veri["alanlar"])
        self.assertEqual(self.olc(veri, v, k).arama, 0)  # aynı gün ikinci kez ölçmez

    def test_kucuk_kanal_payi_ve_konu_disi(self):
        kucuk, dev = kanal("K1"), kanal("DEV", 9_000_000)
        veri = dict(videolar=[])
        self.olc(veri, [video("a", "Money A", 900_000), video("b", "Money B", 100_000, kanal="DEV"),
                        video("kedi", "Funny Cats", 90_000_000, kanal="DEV")], [kucuk, dev])
        f = next(iter(veri["alanlar"].values()))
        self.assertEqual((f["seviye"], f["pay"], f["toplam"]), ("bos", .9, 1_000_000))
        veri = dict(videolar=[])
        self.olc(veri, [video("a", "Money A", 100_000), video("b", "Money B", 900_000, kanal="DEV")], [kucuk, dev])
        self.assertEqual(next(iter(veri["alanlar"].values()))["seviye"], "doymus")

    def test_kartlarda_isaret(self):
        veri = tara([video("a", "Social Security Money Rules"), video("b", "Best Dividend Stocks")])[0]
        veri["alanlar"] = {"Social Security (ABD emekli maaşı)": dict(seviye="bos", pay=.7, buyuk=1, toplam=2e6, ts=SIMDI.isoformat())}
        h = F.bolum_html(NA, veri, SIMDI)
        self.assertIn("Boş ve dolu alanlar", h)
        self.assertEqual(h.count('data-alan="bos"'), 1)
        self.assertIn("Ölçüm sırada", h)

    def test_sadece_finans_diger_bolumlere_dokunmaz(self):
        with tempfile.TemporaryDirectory() as d:
            a = argparse.Namespace(bolge="", konular=[], gun=14, max_kanal_yasi=365, max_abone=1, max_video=1, min_izlenme=1, site=d)
            yol = os.path.join(d, "index.html")
            NA.rapor([], [], a, yol, "test")
            with open(yol, encoding="utf-8") as f:
                once = f.read()
            veri = tara([video("a", "How Banks Make Money")])[0]
            with mock.patch.object(NA, "finans_guncelle", return_value=veri), contextlib.redirect_stdout(io.StringIO()):
                NA.sadece_finans(a, mock.Mock(harcanan="0"))
            with open(yol, encoding="utf-8") as f:
                sonra = f.read()
        self.assertIn("How Banks Make Money", sonra)
        bol = lambda h: (h[:h.index('<section id="finans">')], h[h.index("</section>", h.index('<section id="finans">')):])
        self.assertEqual(bol(once), bol(sonra))


class Ceviri(unittest.TestCase):
    def setUp(self):
        NA.CEVIRI_HAFIZA.clear()
        self.addCleanup(NA.CEVIRI_HAFIZA.clear)

    def test_hafiza_ve_yedek(self):
        with mock.patch.object(NA, "cevir", side_effect=lambda m, h: "Bir" if m == "One" else ""), \
                mock.patch.object(NA, "CEVIRI_YEDEK", True), \
                mock.patch.object(NA, "yedek_cevir", return_value={"Two": "İki"}) as y:
            self.assertEqual(NA.turkceye(["One", "Two", "Three"]), {"One": "Bir", "Two": "İki"})
            y.assert_called_once_with(["Two", "Three"])
        with mock.patch.object(NA, "cevir") as c:
            self.assertEqual(NA.turkceye(["One", "Two"]), {"One": "Bir", "Two": "İki"})
            c.assert_not_called()

    def test_yedek_ust_uste_hatada_durur(self):
        with mock.patch.object(NA.urllib.request, "urlopen", side_effect=OSError) as u, mock.patch.object(NA, "YEDEK_SINIR", 4500):
            self.assertEqual(NA.yedek_cevir([f"metin {i}" for i in range(10)]), {})
            self.assertEqual(u.call_count, 3)

    def test_30_gunden_eski_ceviri_silinir(self):
        gun = lambda n: (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=n)).date().isoformat()
        with tempfile.TemporaryDirectory() as d:
            NA.json_yaz(os.path.join(d, "ceviri.json"), {"yeni": ["y", gun(29)], "eski": ["e", gun(30)]})
            NA.ceviri_hafiza_yukle(d)
        self.assertEqual(list(NA.CEVIRI_HAFIZA), ["yeni"])

    def test_turkce_ustte_orijinal_altta(self):
        h = NA.baslik_html("The <b>", "Türkçe")
        self.assertLess(h.index("Türkçe"), h.index("The &lt;b&gt;"))
        self.assertNotIn("ceviri", NA.baslik_html("The", ""))


class Sayfa(unittest.TestCase):
    def test_bos(self):
        self.assertIn("İlk finans taraması", F.bolum_html(NA, {}, SIMDI))

    def test_bolum(self):
        v = [video("arti", "How AI Is Making Billionaires"), video("eksi", "AI Will Replace These Bank Jobs"),
             video("xss", "Money <script>alert(1)</script>"), video("kedi", "Best Cat Moments")]
        h = F.bolum_html(NA, tara(v)[0], SIMDI)
        self.assertNotIn("<script>", h)
        self.assertNotIn("Cat Moments", h)
        self.assertLess(h.index("🟢 Artıları"), h.index("watch?v=arti"))
        self.assertLess(h.index("🔴 Eksileri"), h.index("watch?v=eksi"))
        self.assertEqual(h.count("<article"), h.count("</article>"))

    def test_sekme_ana_sayfada(self):
        with tempfile.TemporaryDirectory() as d:
            a = argparse.Namespace(bolge="", konular=[], gun=14, max_kanal_yasi=365, max_abone=1, max_video=1, min_izlenme=1,
                                   finans_veri=tara([video("a", "How Banks Make Money")])[0])
            yol = os.path.join(d, "s", "index.html")
            NA.rapor([], [], a, yol, "test")
            with open(yol, encoding="utf-8") as f:
                h = f.read()
        self.assertEqual(h.count('<section id="finans">'), 1)
        self.assertIn('data-b="finans"', h)
        for b in ("bugun", "kanallar", "sira-disi", "evergreen", "trendler", "benim"):  # eski sekmeler duruyor
            self.assertIn(f'<section id="{b}">', h)

    def test_finans_hatasi_taramayi_durdurmaz(self):
        with tempfile.TemporaryDirectory() as d, contextlib.redirect_stdout(io.StringIO()):
            with mock.patch.object(F, "tara", side_effect=ValueError("bozuk")):
                self.assertEqual(NA.finans_guncelle(None, argparse.Namespace(site=d)), {})
            json.dump(dict(ts=dt.datetime.now(dt.timezone.utc).isoformat(), videolar=[]),
                      open(os.path.join(d, "finans.json"), "w"))
            with mock.patch.object(F, "tara") as t:
                NA.finans_guncelle(None, argparse.Namespace(site=d))
                t.assert_not_called()  # aynı gün ikinci tarama kota harcamaz


if __name__ == "__main__":
    unittest.main()
