"""Finans bölümü: az abonesi olduğu halde patlamış İngilizce finans videoları ve kanalları → site/finans.json ve 💰 Finans sekmesi.

Genel taramadan ayrıdır: kanal yaşı sınırı yoktur, konular finans kanalına göre seçilmiştir ve her sonuç "gerçekten finans mı"
süzgecinden geçer. Günde bir kez çalışır (YouTube gününe göre): 8 konu × 5 arama = 40 arama + ~100 birim,
artı boş/dolu alan ölçümü için en çok 10 arama.
Yapay zekânın paraya etkisi ayrı bir alandır: artılar ve eksiler başlıktaki kelimelere göre ayrılır.
nis_avcisi.py doğrudan çalıştırıldığı için modülü (na) parametre olarak alır; içe aktarmak ikinci bir kopya oluştururdu.
"""
import argparse
import datetime as dt
import html
import math
import re

import gorunum

YZ_KONU = "Yapay zekâ ve para"
# (Konu adı, YouTube sorgusu); aynı konu birden çok sorguyla aranabilir.
# Sorgu biçimi: Konu adı → YouTube sorgusu ("|" = veya). Konular 40–70 yaş, varlıklı, ABD ağırlıklı izleyiciye göre seçildi.
KONULAR = [
    ("Para hikâyeleri", "how he made millions|billionaire story|business empire story|richest man|millionaire story"),
    ("Zenginlerin yöntemi", "how the rich avoid taxes|generational wealth|how the wealthy|family office|trust fund explained"),
    ("Para nasıl işler", "how money works|how banks make money|where your money goes|why is it so expensive|how companies make money"),
    ("Ekonomi", "us economy explained|inflation explained|national debt|recession|what if the dollar collapses"),
    (YZ_KONU, "ai making money|ai investing|ai stocks|ai billionaire|ai in finance|ai business"),            # artılar
    (YZ_KONU, "ai replacing jobs|ai bubble|ai layoffs|ai stock market crash|ai economy|jobs ai will replace"),  # eksiler
    ("Yatırım", "stock market explained|gold price|warren buffett|real estate investing|index funds"),
    ("Emeklilik ve miras", "retirement planning|social security|401k|estate planning|inheritance money"),
]
# (en eski gün, en yeni gün, YouTube süre süzgeci, sayfa): Shorts ağırlıklı. İlk sayfaları büyük kanallar
# doldurduğu için yeni Shorts'larda ikinci sayfaya da bakılır (her sayfa 1 arama).
PENCERELER = [(5, 0, "short", 2), (14, 5, "short", 1), (30, 14, "short", 1), (30, 0, "medium", 1)]

MAX_ABONE = 100_000
MIN_IZLENME = 30_000
MIN_KAT = 3            # izlenme / abone: "az abone ama patlamış"
SAKLA_GUN = 30         # YouTube kuralı: API verisi 30 günden uzun saklanmaz
MIN_FINANS_PAYI = 0.5  # bir kanalın "finans kanalı" sayılması için son videolarının en az yarısı finans olmalı
MIN_KANAL_NORMALI = 5_000  # "küçük ama çok izlenen" kanal: sıradan videosu da en az bu kadar izlenmeli
INCELENECEK_KANAL = 40
OLCUM_GUNLUK = 10      # günde en çok bu kadar alt konunun boş/dolu durumu ölçülür (her biri 1 arama)
OLCUM_GECERLI = 7      # ölçüm kaç gün geçerli

