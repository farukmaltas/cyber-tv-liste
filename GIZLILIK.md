# CYBER TV gizlilik bildirimi

CYBER TV kişisel kullanım için yapılmış bir canlı televizyon uygulamasıdır. Reklam ve kullanım izleme içermez; geliştiriciye ait bir sunucuya kişisel veri göndermez.

## Cihazda saklananlar

Favoriler, listeler, ayarlar, izleme geçmişi, PIN ve eklenen IPTV adresleri cihazda saklanır.

Cihazınızda Android'in kendi Google yedeklemesi açıksa favoriler, listeler ve ayarlar (PIN'in özeti dahil) Android tarafından Google hesabınıza yedeklenir. Bunu cihaz ayarlarından kapatabilirsiniz. İzleme geçmişi ve IPTV adresleri bu yedeğe girmez.

## Google hesabı (isteğe bağlı)

Google hesabınızı bağlarsanız uygulama yalnızca `drive.file` iznini ister. Bu izinle Google Drive'ınızda `CYBER TV yedek.json` adlı tek bir dosya oluşturur ve kullanır. Drive'ınızdaki diğer dosyaları göremez. Google şifreniz uygulamaya yazılmaz.

- **Ne saklanır:** favoriler, listeler, gizli ve kilitli kanallar, kanal sırası.
- **Ne saklanmaz:** PIN, izleme geçmişi, IPTV adresleri, diğer ayarlar.
- **Neden:** yedeklemek ve kendi cihazlarınız arasında eşitlemek için.
- **Kim görür:** veri cihazınızla kendi Google Drive'ınız arasında gider; geliştiriciyle ya da başkasıyla paylaşılmaz, satılmaz, reklam için kullanılmaz.
- **Cihazda ne durur:** şifrelenmiş giriş izni ve hangi hesabın bağlı olduğunu göstermek için e-posta adresiniz. Uygulamada **Çıkış yap** deyince silinir.
- **Nasıl silinir:** dosyayı Drive'ınızdan silebilir, [Google hesabınızın bağlantılar sayfasından](https://myaccount.google.com/connections) erişimi kaldırabilirsiniz.

## Yayınlar

Yayınlar, kanal logoları ve yayın akışı ilgili sitelerden alınır. Bu siteler, her internet bağlantısında olduğu gibi IP adresinizi görebilir. Kanal listesi ve güncellemeler GitHub'dan indirilir.

## İletişim

Sorular için bu deponun [Issues](https://github.com/farukmaltas/cyber-tv-liste/issues) bölümünü kullanabilirsiniz.
