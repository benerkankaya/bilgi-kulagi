# Kurulum (sadece senin yapabileceğin adımlar)

## A. Instagram + Meta (yaklaşık 20 dk)
1. Instagram hesabı: kullanıcı adı `bilgikulagi`, **Professional (Business)** hesaba çevir.
2. Bir **Facebook Sayfası** oluştur ve Instagram hesabına bağla (Instagram → Ayarlar → Hesap merkezi / Sayfa bağla).
3. https://developers.facebook.com → **Create App** → tür: *Business*. Ürün olarak **Instagram Graph API** (veya "Instagram API with Facebook Login") ekle.
4. https://business.facebook.com → İşletme ayarları → **Kullanıcılar → Sistem kullanıcıları** → yeni sistem kullanıcısı (Admin) → Sayfaya ve Instagram hesabına varlık olarak ata.
5. Sistem kullanıcısı için **token oluştur**: uygulamayı seç, süre **"Asla"**, izinler:
   `instagram_basic`, `instagram_content_publish`, `pages_show_list`, `pages_read_engagement`.
   (Sistem kullanıcısı tokenı süresiz; normal 60 günlük token her 2 ayda bir yenileme ister.)
6. **IG_USER_ID**: Graph API Explorer'da `me/accounts` → sayfa id → `{page-id}?fields=instagram_business_account` → dönen `id`.

> Uygulama "Development" modunda, sadece kendi hesabına yayın için yeterli; App Review gerekmez.

## B. GitHub
1. Yeni **public** repo aç (görseller `raw.githubusercontent.com` üzerinden Instagram'a verilir; private repoda çalışmaz). Örn: `bilgi-kulagi`.
2. Bu klasörü repoya yükle (`git init`, `git remote add`, `git push`).
3. Repo → Settings → Secrets and variables → Actions → şunları ekle:
   - `IG_USER_ID`
   - `IG_ACCESS_TOKEN`
   - `ANTHROPIC_API_KEY` (https://console.anthropic.com)
4. Settings → Actions → General → Workflow permissions: **Read and write**.

## C. Test
1. Actions → "İçerik üret" → **Run workflow** → `queue/` ve `images/` dolmalı.
2. Actions → "Instagram'a yayınla" → Run workflow, `dry_run = 1` → log'da "[DRY] yayınlanırdı" görmelisin.
3. Her şey yolundaysa `dry_run = 0` ile gerçek bir gönderi dene.

## Günlük akış
- 03:00 TR: yarının 4 gönderisi üretilir ve kuyruğa girer.
- 09:05 / 13:05 / 18:05 / 21:05 TR: zamanı gelen gönderi yayınlanır.

## Notlar
- Gönderileri yayınlanmadan önce görmek istersen `queue/` klasörüne göz at; istemediğin dosyayı sil.
- Hata olursa publish workflow kırmızı olur, GitHub sana e-posta atar.
- Instagram API günlük 100 yayın sınırı; 4/gün çok altında.
