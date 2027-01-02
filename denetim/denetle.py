#!/usr/bin/env python3
"""Haftalık kanal denetimi. GitHub Actions her hafta çalıştırır; yalnızca Python'un kendi kitaplıklarını kullanır.

  python3 denetim/denetle.py            sınar, gerekiyorsa kanallar.json dosyasını düzeltir
  python3 denetim/denetle.py --yazma    sınar, hiçbir dosyayı değiştirmez

Kurallar:
- Adres, bir görüntü parçası indirilebiliyorsa sağlam sayılır. DRM'li yayın sağlam sayılmaz.
- Daha önce burada sağlam görülmüş adres üst üste iki denetimde bozuk çıkarsa listeden alınır; kanal öteki adresiyle
  ya da yayıncının sayfasıyla açılır. Alınan adres sınanmayı sürdürür, düzelirse yerine döner.
- 401/403/451 "bölge kısıtlı" demektir: GitHub'ın sunucuları yurt dışındadır, bu adreslere dokunulmaz.
- Yeni adres yalnızca yayıncının kendi sayfasında açıkça yazıyorsa, oturum anahtarı ve şifreleme içermiyorsa,
  bilinen bir yayın altyapısındaysa, kanalın adını taşıyorsa ve görüntü veriyorsa eklenir. Ötekiler yalnızca raporlanır.
- Sağlam adreslerin dörtte birinden çoğu birden bozuk çıkarsa sorun ağdadır; listeye dokunulmaz.
"""
import concurrent.futures as cf, datetime, html, http.client, json, pathlib, re, ssl, sys, time, urllib.error, urllib.parse as up, urllib.request, zlib

KOK = pathlib.Path(__file__).resolve().parent.parent
LISTE, DURUM, RAPOR = KOK / "kanallar.json", KOK / "denetim/durum.json", KOK / "denetim/RAPOR.md"
ARA_SN = 180  # Bozuk görünen adres bu kadar sonra bir kez daha sınanır; anlık kesinti sayılmaz.
IMZALI = re.compile(r"[?&](st|e|exp|expires|token|hdnts|hdntl|hash|sig|signature|sid|md5)=", re.I)
TLS = ssl.create_default_context()
FOLD = str.maketrans("İIıŞşĞğÜüÖöÇçÎîÂâÛûÊê", "iiissgguuoocciiaauuee")


# --- Sınama ---
class Oturum:
    """Bağlantıyı açık tutar: bazı sunucular listeyi alan IP ile parçayı isteyenin aynı olmasını ister."""
    def __init__(self): self.acik = {}

    def bagla(self, scheme, host):
        if scheme == "http": return http.client.HTTPConnection(host, timeout=15)
        ad, vekil = host.split(":")[0], urllib.request.getproxies().get("https")
        if not vekil or urllib.request.proxy_bypass(ad): return http.client.HTTPSConnection(host, timeout=15, context=TLS)
        p = up.urlparse(vekil); c = http.client.HTTPSConnection(p.hostname, p.port, timeout=15, context=TLS)
        c.set_tunnel(ad, int(host.partition(":")[2] or 443))
        return c

    def al(self, url, sinir=4 << 20):
        for _ in range(6):
            u = up.urlparse(url); key = (u.scheme, u.netloc)
            if u.scheme not in ("http", "https"): raise OSError("http(s) dışı adres")
            c = self.acik.pop(key, None) or self.bagla(*key)
            c.request("GET", (u.path or "/") + (f"?{u.query}" if u.query else ""), headers={"User-Agent": "CyberTV-Check/1.0", "Accept": "*/*"})
            r = c.getresponse(); govde = r.read(sinir)
            if govde[:2] == b"\x1f\x8b": govde = zlib.decompressobj(31).decompress(govde, 8 * sinir)
            if r.isclosed(): self.acik[key] = c
            else: c.close()
            if r.status in (301, 302, 303, 307, 308) and r.getheader("Location"): url = up.urljoin(url, r.getheader("Location")); continue
            if r.status >= 400: raise urllib.error.HTTPError(url, r.status, r.reason, r.headers, None)
            return url, govde
        raise OSError("Yönlendirme döngüsü")


def hata(e):
    if isinstance(e, urllib.error.HTTPError): return ("kisitli" if e.code in (401, 403, 451) else "bozuk"), f"HTTP {e.code}"
    metin = re.sub(r"[^\w .:()/-]", " ", str(e))[:100] or type(e).__name__
    return ("engel" if "Tunnel connection failed" in metin else "bozuk"), metin


