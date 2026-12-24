"""Sitenin görünümü: Mr. Wealth renkleri (lacivert, fildişi, şampanya altını), çizgi simgeler ve para ödülü işareti.

Sadece görünümle ilgilidir; veri toplamaz, kota harcamaz. Görseller site/gorsel klasöründedir.
Yazı tipi: Playfair Display (SIL Open Font License), kendi sitemizden yüklenir.
"""
import re

EK_CSS = """
@font-face{font-family:Baslik;src:url(@KOK@gorsel/playfair-latin.woff2) format("woff2");font-weight:400 900;font-display:swap}
@font-face{font-family:Baslik;src:url(@KOK@gorsel/playfair-latin-ext.woff2) format("woff2");font-weight:400 900;font-display:swap;
  unicode-range:U+0100-02BA,U+1E00-1E9F,U+20A0-20C0}
h1{font-size:19px;font-weight:650} h2{font:600 26px/1.18 Baslik,Georgia,serif;margin:34px 0 6px;text-wrap:balance} h3{font-weight:650}
.alt-baslik{line-height:1.5;max-width:68ch;margin-bottom:14px}
.kart{border:0;border-radius:18px;margin-bottom:14px}
.btn.ana,.gir{background:var(--vurgu);color:var(--dugme)} .btn.ikinci,.incele,.paylas{color:var(--yazi)}
.btn svg{width:20px;height:20px;display:block}
.simge{fill:none;stroke:currentColor;stroke-width:1.7;stroke-linejoin:round;stroke-linecap:round}
:focus-visible{outline:2px solid var(--vurgu);outline-offset:2px}
.filtre.secili{background:var(--yazi);border-color:var(--yazi);color:var(--bg);font-weight:600}
.cip::after{content:none} .rz{font-weight:500;color:var(--soluk)}
.fr{display:inline-flex;align-items:center;gap:6px;background:none;padding:0;font-size:13px;font-weight:600}
.fr::before{content:"";width:8px;height:8px;border-radius:50%;background:currentColor;flex:none}
.fr.doymus{color:var(--kotu)} .rz.hiz{color:var(--kotu)} .durum.sicak{color:var(--vurgu)}
.alt-menu{padding-top:8px;background:var(--menu);-webkit-backdrop-filter:blur(14px);backdrop-filter:blur(14px)}
.alt-menu a{gap:3px} .alt-menu svg{width:22px;height:22px}
.odul{flex:none;display:block} .odul.not{width:72px} .odul.coin{width:42px}
.nis-ust .odul{margin-left:auto}
/* Finans: günün fırsatı */
.firsat{position:relative;overflow:hidden;border-radius:22px;padding:22px 20px 20px;margin:0 0 18px;
  background:linear-gradient(155deg,var(--vitrin1),var(--vitrin2))}
.firsat h3{font:600 30px/1.12 Baslik,Georgia,serif;margin:4px 0 8px;text-wrap:balance} .firsat p{margin:0;font-size:15px;max-width:46ch}
.firsat .ust{color:var(--vurgu);font-weight:600;font-size:14px}
.firsat .para{display:block;width:min(78%,310px);margin:2px auto 14px;filter:drop-shadow(0 18px 22px rgba(0,0,0,.35))}
.firsat .para.coin{width:150px} .firsat .gir{margin-top:16px}
/* Finans: alan çubukları */
.alanlar{padding:6px 16px} .al-satir{display:flex;align-items:center;gap:14px;padding:13px 0;border-top:1px solid var(--cizgi)}
.al-satir:first-child{border-top:0} .al-ic{flex:1;min-width:0} .al-ad{display:flex;flex-wrap:wrap;gap:2px 10px;align-items:center;font-size:15px}
.cubuk-yol{height:6px;border-radius:3px;background:var(--cizgi);margin:8px 0 6px;overflow:hidden}
.cubuk-yol i{display:block;height:100%;border-radius:3px;background:currentColor;transform-origin:left}
.cubuk-yol.bos{color:var(--iyi)} .cubuk-yol.orta{color:var(--uyari)} .cubuk-yol.doymus{color:var(--kotu)} .cubuk-yol.dusuk{color:var(--soluk)}
/* Finans: video ve kanal kartları */
.vkapak{position:relative;display:block;aspect-ratio:16/9;background:var(--zemin2)}
.vkapak img{width:100%;height:100%;object-fit:cover;display:block}
.vkapak span{position:absolute;right:10px;bottom:10px;background:rgba(9,15,27,.86);color:#f1ece0;border-radius:7px;padding:2px 9px;font-size:12.5px}
.finans-video .yildiz{background:rgba(9,15,27,.62);border-radius:50%;color:#f1ece0;top:10px;right:10px;width:42px;height:42px;font-size:22px}
.finans-video .yildiz.on{color:#f0c65a}
.vic{padding:14px 16px 0} .vic .vb{font-size:17px;line-height:1.32;font-weight:650;-webkit-line-clamp:3}
.vic .ceviri{display:-webkit-box;-webkit-line-clamp:1;-webkit-box-orient:vertical;overflow:hidden;margin-top:3px}
.sayilar{display:flex;flex-wrap:wrap;gap:8px 24px;padding:12px 16px 0;font-size:12.5px;color:var(--soluk)}
.sayilar b{display:block;font-size:21px;line-height:1.2;color:var(--yazi);font-variant-numeric:tabular-nums} .sayilar .one b{color:var(--vurgu)}
.kunye{padding:10px 16px 0;margin:0;font-size:13px;color:var(--soluk)} .kunye b{color:var(--yazi);font-weight:600}
.alan{background:none;border-radius:0;border-top:1px solid var(--cizgi);margin:14px 16px 0;padding:12px 0 0;justify-content:space-between;
  flex-wrap:nowrap;min-height:50px} .alan>span{min-width:0;display:flex;flex-wrap:wrap;gap:2px 10px} .alan .fr{background:none}
.finans-kanal .video{border-top:0;margin-top:0}
/* Tıklanan adlar: altı çizgili, parmakla rahat basılır */
.kanal-ad,.ceviri a,.satirlar a,.bilgi dd a{text-decoration:underline;text-decoration-color:var(--vurgu);text-decoration-thickness:1px;
  text-underline-offset:3px}
.kanal-ad,.ceviri a{color:var(--yazi);font-weight:600;padding:5px 0;overflow-wrap:anywhere}
.sd-oge{border-top:1px solid var(--cizgi)} .sd-oge .video{border-top:0;padding-bottom:4px} .sd-kanal{margin:0 14px 12px 120px;font-size:13px}
.one>*:nth-last-child(2){margin-bottom:12px}
.firsat,.finans-video:has(.odul),.finans-kanal:has(.odul){box-shadow:inset 0 0 0 1px color-mix(in srgb,var(--vurgu) 42%,transparent)}
@media (prefers-reduced-motion:no-preference){
  @keyframes parla{0%,100%{filter:drop-shadow(0 18px 22px rgba(0,0,0,.35))}45%{filter:drop-shadow(0 18px 22px rgba(0,0,0,.35)) brightness(1.28)}}
  @keyframes sekme{from{opacity:0}to{opacity:1}}
  main>section{animation:sekme .28s ease-out both}
  @keyframes para-gel{from{opacity:0;transform:translateY(-26px) rotate(-9deg) scale(.92)}to{opacity:1;transform:none}}
  @keyframes dol{from{transform:scaleX(0)}to{transform:none}}
  .firsat .para{animation:para-gel .9s cubic-bezier(.2,.8,.2,1) both,parla 1.1s ease-in-out .9s 1}
  .cubuk-yol i{animation:dol .8s cubic-bezier(.2,.8,.2,1) both}
}
@media (min-width:900px){
  h2{font-size:30px} .firsat{display:grid;grid-template-columns:1fr auto;align-items:center;gap:10px 40px;padding:30px 36px}
  .firsat .para{grid-column:2;grid-row:1;margin:0;width:340px} .firsat .para.coin{width:200px} .firsat .metin-ic{grid-column:1;grid-row:1}
  .firsat .gir{display:inline-block;padding:11px 28px} .firsat h3{font-size:40px}
  .alanlar{display:grid;grid-template-columns:1fr 1fr;column-gap:40px} .alanlar .al-satir:nth-child(2){border-top:0}
}
"""