# Boş/dolu ölçülen alt konular: (Türkçe adı, YouTube sorgusu, başlıkta aranan kelimeler). İlk uyan geçerlidir, özelden genele.
ALT_KONULAR = [(ad, q, re.compile(r"\b(?:" + k + r")\b", re.I)) for ad, q, k in [
    ("Social Security (ABD emekli maaşı)", "social security benefits", r"social security|ssi|ssdi"),
    ("Emeklilik hesapları (401k, IRA)", "401k ira retirement account", r"401\(?k\)?|ira|iras|roth|rmds?"),
    ("Ömür boyu gelir (annuity)", "annuities retirement income", r"annuit(?:y|ies)|pensions?"),
    ("Miras ve servet aktarımı", "estate planning inheritance trust", r"inherit\w*|estate planning|trusts?|trust funds?|generational|spouse|heirs?|wills|living will|last will"),
    ("Erken emeklilik", "can i retire early", r"retire (?:now|early|at \d+)|early retire\w*|enough to retire|fire movement"),
    ("Emeklilik planı", "retirement planning mistakes", r"retire\w*"),
    ("Yapay zekâ ve işler", "ai replacing jobs", r"(?:ai|robots?|automation|chatgpt)\b.*\b(?:jobs?|work(?:ers?)?|careers?|layoffs?|laid off|fired)|(?:jobs?|workers?|careers?|layoffs?)\b.*\b(?:ai|robots?|automation)"),
    ("Yapay zekâ balonu ve hisseleri", "ai bubble ai stocks", r"(?:ai|nvidia|openai)\b.*\b(?:bubble|crash|stocks?|invest\w*|billions?|trillions?)|bubble\b.*\bai"),
    ("Yapay zekâyla para kazanma", "make money with ai business", r"ai|a\.i\.|artificial intelligence|chatgpt|openai|nvidia"),
    ("Zenginlerin vergi yöntemleri", "how the rich avoid taxes", r"tax(?:es|ed)?|irs|loopholes?"),
    ("Altın ve gümüş", "gold price investing", r"gold|silver"),
    ("Warren Buffett", "warren buffett advice", r"buffett|munger|berkshire"),
    ("Konut ve gayrimenkul", "real estate housing market explained", r"real estate|housing|home prices?|mortgages?|landlords?|rent"),
    ("Dolar ve ekonomik çöküş", "dollar collapse national debt", r"dollar collapse|national debt|dollars? (?:is|will|could)|collapse\w*|brics|reserve currency"),
    ("Enflasyon ve faiz", "inflation interest rates explained", r"inflation|interest rates?|fed|federal reserve|prices"),
    ("Durgunluk ve borsa çöküşü", "recession stock market crash", r"recession|depression|crash\w*"),
    ("Hisse, fon ve temettü", "index funds dividends stocks", r"stocks?|index funds?|etfs?|dividends?|s&p|portfolio|invest\w*|wall street"),
    ("Bankalar ve kredi kartları", "how banks make money", r"banks?|banking|bankers?|credit|loans?|debt"),
    ("Dolandırıcılık ve büyük iflaslar", "biggest financial fraud story", r"scams?|fraud\w*|ponzi|bankrupt\w*|heist"),
    ("Şirket hikâyeleri", "how company makes money business story", r"company|companies|brands?|business(?:es)?|startup|ceo"),
    ("Milyarder hikâyeleri", "billionaire story empire", r"billionaires?|empire|tycoon|richest|billion|billions"),
    ("Milyoner alışkanlıkları", "millionaire habits wealth", r"millionaires?|wealthy|wealth|rich|net worth"),
    ("Maaş, bütçe ve birikim", "budgeting saving money tips", r"salary|salaries|income|budget\w*|sav(?:e|ing|ings)|frugal|paycheck|wages?"),
]]
# Başlıktan alt konu çıkmazsa ana konunun en yakın alt konusu.
YEDEK_ALT = {"Para hikâyeleri": "Milyarder hikâyeleri", "Zenginlerin yöntemi": "Milyoner alışkanlıkları",
             "Para nasıl işler": "Bankalar ve kredi kartları", "Ekonomi": "Enflasyon ve faiz", YZ_KONU: "Yapay zekâyla para kazanma",
             "Yatırım": "Hisse, fon ve temettü", "Emeklilik ve miras": "Emeklilik planı", "Diğer finans": "Milyoner alışkanlıkları"}
ALAN = {"bos": ("bos", "🟢 Boş alan", "küçük kanala yer var"), "orta": ("orta", "🟡 Orta alan", "girilebilir, rakip var"),
        "doymus": ("doymus", "🔴 Dolu alan", "büyük kanallar tutmuş"), "dusuk": ("dusuk", "⚪ Talep az", "pek izlenmiyor")}

FINANS = re.compile(
    r"\b(?:money|cash|wealth(?:y)?|rich(?:est|er)?|millions?|billions?|trillions?|millionaires?|billionaires?|financ(?:e|es|ial|ially)|"
    r"invest(?:ing|ors?|ments?|ed|s)?|stocks?|stock market|wall street|dividends?|index funds?|etfs?|bonds?|econom(?:y|ic|ics|ist)|"
    r"inflation|recession|tax(?:es|ed)?|irs|banks?|banking|bankers?|debt|loans?|mortgages?|credit|interest rates?|federal reserve|"
    r"dollars?|currency|gold price|gold bars?|salary|salaries|income|wages?|profits?|revenue|net worth|bankrupt(?:cy)?|"
    r"real estate|landlords?|retire(?:d|ment|es)?|401k|401\(k\)|roth|ira|social security|pension|inheritance|estate planning|"
    r"trust funds?|buffett|entrepreneurs?|business(?:es)?|savings?|budget(?:ing)?|frugal|assets?|tariffs?|crypto|bitcoin)\b"
    r"|[$€£]\s?\d", re.I)
