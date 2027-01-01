# CYBER TV kanal listesi

CYBER TV uygulaması güncel kanal listesini bu depodaki `kanallar.json` dosyasından okur. Depo herkese açık (public) olmalıdır.

- Uygulama açılışta ve arka planda yaklaşık saatte bir bakar. Hemen almak için: **Ayarlar → Kanal listesini güncelle**. GitHub değişikliği birkaç dakika gecikmeli gösterebilir.
- Her kanal tek satırdır. `streams` yayın adresleri, `page` yayıncının canlı yayın sayfasıdır.
- `id` değiştirilmemeli; favoriler buna bağlıdır. Aynı `id` iki kez kullanılmamalıdır.
- `rights` alanı `official_public` olmalıdır, yoksa uygulama adresi oynatmaz.
- Dosya bozuk ya da boşsa uygulama son çalışan listeyi kullanmayı sürdürür.

## uygulama.json

Uygulamanın görünümü ve yeni sürüm bilgisi. `vurgu` düğme rengi, `zemin` arka plan rengidir; `tema` içine `"arkaPlan": "resim.webp"` eklenirse bu depodaki resim kullanılır. Yeni sürüm bilgisi `guncelleme` alanında durur ve elle yazılmaz.

## Haftalık otomatik denetim

GitHub her pazartesi sabahı bütün yayın adreslerini kendisi sınar ve sonucu [`denetim/RAPOR.md`](denetim/RAPOR.md) dosyasına yazar. Başka bir programa ya da hizmete bağlı değildir.

- İki denetim üst üste açılmayan adres listeden çıkar, düzelirse geri gelir. Yayıncının kendi sayfasında güvenilir yeni adres bulunursa eklenir.
- Elle bakılması gereken bir şey çıkarsa **Issues** bölümünde bildirim açılır.
- Hemen denetlemek için: **Actions → Haftalık kanal denetimi → Run workflow**.
- Durdurmak için: aynı sayfada sağ üstteki **⋯ → Disable workflow**.
