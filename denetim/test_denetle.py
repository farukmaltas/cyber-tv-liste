"""Karar kuralları; ağa çıkmaz. Çalıştırma: python3 -m unittest discover denetim"""
import copy, json, unittest
from unittest import mock
import denetle as d

A, B = "https://a.ercdn.net/kanalx/a.m3u8", "https://b.ercdn.net/kanalx/b.m3u8"
OK, BOZUK, KISITLI = ("saglam", "", False), ("bozuk", "HTTP 404", False), ("kisitli", "HTTP 403", False)


def liste(*urls, page="https://www.kanalx.com/canli"):
    c = dict(id="kanal-x", name="Kanal X", streams=[dict(url=u, type="hls", priority=0, label="", rights="official_public") for u in urls])
    if page: c["page"] = page
    return dict(channels=[c], categories=[], provinces=[])


class Kurallar(unittest.TestCase):
    def adresler(self, l): return [s["url"] for s in l["channels"][0]["streams"]]

    def test_iki_hafta_bozuk_cikar_duzelince_yerine_doner(self):
        l, s = liste(A, B), {}
        d.karar(l, s, {A: OK, B: OK}, "1"); d.karar(l, s, {A: BOZUK, B: OK}, "2"); self.assertEqual([A, B], self.adresler(l))
        d.karar(l, s, {A: BOZUK, B: OK}, "2"); self.assertEqual([A, B], self.adresler(l), "aynı gün iki kez sayılmaz")
        self.assertEqual(1, len(d.karar(l, s, {A: BOZUK, B: OK}, "3"))); self.assertEqual([B], self.adresler(l)); self.assertEqual("", l["channels"][0]["streams"][0]["label"])
        d.karar(l, s, {A: OK, B: OK}, "4"); self.assertEqual([A, B], self.adresler(l)); self.assertEqual({}, s["cikarilan"])

    def test_arada_duzelen_adres_bastan_sayilir(self):
        l, s = liste(A), {}
        for gun, r in enumerate((OK, BOZUK, OK, BOZUK)): d.karar(l, s, {A: r}, str(gun))
        self.assertEqual([A], self.adresler(l))

    def test_hic_saglam_gorulmeyen_ve_kisitli_adrese_dokunulmaz(self):
        for dizi in ((BOZUK,) * 4, (KISITLI,) * 4, (OK, KISITLI, KISITLI, KISITLI)):
            l, s = liste(A), {}
            for gun, r in enumerate(dizi): d.karar(l, s, {A: r}, str(gun))
            self.assertEqual([A], self.adresler(l))

    def test_sayfasiz_kanalin_son_adresi_cikmaz(self):
        l, s = liste(A, page=None), {}
        for gun, r in enumerate((OK, BOZUK, BOZUK, BOZUK)): d.karar(l, s, {A: r}, str(gun))
        self.assertEqual([A], self.adresler(l))

    def test_toplu_ariza_listeyi_degistirmez(self):
        u = [f"https://a.ercdn.net/{i}.m3u8" for i in range(12)]; l, s = liste(*u), {}
        d.karar(l, s, {x: OK for x in u}, "1"); once = copy.deepcopy((l, s))
        self.assertIsNone(d.karar(l, s, {x: BOZUK if i < 4 else OK for i, x in enumerate(u)}, "2")); self.assertEqual(once, (l, s))

    def test_yeni_adres_guveni(self):
        k = liste()["channels"][0]
        self.assertTrue(d.guvenli("https://live.ercdn.net/kanalx/i.m3u8", k, {"ercdn.net"}))
        self.assertTrue(d.guvenli("https://tv.kanalx.com/hls/i.m3u8", k, set()))
        self.assertFalse(d.guvenli("https://live.ercdn.net/baska/i.m3u8", k, {"ercdn.net"}), "başka kanal")
        self.assertFalse(d.guvenli("https://korsan.example/kanalx.m3u8", k, {"ercdn.net"}), "bilinmeyen sunucu")

    def test_kapanan_sitenin_yonlendirmesi_bozuk_sayilir(self):
        def git(ilk, son):
            with mock.patch.object(d.Oturum, "al", lambda self, url, *a, **k: (son, b"")): return d.sayfa(ilk)[0]
        self.assertEqual("bozuk", git("https://www.dmax.com.tr/canli", "https://www.wbd.com/turkey"))
        for son in ("https://haberglobal.com/canli", "https://m.haberglobal.com.tr/"): self.assertEqual("saglam", git("https://haberglobal.com.tr/canli", son))

    def test_dash_yayini(self):
        def yayin(mpd):
            with mock.patch.object(d.Oturum, "al", lambda self, url, *a, **k: (url, mpd.encode())): return d.yayin("https://a.com/x.mpd")[0]
        self.assertEqual("saglam", yayin('<?xml?><MPD type="dynamic">')); self.assertEqual("bozuk", yayin('<MPD type="static">'))
        self.assertEqual("bozuk", yayin('<MPD type="dynamic"><ContentProtection/>'))

    def test_gercek_dosya_bicimi_korunur(self):
        ham = d.LISTE.read_text("utf-8"); self.assertEqual(ham, d.metne(json.loads(ham)))


if __name__ == "__main__": unittest.main()