# Finans kelimesi geçse de finans içeriği olmayanlar (oyun, müzik, şaka, kumar) ve kanala uymayan "kolay para" vaatleri.
HARIC = re.compile(
    r"\b(?:gta|roblox|minecraft|fortnite|free fire|pubg|gameplay|gaming|monopoly go|brainrot|lyrics?|official (?:music )?video|remix|"
    r"freestyle|type beat|karaoke|prank|casino|slots?|jackpot|lottery|scratch(?:ers| off)|gambling|betting|forex signals?|"
    r"binary options?|manifest(?:ing|ation)?|money spell|law of attraction|asmr|anime|manhwa|k-?drama|bollywood|"
    # şaka / skeç
    r"funny|comedy|memes?|skits?|be like|bro|pretended|job interview|parody)\b|[😂🤣]", re.I)
# İngilizce etiketli ama Hindistan pazarına yönelik (Hinglish) içerik: Mr. Wealth'in ABD izleyicisine uymaz.
HINT = re.compile(
    r"\b(?:bhai|mein|kaise|kya|hai|nahi|paisa|jayega|crores?|lakhs?|rupees?|rs|sir|raj|shamani|hindi|tamil|telugu|kerala|"
    r"india(?:n|'s)?|tcs|infosys|flipkart|nifty|sensex|upi|sip|ambani|adani|zerodha)\b|₹", re.I)


def uygun_baslik(baslik):
    return not (HARIC.search(baslik) or HINT.search(baslik)) and ingilizce_mi(baslik, "")


YZ = re.compile(r"\b(?:ai|a\.i\.|artificial intelligence|chatgpt|openai|anthropic|nvidia|robots?|automation)\b", re.I)
IS = re.compile(r"\b(?:jobs?|careers?|workers?|layoffs?|laid off|employees?|unemployment)\b", re.I)
YZ_EKSI = re.compile(r"\b(?:replac(?:e|es|ed|ing)|los(?:e|es|ing|t)|loss(?:es)?|crash(?:es|ing)?|bubble|collaps(?:e|es|ing)|risks?|risky|"
                     r"dangers?|dangerous|layoffs?|laid off|fired|unemployment|warn(?:s|ing|ed)?|scams?|fraud|destroy(?:s|ing|ed)?|"
                     r"kill(?:s|ing|ed)?|threat(?:s|ens)?|gone|disappear(?:s|ing)?|worst|debt|bankrupt(?:cy)?|fears?|problem)\b", re.I)
YZ_ARTI = re.compile(r"\b(?:mak(?:e|es|ing)|made|earn(?:s|ed|ing)?|profits?|grow(?:s|th|ing)?|opportunit(?:y|ies)|rich(?:er|est)?|"
                     r"millionaires?|billionaires?|sav(?:e|es|ing)|boom(?:s|ing)?|boost(?:s|ing)?|best|wins?|winners?|soar(?:s|ing)?|"
                     r"new jobs|gains?|success(?:ful)?|built|smarter)\b", re.I)


def yz_mi(baslik):
    return bool(YZ.search(baslik))


def yz_etkisi(baslik):
    """Yapay zekâ videosunun anlattığı yön: "arti", "eksi" ya da "karma". Sadece başlığa bakan kaba bir ayrımdır."""
    arti, eksi = bool(YZ_ARTI.search(baslik)), bool(YZ_EKSI.search(baslik))
    return "karma" if arti == eksi else ("arti" if arti else "eksi")


def finans_mi(baslik, etiketler=()):
    """Başlık esas alınır; başlıkta finans kelimesi yoksa en az 2 finans etiketi aranır.
    Yapay zekâ + iş/meslek de sayılır: insanların gelirine etkisi bu bölümün konusudur."""
    if not uygun_baslik(baslik) or HARIC.search(" ".join(etiketler)):
        return False
    if yz_mi(baslik) and IS.search(baslik):
        return True
    return bool(FINANS.search(baslik)) or sum(bool(FINANS.search(t)) for t in etiketler) >= 2


def ingilizce_mi(baslik, dil):
    if dil and not dil.lower().startswith("en"):
        return False
    harfler = [h for h in baslik if h.isalpha()]
    return bool(harfler) and sum(h.isascii() for h in harfler) / len(harfler) > 0.95


def youtube_gunu(t):
    """Kota Pasifik saatiyle gece yarısı yenilenir. Yaz saatinde 1 saatlik sapma günde bir kez sınırını bozmaz."""
    return (t - dt.timedelta(hours=8)).date().isoformat()


def taze(veri, simdi):
    """30 günden eski kayıt hiçbir koşulda gösterilmez ve saklanmaz."""
    ts = (veri or {}).get("ts")
    if not ts or (simdi - dt.datetime.fromisoformat(ts)).days >= SAKLA_GUN:
        return {}
    # Süzgeç sonradan sıkılaşırsa eski kayıtlar da yeni kurala uyar.
    return dict(veri, videolar=[v for v in veri.get("videolar", []) if uygun_baslik(v.get("baslik", ""))])


def bugun_tarandi(veri, simdi):
    return bool(veri.get("ts")) and youtube_gunu(dt.datetime.fromisoformat(veri["ts"])) == youtube_gunu(simdi)