SIMGE = {
    "bugun": "M3 11l9-7 9 7v9h-6v-6H9v6H3z", "finans": "M4 20V10M10 20V4M16 20v-8M22 20H2",
    "kanallar": "M3 6h18v12H3zM10 9.5v5l4.5-2.5z", "sira-disi": "M12 3v4M12 17v4M3 12h4M17 12h4M12 7a5 5 0 100 10 5 5 0 000-10z",
    "evergreen": "M12 21v-7M12 14l-6-1 3-4-2-1 5-5 5 5-2 1 3 4z", "trendler": "M3 17l6-6 4 4 8-9M15 6h6v6",
    "benim": "M12 4l2.5 5.2 5.5.7-4 3.9 1 5.6-5-2.7-5 2.7 1-5.6-4-3.9 5.5-.7z",
    "profil": "M12 4a4 4 0 100 8 4 4 0 000-8zM4 20c1-4 4-6 8-6s7 2 8 6", "yenile": "M20 11a8 8 0 10-2 6M20 5v6h-6",
}
SEKME = [("bugun", "Bugün"), ("finans", "Finans"), ("kanallar", "Kanallar"), ("sira-disi", "Sıra dışı"), ("evergreen", "Kalıcı"),
         ("trendler", "Trendler"), ("benim", "Benim")]