def yayin(url):
    """(durum, ayrıntı, şifreli mi). Ana listeden bir görüntü parçasına kadar iner."""
    sifreli = False
    try:
        o = Oturum(); taban, govde = o.al(url); metin = govde.decode("utf-8", "replace").lstrip("\ufeff\r\n ")
        if "<MPD" in metin[:2000]: return ("bozuk", "DRM korumalı", True) if "ContentProtection" in metin else ("saglam", "", False) if 'type="dynamic"' in metin else ("bozuk", "canlı değil, kayıt", False)
        if not metin.startswith("#EXTM3U"): return "bozuk", "yayın listesi değil", False
        for _ in range(3):
            if re.search(r'KEYFORMAT="(?!identity)', metin): return "bozuk", "DRM korumalı", True
            sifreli = sifreli or bool(re.search(r"#EXT-X-KEY:.*METHOD=(?!NONE)", metin))
            satir = [l.strip() for l in metin.splitlines() if l.strip() and not l.startswith("#")]
            if not satir: return "bozuk", "liste boş", sifreli
            if "#EXTINF" in metin: break
            taban, govde = o.al(up.urljoin(taban, satir[0])); metin = govde.decode("utf-8", "replace")
        if "#EXT-X-ENDLIST" in metin: return "bozuk", "canlı değil, kayıt", sifreli
        parca = o.al(up.urljoin(taban, satir[-1]), 4096)[1]
        return ("saglam", "", sifreli) if len(parca) >= 188 else ("bozuk", "görüntü parçası boş", sifreli)
    except Exception as e: return *hata(e), sifreli


def sayfa(url):
    marka = lambda u: re.sub(r"\.(com|net|org|gov|edu|web|tv|info|gen|bel|k12)?(\.?[a-z]{2,})$", "", alan(u)).split(".")[-1]
    try:
        son = Oturum().al(url, 1024)[0]
        # Kapanan kanalın adresi şirketin ya da ilgisiz birinin sitesine gider; aynı adın başka uzantısı taşınmadır.
        return ("saglam", "") if marka(son) == marka(url) else ("bozuk", f"başka siteye gidiyor: {alan(son)}")
    except urllib.error.HTTPError as e: return ("bozuk" if e.code in (404, 410) or e.code >= 500 else "kisitli"), f"HTTP {e.code}"
    except Exception as e: return hata(e)


def topla(islev, adresler, isci=16):
    adresler = sorted(set(adresler))
    with cf.ThreadPoolExecutor(isci) as h: return dict(zip(adresler, h.map(islev, adresler)))


# --- Yayıncının sayfasında adres arama ---
def alan(url): return (up.urlparse(url).hostname or "").removeprefix("www.")
def duz(s): return re.sub(r"[^a-z0-9]+", "", s.translate(FOLD).lower())


def sayfadaki_adresler(url):
    """Sayfada ve bir düzey içindeki oynatıcı çerçevelerinde açıkça yazan .m3u8 adresleri."""
    o, bulunan, metinler = Oturum(), set(), []
    def oku(u):
        taban, g = o.al(u, 3_000_000); metinler.append(html.unescape(g.decode("utf-8", "replace").replace("\\/", "/").replace("\\u0026", "&"))); return taban
    try:
        taban = oku(url)
        for c in re.findall(r'<iframe[^>]+?src=["\']([^"\'$]+)', metinler[0], re.I)[:5]:
            c = up.urljoin(taban, c)
            if alan(c).split(".")[-2:] == alan(url).split(".")[-2:] or "player" in c:
                try: oku(c)
                except Exception: pass
    except Exception: pass
    for m in metinler: bulunan |= set(re.findall(r"https://[\w.-]+/[\w./%~+-]+\.m3u8(?:\?[\w.%=&+-]*)?", m))
    return sorted(u for u in bulunan if not IMZALI.search(u))[:8]


def guvenli(url, kanal, altyapi):
    """Yayıncının kendi alanı ya da listede zaten kullanılan yayın altyapısı; adreste kanalın adı geçmeli."""
    h = alan(url); kok = lambda a: ".".join(a.split(".")[-2:])
    kendi = kanal.get("page") and (h == alan(kanal["page"]) or h.endswith("." + alan(kanal["page"])))
    ad = duz(kanal["name"]); u = duz(url)
    return bool((kendi or kok(h) in altyapi) and len(ad) >= 4 and (ad in u or ad.removesuffix("tv") in u and len(ad) >= 6))


# --- Karar ---
def sirala(kanal):
    for i, s in enumerate(kanal["streams"]): s["priority"] = i; s["label"] = f"Alternatif {i}" if i else ""


