# CYBER TV gizlilik bildirimi

CYBER TV kişisel kullanım için yapılmış bir canlı televizyon uygulamasıdır. Reklam ve kullanım izleme içermez; geliştiriciye ait bir sunucuya kişisel veri göndermez.

## Cihazda kalanlar

Favoriler, listeler, ayarlar, izleme geçmişi, PIN ve eklenen IPTV adresleri cihazda saklanır.

## Google hesabı (isteğe bağlı)

Google hesabınızı bağlarsanız uygulama yalnızca `drive.appdata` iznini ister. Bu izinle Google Drive'ınızdaki, sadece CYBER TV'ye ait gizli uygulama klasörünü kullanır. Drive'ınızdaki diğer dosyaları göremez.

- **Ne saklanır:** favoriler, listeler, gizli ve kilitli kanallar, görünüm seçimleri.
- **Ne saklanmaz:** PIN, izleme geçmişi, IPTV adresleri.
- **Neden:** yedeklemek ve kendi cihazlarınız arasında eşitlemek için.
- **Kim görür:** veri cihazınızla kendi Google Drive'ınız arasında gider; geliştiriciyle ya da başkasıyla paylaşılmaz, satılmaz, reklam için kullanılmaz.
- **Nasıl silinir:** Google Drive > Ayarlar > Uygulamaları yönet bölümünden CYBER TV'nin gizli uygulama verilerini silebilir, [Google hesabınızın bağlantılar sayfasından](https://myaccount.google.com/connections) erişimi kaldırabilirsiniz.

## Yayınlar

Yayınlar, kanal logoları ve yayın akışı ilgili sitelerden alınır. Bu siteler, her internet bağlantısında olduğu gibi IP adresinizi görebilir. Kanal listesi ve güncellemeler GitHub'dan indirilir.

## İletişim

Sorular için bu deponun [Issues](https://github.com/farukmaltas/cyber-tv-liste/issues) bölümünü kullanabilirsiniz.