def simge(ad):
    return f'<svg class="simge" viewBox="0 0 24 24" aria-hidden="true"><path d="{SIMGE[ad]}"/></svg>'


def menu(kok):
    return ('<nav class="alt-menu" aria-label="Bölümler">' + "".join(
        f'<a href="{kok}index.html#{b}" data-b="{b}">{simge(b)}{ad}</a>' for b, ad in SEKME) + "</nav>")


# ---------- para ödülü ----------
def odul(f):
    """Boş ve çok izlenen alan: "coin" (son 30 günde 2M+ izlenme) ya da "not" (küçük kanal payı %60+ ve 5M+ izlenme)."""
    if not f or f.get("seviye") != "bos" or f.get("toplam", 0) < 2_000_000:
        return ""
    return "not" if f["pay"] >= .6 and f["toplam"] >= 5_000_000 else "coin"


def odul_html(f, kok="", sinif="odul"):
    o = odul(f)
    if not o:
        return ""
    alt = "Çok güçlü fırsat" if o == "not" else "Güçlü fırsat"
    return f'<img class="{sinif} {o}" src="{kok}gorsel/{o}.webp" alt="{alt}" title="{alt}">'


# ---------- sadeleştirme ----------
_EMOJI = r"(?:[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF\u23E9-\u23FA\uFE0F\u200D]+\s*)+"
_BASLIK = re.compile(r'(<(?:h1|h2|h3|summary)\b[^>]*>|<[a-z]+ class="(?:filtre|fr|rz|durum|one-etiket|patlama)\b[^"]*"[^>]*>)' + _EMOJI)


def sade(sayfa):
    """Başlık, düğme ve etiketlerin başındaki emojileri kaldırır; metin aynı kalır."""
    return _BASLIK.sub(r"\1", sayfa).replace(" ›</a>", "</a>")


def giydir(sayfa, css, js, kok):
    """Daha önce üretilmiş bir sayfaya güncel görünümü giydirir (içerik ve veri değişmez)."""
    for desen, yeni in ((r"<style>.*?</style>", "<style>" + css.replace("@KOK@", kok) + "</style>"),
                        (r"<script>\nvar KOK.*?</script>", "<script>" + js + "</script>"),
                        (r'<script>try\{.*?</script>', TEMA_JS), (r'<nav class="alt-menu".*?</nav>', menu(kok)),
                        (r'(?<=id="fav-sayi" aria-label="Beğendiklerim">).*?(?=</a>)', simge("benim")),
                        (r'(?<=id="profil-dugme" aria-label="Profil">).*?(?=</a>)', simge("profil")),
                        (r'(?<=aria-label="Yenile">).*?(?=</button>)', simge("yenile")),
                        (r'(?<=name="theme-color" content=")[^"]*', RENK)):
        sayfa = re.sub(desen, lambda _: yeni, sayfa, count=1, flags=re.S)
    bas, ayrac, son = sayfa.partition("<main>")
    ic, ayrac2, kuyruk = son.partition("</main>")
    return bas + ayrac + sade(ic) + ayrac2 + kuyruk


RENK = "#0d1524"
# Hiç seçim yapılmadıysa koyu; "oto" seçilirse telefonun ayarı geçerlidir.
TEMA_JS = ('<script>try{var t=JSON.parse(localStorage.getItem("nis-tema"))||"koyu";'
           'if(t==="acik"||t==="koyu")document.documentElement.dataset.tema=t}catch(e){document.documentElement.dataset.tema="koyu"}</script>')