def karar(liste, durum, sonuc, bugun):
    """Listeyi ve durumu yerinde değiştirir; yapılanların listesini döndürür. Ağa çıkmaz."""
    kayit, cikan, notlar = durum.setdefault("yayin", {}), durum.setdefault("cikarilan", {}), []
    eskiden = [u for c in liste["channels"] for s in c["streams"] if (u := s["url"]) in sonuc and kayit.get(u, {}).get("sonSaglam")]
    bozulan = [u for u in eskiden if sonuc[u][0] in ("bozuk", "engel")]
    if len(eskiden) >= 8 and len(bozulan) * 4 > len(eskiden): return None
    for u, (d, ayrinti, *_) in sonuc.items():
        k = kayit.setdefault(u, {}); k.update(durum=d, ayrinti=ayrinti)
        if d == "saglam": k["sonSaglam"] = bugun; k.pop("hata", None)
        elif d == "bozuk":
            # Aynı gün yeniden çalıştırma ikinci hafta sayılmaz.
            if k.get("sayildi") != bugun: k["hata"] = k.get("hata", 0) + 1; k["sayildi"] = bugun
        elif d == "kisitli": k.pop("hata", None)
    for c in liste["channels"]:
        for u, e in sorted(cikan.items(), key=lambda x: x[1]["sira"]):
            if e["kanal"] == c["id"] and sonuc.get(u, ("",))[0] == "saglam":
                if all(s["url"] != u for s in c["streams"]): c["streams"].insert(e["sira"], dict(url=u, type="hls", priority=0, label="", rights="official_public"))
                del cikan[u]; notlar.append(f"**{c['name']}**: adres düzeldi, listeye geri alındı.")
        for s in list(c["streams"]):
            k = kayit.get(s["url"], {})
            if k.get("durum") == "bozuk" and k.get("hata", 0) >= 2 and k.get("sonSaglam") and (len(c["streams"]) > 1 or c.get("page")):
                cikan[s["url"]] = dict(kanal=c["id"], sira=c["streams"].index(s), tarih=bugun); c["streams"].remove(s)
                notlar.append(f"**{c['name']}**: iki denetimdir açılmayan adres çıkarıldı ({k['ayrinti']}). " + ("Öteki adresiyle açılıyor." if c["streams"] else "Yayıncının sayfasıyla açılıyor."))
        sirala(c)
    return notlar


def ekle(liste, durum, kanal, url, bugun):
    kanal["streams"].append(dict(url=url, type="hls", priority=0, label="", rights="official_public")); sirala(kanal)
    durum.setdefault("bulunan", {})[url] = dict(kanal=kanal["id"], sayfa=kanal["page"], tarih=bugun)
    durum.setdefault("yayin", {})[url] = dict(durum="saglam", ayrinti="", sonSaglam=bugun)


def metne(liste):
    """Her kanal tek satırda; dosya elle de düzenlenebilsin."""
    bolum = lambda k: f' "{k}": [\n' + ",\n".join("  " + json.dumps(x, ensure_ascii=False) for x in liste[k]) + "\n ]"
    return "{\n" + ",\n".join(bolum(k) for k in ("channels", "categories", "provinces")) + "\n}\n"


def denetle_bicim(once, sonra):
    a, b = json.loads(once), json.loads(sonra); cikar = lambda d: [{k: v for k, v in c.items() if k != "streams"} for c in d["channels"]]
    assert cikar(a) == cikar(b) and a["categories"] == b["categories"] and a["provinces"] == b["provinces"], "yayın adresi dışında bir şey değişmiş"
    assert all(c["streams"] or c.get("page") for c in b["channels"]), "açılamayacak kanal kaldı"
    assert all(s["rights"] and s["url"].startswith("http") for c in b["channels"] for s in c["streams"]), "hatalı adres"