def alt_konu(baslik, konu):
    return next((ad for ad, _, k in ALT_KONULAR if k.search(baslik)), YEDEK_ALT.get(konu, "Milyoner alışkanlıkları"))


def alanlari_olc(na, yt, veri, simdi):
    """Alt konuların boş/dolu durumu: ABD'de son 30 günün en çok izlenen finans videolarında izlenmenin ne kadarı küçük
    (en çok 100K abone) kanallara gidiyor? Önce listedeki videoların konuları, sonra en eski ölçülenler."""
    gecerli = {ad: f for ad, f in veri.get("alanlar", {}).items()
               if (simdi - dt.datetime.fromisoformat(f["ts"])).days < OLCUM_GECERLI}
    veri["alanlar"] = gecerli
    hak = OLCUM_GUNLUK - sum(youtube_gunu(dt.datetime.fromisoformat(f["ts"])) == youtube_gunu(simdi) for f in gecerli.values())
    sayi = {}
    for v in veri.get("videolar", []):
        ad = alt_konu(v["baslik"], v["konu"])
        sayi[ad] = sayi.get(ad, 0) + 1
    sira = sorted((x for x in ALT_KONULAR if x[0] not in gecerli), key=lambda x: -sayi.get(x[0], 0))[:max(hak, 0)]
    if not sira:
        return
    a = argparse.Namespace(bolge="US", dil="en", max_kanal_yasi=10 ** 6, max_abone=MAX_ABONE)
    olcum = na.firsat_olc(yt, a, [q for _, q, _ in sira], uygun=finans_mi)
    for ad, q, _ in sira:
        if q in olcum:
            gecerli[ad] = dict(olcum[q], ts=simdi.isoformat(timespec="seconds"))
    print(f"Finans alanları: {len(olcum)} yeni ölçüm, toplam {len(gecerli)}/{len(ALT_KONULAR)}.")


def _video(na, v, c, konu, simdi):
    """API yanıtından tek video kaydı; ölçütlere uymuyorsa None."""
    sn, st, cs = v["snippet"], v.get("statistics", {}), c.get("statistics", {})
    baslik, etiketler = sn["title"], sn.get("tags", [])[:15]
    dil = sn.get("defaultAudioLanguage") or sn.get("defaultLanguage") or ""
    ulke = c["snippet"].get("country", "")
    izl = int(st.get("viewCount", 0))
    if cs.get("hiddenSubscriberCount") or sn.get("liveBroadcastContent", "none") != "none":
        return None  # abone gizliyse "az abone" kanıtlanamaz
    abone = int(cs.get("subscriberCount", 0))
    kat = izl / max(abone, 100)
    if izl < MIN_IZLENME or abone > MAX_ABONE or kat < MIN_KAT:
        return None
    if not ingilizce_mi(baslik, dil) or na.kazanc_seviyesi(ulke, "en") in ("dusuk", "cok_dusuk"):
        return None
    if not finans_mi(baslik, etiketler) or c["snippet"]["title"].endswith((" - Topic", "VEVO")):
        return None
    if "likeCount" in st and izl >= 50_000 and (int(st["likeCount"]) + int(st.get("commentCount", 0))) / izl < 0.0015:
        return None  # reklamla şişmiş
    if yz_mi(baslik):
        konu = YZ_KONU
    elif konu == YZ_KONU:
        konu = "Diğer finans"  # yapay zekâ aramasında çıktı ama konusu yapay zekâ değil
    saat = max((simdi - na.zaman(sn["publishedAt"])).total_seconds() / 3600, 1)
    return dict(id=v["id"], baslik=baslik, kapak=sn.get("thumbnails", {}).get("medium", {}).get("url", ""),
                kanal=c["snippet"]["title"], kanal_id=c["id"], ulke=ulke, abone=abone, izlenme=izl, kat=round(kat, 1),
                saatlik=round(izl / saat), yayin_ts=sn["publishedAt"], konu=konu,
                etki=yz_etkisi(baslik) if konu == YZ_KONU else "",
                sure=na.sure_sn(v.get("contentDetails", {}).get("duration")))


def puan(v):
    return math.log10(v["izlenme"] + 1) + math.log10(v["kat"] + 1) + .7 * math.log10(v["saatlik"] + 1)


def _getir(yt, uc, ids, part):
    sonuc = {}
    ids = list(ids)
    for i in range(0, len(ids), 50):
        for x in yt.get(uc, 1, part=part, id=",".join(ids[i:i + 50])).get("items", []):
            sonuc[x["id"]] = x
    return sonuc