def main():
    yaz = "--yazma" not in sys.argv; once = LISTE.read_text("utf-8"); liste = json.loads(once)
    durum = json.loads(DURUM.read_text("utf-8")) if DURUM.exists() else {}
    bugun = datetime.date.today().isoformat(); kanallar = liste["channels"]
    adresler = {s["url"] for c in kanallar for s in c["streams"]} | set(durum.get("cikarilan", {}))
    sonuc = topla(yayin, adresler); tekrar = [u for u, r in sonuc.items() if r[0] == "bozuk"]
    if tekrar: time.sleep(ARA_SN); sonuc.update(topla(yayin, tekrar, 6))
    notlar = karar(liste, durum, sonuc, bugun); dikkat, aday = [], []
    satirlar = ["# Haftalık kanal denetimi", "", f"Son denetim: **{bugun}**. Bu dosyayı GitHub kendisi yazar.", ""]
    if notlar is None:
        dikkat.append("Adreslerin çoğu birden açılmadı; sorun büyük olasılıkla denetimi yapan ağda. Kanal listesine dokunulmadı.")
        liste, durum = json.loads(once), json.loads(DURUM.read_text("utf-8")); notlar = []
    else:
        altyapi = {".".join(alan(s["url"]).split(".")[-2:]) for c in kanallar for s in c["streams"]} - {"com.tr", "gov.tr", "org.tr", "net.tr", "edu.tr"}
        bilinen = {s["url"] for c in kanallar for s in c["streams"]} | set(durum["cikarilan"])
        muhtac = [c for c in kanallar if c.get("page") and not any(sonuc.get(s["url"], ("",))[0] in ("saglam", "kisitli") for s in c["streams"])]
        bulunan = topla(sayfadaki_adresler, [c["page"] for c in muhtac])
        yeni = {c["id"]: [u for u in bulunan[c["page"]] if u not in bilinen] for c in muhtac}
        sinama = topla(yayin, [u for v in yeni.values() for u in v])
        for c in muhtac:
            for u in yeni[c["id"]]:
                d, _, sifreli = sinama[u]
                if d != "saglam" or sifreli or u in bilinen: continue
                if guvenli(u, c, altyapi): ekle(liste, durum, c, u, bugun); bilinen.add(u); notlar.append(f"**{c['name']}**: yayıncının sayfasında yeni adres bulundu, sınandı ve eklendi.")
                else: aday.append(f"{c['name']}: `{u}`")
        sayfalar = topla(sayfa, [c["page"] for c in muhtac])
        eski = durum.get("sayfa", {}); durum["sayfa"] = {u: eski.get(u, 0) + (durum.get("son") != bugun) for u, (d, _) in sayfalar.items() if d == "bozuk"}
        for c in muhtac:
            if durum["sayfa"].get(c["page"], 0) >= 2: dikkat.append(f"**{c['name']}**: sağlam yayını yok, yayıncının sayfası da iki denetimdir açılmıyor ({sayfalar[c['page']][1]}).")
        for c in kanallar:
            if not c.get("page") and not any(sonuc.get(s["url"], ("",))[0] in ("saglam", "kisitli", "engel") for s in c["streams"]): dikkat.append(f"**{c['name']}**: adresi açılmıyor ve açılacak bir sayfası yok.")
        akis = json.loads((KOK / "uygulama.json").read_text("utf-8")).get("akis", [])
        ak = topla(sayfa, akis)
        if akis and not any(ak[u][0] == "saglam" for u in akis): dikkat.append("Yayın akışı kaynaklarının hiçbiri açılmıyor; program bilgileri güncellenmeyebilir.")
        kalan = {s["url"] for c in kanallar for s in c["streams"]} | set(durum["cikarilan"]); durum["yayin"] = {u: k for u, k in durum["yayin"].items() if u in kalan}
        durum["son"] = bugun
    say = lambda d: sum(r[0] == d for r in sonuc.values())
    satirlar += [f"- Sağlam adres: **{say('saglam')}**", f"- Yurt dışından sınanamayan (bölge kısıtlı) adres: {say('kisitli')}", f"- Açılmayan adres: {say('bozuk') + say('engel')}", ""]
    satirlar += ["## Bu denetimde yapılanlar", ""] + ([f"- {n}" for n in notlar] or ["Değişiklik gerekmedi."])
    if dikkat: satirlar += ["", "## Bakılması gerekenler", ""] + [f"- {n}" for n in dikkat]
    sorun = [f"{c['name']}: {sonuc[s['url']][1]}" for c in kanallar for s in c["streams"] if sonuc.get(s["url"], ("",))[0] in ("bozuk", "engel")]
    if sorun: satirlar += ["", "## Açılmayan adresler", "", "Türkiye'de açılıyor olabilirler. Kanal, öteki adresiyle ya da yayıncının sayfasıyla açılır.", ""] + [f"- {n}" for n in sorun]
    if aday: satirlar += ["", "## Elle bakılacak adaylar", "", "Yayıncının sayfasında geçiyor ama o kanala ait olduğu kesin değil; eklenmedi.", ""] + [f"- {n}" for n in aday]
    sonra = metne(liste); denetle_bicim(once, sonra)
    print("\n".join(satirlar))
    if not yaz: return
    if liste != json.loads(once): LISTE.write_text(sonra, "utf-8")
    DURUM.write_text(json.dumps(durum, ensure_ascii=False, indent=1, sort_keys=True) + "\n", "utf-8"); RAPOR.write_text("\n".join(satirlar) + "\n", "utf-8")
    uyari = KOK / "denetim/uyari.md"
    uyari.unlink(missing_ok=True)
    if dikkat: uyari.write_text("\n".join(f"- {n}" for n in dikkat) + "\n", "utf-8")


if __name__ == "__main__": main()