def _kanallari_incele(na, yt, videolar, kanallar, simdi):
    """Kanal başına ~2 birim: son 30 yüklemesinden kanalın normali (medyan) ve finans payı."""
    en_iyi = {}
    for v in sorted(videolar, key=lambda v: -puan(v)):
        en_iyi.setdefault(v["kanal_id"], v)
    liste = []
    for kid, v in list(en_iyi.items())[:INCELENECEK_KANAL]:
        c = kanallar.get(kid)
        if not c:
            continue
        try:
            son = na.kanal_videolari(yt, c, en_fazla=30)[-30:]
        except na.ApiHatasi:
            continue
        if len(son) < 3:
            continue
        pay = sum(finans_mi(x["baslik"], x["etiketler"]) for x in son) / len(son)
        normal = round(na.orta_deger([x["izl"] for x in son]))
        for x in videolar:
            if x["kanal_id"] == kid:
                x["normal"] = normal
        if pay < MIN_FINANS_PAYI or normal < MIN_KANAL_NORMALI:
            continue
        liste.append(dict(
            id=kid, ad=v["kanal"], ulke=v["ulke"], abone=v["abone"],
            kapak=c["snippet"].get("thumbnails", {}).get("default", {}).get("url", ""),
            yas_gun=(simdi - na.zaman(c["snippet"]["publishedAt"])).days,
            video_sayisi=int(c.get("statistics", {}).get("videoCount", 0)), normal=normal, finans_payi=round(pay, 2),
            son30=sum((simdi - x["ts"]).days < 30 for x in son), shorts=sum(x["sure"] <= 180 for x in son) / len(son) > .5,
            en_iyi=v["id"], konu=v["konu"]))
    # Tek seferlik şansla değil düzenli izlenen kanal üstte: normali abonesine göre yüksek olan.
    liste.sort(key=lambda k: -(k["normal"] / max(k["abone"], 100)))
    return liste


def cevir_eksik(na, videolar):
    """Ücretsiz çeviri servisi bazı günler GitHub'a yanıt vermiyor: çevrilen başlık saklanır, eksikler her taramada
    yeniden denenir."""
    eksik = [v for v in videolar if not v.get("tr")]
    tr = na.turkceye([v["baslik"] for v in eksik]) if eksik else {}
    for v in eksik:
        v["tr"] = tr.get(v["baslik"], "")


def tara(na, yt, eski=None, simdi=None):
    """Günlük finans taraması. Önceki günlerin bulduğu videolar da (en çok 30 gün) güncel sayılarıyla listede kalır.
    Kota ortada biterse elde ne varsa onunla döner; hiç arama yapılamadıysa eski veriyi aynen geri verir."""
    simdi = simdi or dt.datetime.now(dt.timezone.utc)
    eski = taze(eski, simdi)
    kaynak, arama, yarim = {}, 0, False
    for konu, q in KONULAR:
        for bas, bit, sure, sayfa in PENCERELER:
            token = None
            for _ in range(sayfa):
                try:
                    r = yt.get("search", 100, part="id", type="video", order="viewCount", q=q, relevanceLanguage="en",
                               regionCode="US", videoDuration=sure, maxResults=50, pageToken=token,
                               publishedAfter=na.tarih_str(simdi - dt.timedelta(days=bas)),
                               publishedBefore=na.tarih_str(simdi - dt.timedelta(days=bit)) if bit else None)
                except na.ApiHatasi:
                    break
                except na.KotaBitti:
                    yarim = True
                    break
                arama += 1
                for i in r.get("items", []):
                    vid = i.get("id", {}).get("videoId")
                    if vid:
                        kaynak.setdefault(vid, konu)
                token = r.get("nextPageToken")
                if not token:
                    break
            if yarim:
                break
        if yarim:
            break
    if not arama:
        return eski
    onceki = {v["id"]: v for v in eski.get("videolar", [])
              if (simdi - dt.datetime.fromisoformat(v["ilk"])).days < SAKLA_GUN}
    for vid, v in onceki.items():
        kaynak[vid] = v["konu"]
    try:
        videolar = _getir(yt, "videos", kaynak, "snippet,statistics,contentDetails")
        kanallar = _getir(yt, "channels", {v["snippet"]["channelId"] for v in videolar.values()},
                          "snippet,statistics,contentDetails")
    except (na.KotaBitti, na.ApiHatasi):
        return eski
    ts = simdi.isoformat(timespec="seconds")
    liste = []
    for vid, v in videolar.items():
        c = kanallar.get(v["snippet"]["channelId"])
        x = c and _video(na, v, c, kaynak[vid], simdi)
        if x:
            x["ilk"] = onceki[vid]["ilk"] if vid in onceki else ts
            liste.append(x)
    liste.sort(key=lambda v: -puan(v))
    adet, tekil = {}, []
    for v in liste:  # tek kanal listeyi doldurmasın
        if adet.get(v["kanal_id"], 0) < 3:
            adet[v["kanal_id"]] = adet.get(v["kanal_id"], 0) + 1
            tekil.append(v)
    tekil = tekil[:80]
    try:
        kanal_listesi = _kanallari_incele(na, yt, tekil, kanallar, simdi)
    except na.KotaBitti:
        yarim, kanal_listesi = True, eski.get("kanallar", [])
    for v in tekil:
        v["tr"] = onceki.get(v["id"], {}).get("tr", "")
    cevir_eksik(na, tekil)
    print(f"Finans: {arama} arama, {len(kaynak)} video bakıldı → {len(tekil)} patlayan video, {len(kanal_listesi)} kanal.")
    return dict(surum=1, ts=ts, yarim=yarim, videolar=tekil, kanallar=kanal_listesi, alanlar=eski.get("alanlar", {}))


# ---------- sayfa ----------
def _gun_once(na, iso, simdi):
    g = (simdi - na.zaman(iso)).days
    return "bugün" if g < 1 else f"{g} gün önce"


def bolum_html(na, veri, simdi=None):
    """💰 Finans sekmesi. İçinde yalnızca finans süzgecinden geçmiş video ve kanallar bulunur."""
    e, kisa = html.escape, na.kisa
    simdi = simdi or dt.datetime.now(dt.timezone.utc)
    videolar, kanallar = (veri or {}).get("videolar", []), (veri or {}).get("kanallar", [])
    bas = ('<section id="finans"><h2>💰 Finans</h2><p class="alt-baslik">Sadece finans. Abonesi az olduğu halde patlayan '
           'İngilizce videolar ve kanallar: konusu kanıtlanmış demektir.</p>')
    if not videolar:
        return bas + '<p class="bos-not">İlk finans taraması bir sonraki genel taramada yapılacak.</p></section>'
    ts = dt.datetime.fromisoformat(veri["ts"])

    # Hangi finans konusu şu an tutuyor?
    ozet = {}
    for v in videolar:
        ozet.setdefault(v["konu"], []).append(v)
    sirali = sorted(ozet.items(), key=lambda x: -sum(v["izlenme"] for v in x[1]))
    konu_html = "".join(
        f'<li><b>{e(k)}</b> · {len(l)} patlayan video · toplam {kisa(sum(v["izlenme"] for v in l))} izlenme</li>' for k, l in sirali)

    alanlar = veri.get("alanlar", {})

    def alan_serit(ad):
        """Video ve kanal kartının altındaki yuvarlak işaret: bu alanda yürünür mü?"""
        f = alanlar.get(ad)
        if not f:
            return f'<div class="alan"><span><b>{e(ad)}</b><span class="fr">⏳ Ölçüm sırada</span></span></div>'
        cls, etiket, not_ = ALAN[f["seviye"]]
        return (f'<div class="alan"><span><b>{e(ad)}</b><span class="fr {cls}" title="{not_}">{etiket}</span></span>'
                f'{gorunum.odul_html(f)}</div>')

    def alan_seviye(ad):
        return alanlar.get(ad, {}).get("seviye", "")

    oncelik = {"bos": 0, "orta": 1, "doymus": 2, "dusuk": 3}
    alan_satir = "".join(
        f'<div class="al-satir"><div class="al-ic"><div class="al-ad"><b>{e(ad)}</b><span class="fr {ALAN[f["seviye"]][0]}">'
        f'{ALAN[f["seviye"]][1]}</span></div><div class="cubuk-yol {f["seviye"]}"><i style="width:{round(f["pay"] * 100)}%"></i></div>'
        f'<span class="kucuk">İzlenmenin %{round(f["pay"] * 100)} kadarı küçük kanallarda, toplam {kisa(f["toplam"])}</span></div>'
        f'{gorunum.odul_html(f)}</div>'
        for ad, f in sorted(alanlar.items(), key=lambda x: (oncelik[x[1]["seviye"]], -x[1]["pay"])))
    alan_html = ('<h2>Boş ve dolu alanlar</h2><p class="alt-baslik">Çubuk uzadıkça küçük kanallara daha çok yer var. '
                 'Yeşil: girilebilir. Sarı: rakip var ama yer var. Kırmızı: izlenmeyi büyük kanallar alıyor.</p>'
                 f'<div class="kart alanlar">{alan_satir}</div><p class="kucuk">Mr. Wealth coin\'i boş ve çok izlenen alanı (son 30 günde '
                 f'2M+), banknotu en güçlü fırsatı (5M+ ve küçük kanal payı %60+) gösterir; kesin kazanç sözü değildir. '
                 f'{len(alanlar)}/{len(ALT_KONULAR)} alan ölçüldü, her gün en çok {OLCUM_GUNLUK} alan ölçülür, ölçüm {OLCUM_GECERLI} gün geçerli.</p>'
                 ) if alanlar else ""

    def vitrin():
        """Günün fırsatı: para ödülü alan en güçlü alan ve o alanda patlamış örnek video."""
        ornek = {}
        for v in videolar:
            ornek.setdefault(alt_konu(v["baslik"], v["konu"]), v)
        adaylar = [(gorunum.odul(f) == "not", ad in ornek, f["pay"] * math.log10(f["toplam"]), ad)
                   for ad, f in alanlar.items() if gorunum.odul(f)]
        if not adaylar:
            return ""
        ad = max(adaylar)[3]
        f, v = alanlar[ad], ornek.get(ad)
        ek = (f' Örneğin {kisa(v["abone"])} aboneli {na.kanal_ad(v["kanal_id"], v["kanal"])}, tek videoyla {kisa(v["izlenme"])} izlendi.' if v else "")
        dugme_v = (f'<a class="gir" href="{na.video_link(v["id"])}" target="_blank" rel="noopener">Örnek videoyu aç</a>' if v else "")
        return (f'<div class="firsat">{gorunum.odul_html(f, sinif="para")}<div class="metin-ic"><span class="ust">Günün fırsatı</span>'
                f'<h3>{e(ad)}</h3><p>Son 30 günde bu konudaki izlenmenin %{round(f["pay"] * 100)} kadarı küçük kanallara gitti.{ek}</p>'
                f'{dugme_v}</div></div>')

    dugme = '<button class="filtre{}" type="button" data-ff="{}">{}</button>'
    filtreler = ('<div class="filtreler" id="finans-filtre">' + dugme.format(" secili", "hepsi", "Hepsi")
                 + dugme.format("", "bos", "🟢 Boş alanlar") + dugme.format("", "yeni", "🆕 Bugün bulunan") + dugme.format("", "kisa", "📱 Shorts")
                 + dugme.format("", "uzun", "🎬 Uzun video")
                 + "".join(dugme.format("", e(k), e(k)) for k, _ in sirali) + "</div>")

    # Yapay zekânın paraya etkisi: artılar ve eksiler yan yana, her birinden en güçlü 5 video.
    yz = [v for v in videolar if v["konu"] == YZ_KONU]

    def yz_kutu(etki, baslik):
        l = [v for v in yz if v["etki"] == etki][:5]
        satirlar = "".join(
            f'<li><a href="{na.video_link(v["id"])}" target="_blank" rel="noopener"><b>{e(v.get("tr") or v["baslik"])}</b></a>'
            f'<span class="kucuk">{kisa(v["abone"])} aboneyle {kisa(v["izlenme"])} izlenme · {na.kanal_ad(v["kanal_id"], v["kanal"])}</span></li>' for v in l)
        return (f'<article class="kart bolum"><h3>{baslik}</h3>'
                + (f'<ul class="satirlar">{satirlar}</ul>' if l else '<p class="bos-not">Bu taramada çıkmadı.</p>') + '</article>')

    yz_html = ('<h2>🤖 Finansta yapay zekâ</h2><p class="alt-baslik">Yapay zekânın paraya, işlere ve yatırıma etkisini anlatıp '
               'patlayan videolar. Artı/eksi ayrımı başlığa göre otomatik ve kabadır.</p>'
               + yz_kutu("arti", "🟢 Artıları: kazandıran, büyüten") + yz_kutu("eksi", "🔴 Eksileri: risk, iş kaybı, balon")
               + (yz_kutu("karma", "⚪ İki yönlü ya da tarafsız") if any(v["etki"] == "karma" for v in yz) else ""))

    def video_kart(v):
        normal = v.get("normal")
        kisa_mi = v["sure"] <= 180
        yeni = v["ilk"] == veri["ts"]
        normal_metni = f', kanalın normali {kisa(normal)} izlenme' if normal else ""
        cumle = f'{kisa(v["abone"])} aboneyle {kisa(v["izlenme"])} izlenme'
        alan = alt_konu(v["baslik"], v["konu"])
        return (
            f'<article class="kart eg-kart finans-video" data-konu="{e(v["konu"])}" data-alan="{alan_seviye(alan)}" data-kisa="{int(kisa_mi)}" data-yeni="{int(yeni)}">'
            f'<button class="yildiz" type="button" aria-label="Beğendiklerime ekle" data-id="{e(v["kanal_id"])}" '
            f'data-ad="{e(v["kanal"])}" data-konu="Finans: {e(v["konu"])}" data-ozet="{e(cumle)}" data-ulke="{na.bayrak(v["ulke"])}">☆</button>'
            f'<a href="{na.video_link(v["id"])}" target="_blank" rel="noopener"><span class="vkapak">'
            f'<img src="{e(v["kapak"].replace("mqdefault", "hqdefault"))}" alt="" loading="lazy">'
            f'<span>{"Shorts" if kisa_mi else str(max(round(v["sure"] / 60), 1)) + " dk"}</span></span>'
            f'<span class="vic" style="display:block">{na.baslik_html(v["baslik"], v.get("tr"))}</span></a>'
            f'<div class="sayilar"><div><b>{kisa(v["izlenme"])}</b>izlenme</div><div><b>{kisa(v["abone"])}</b>abone</div>'
            f'<div class="one"><b>{kisa(v["kat"])}×</b>abonesinin katı</div></div>'
            f'<p class="kunye"><b>{na.kanal_ad(v["kanal_id"], v["kanal"])}</b>, {_gun_once(na, v["yayin_ts"], simdi)}{normal_metni}</p>'
            f'<div class="rzs" style="margin-top:10px">'
            + {"arti": '<span class="rz yeni">🟢 Artısı</span>', "eksi": '<span class="rz hiz">🔴 Eksisi</span>'}.get(v["etki"], "")
            + ('<span class="rz yeni">🆕 Bugün bulundu</span>' if yeni else "") + "</div>" + alan_serit(alan) +
            f'<div class="eylem"><a class="gir" href="{na.video_link(v["id"])}" target="_blank" rel="noopener">Videoyu aç ›</a>'
            f'<button class="paylas" type="button" aria-label="Paylaş" data-url="{na.video_link(v["id"])}" '
            f'data-baslik="{e(v["kanal"])}: {e(cumle)}">↗</button></div></article>')

    basliklar = {v["id"]: v for v in videolar}

    def kanal_kart(k):
        en = basliklar.get(k["en_iyi"])
        alan = alt_konu(en["baslik"] if en else "", k["konu"])
        av = (f'<img class="av" src="{e(k["kapak"])}" alt="" loading="lazy">' if k["kapak"]
              else f'<span class="av bos">{e(k["ad"][:1].upper())}</span>')
        cumle = f'{kisa(k["abone"])} abone, videoları genelde {kisa(k["normal"])} izleniyor'
        return (
            f'<article class="kart finans-kanal" data-konu="{e(k["konu"])}" data-alan="{alan_seviye(alan)}" data-kisa="{int(k["shorts"])}" data-yeni="0">'
            f'<button class="yildiz" type="button" aria-label="Beğendiklerime ekle" data-id="{e(k["id"])}" data-ad="{e(k["ad"])}" '
            f'data-konu="Finans: {e(k["konu"])}" data-ozet="{e(cumle)}" data-ulke="{na.bayrak(k["ulke"])}">☆</button>'
            f'<a class="kanal" href="{na.kanal_link(k["id"])}" target="_blank" rel="noopener">{av}<span class="ic">'
            f'<span class="ad">{na.bayrak(k["ulke"])} {e(k["ad"])}</span>'
            f'<span class="kucuk">{na.sure_metni(k["yas_gun"])} {k["video_sayisi"]} video, son 30 günde {k["son30"]}{"+" if k["son30"] >= 30 else ""}</span></span></a>'
            f'<div class="sayilar" style="padding-top:0"><div><b>{kisa(k["abone"])}</b>abone</div>'
            f'<div class="one"><b>{kisa(k["normal"])}</b>normal izlenme</div><div><b>%{k["finans_payi"] * 100:.0f}</b>finans</div></div>'
            + (f'<a class="video" href="{na.video_link(en["id"])}" target="_blank" rel="noopener"><img src="{e(en["kapak"])}" alt="" '
               f'loading="lazy"><span>' + na.baslik_html(en["baslik"], en.get("tr"))
               + f'<span class="kucuk">▶ Patlayan videosu: {kisa(en["izlenme"])} izlenme</span></span></a>' if en else "")
            + alan_serit(alan) + f'<div class="eylem"><a class="gir" href="{na.kanal_link(k["id"])}" target="_blank" rel="noopener">Kanala gir ›</a>'
              f'{na.incele_dugmesi(k["id"])}</div></article>')

    return (bas + ('<p class="uyari">⚠️ Kota finans taraması sırasında bitti, liste eksik olabilir.</p>' if veri.get("yarim") else "")
            + vitrin() + alan_html
            + f'<div class="kart bolum"><h3>📊 Şu an hangi konu tutuyor?</h3><ul class="satirlar">{konu_html}</ul></div>' + yz_html
            + '<h2>🔎 Hepsine bak</h2><p class="alt-baslik">Konuya ya da türe göre süz.</p>' + filtreler
            + '<p class="bos-not" id="finans-bos" hidden>Bu filtreye uyan sonuç yok.</p>'
            + '<h2>🚀 Az aboneyle patlayan videolar</h2>' + "".join(video_kart(v) for v in videolar)
            + ('<h2>📺 Küçük ama çok izlenen finans kanalları</h2>' + "".join(kanal_kart(k) for k in kanallar) if kanallar else "")
            + f'<p class="kucuk">Finans taraması: {ts.astimezone(na.TR_SAAT):%d.%m %H:%M}, günde bir. Ölçüt: en çok {kisa(MAX_ABONE)} abone, '
              f'en az {kisa(MIN_IZLENME)} izlenme ve abonenin en az {MIN_KAT} katı izlenme. Videolar en çok {SAKLA_GUN} gün listede kalır.</p></section>')
