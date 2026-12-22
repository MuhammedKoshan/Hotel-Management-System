# Otel yönetim sistemi • Sözlü sunum rehberi

## 1. Veritabanı nerede kurulu?

Bu Mac’te PostgreSQL 19.0 çalışıyor. Veritabanının adı `hotel`, bağlantı adresi `127.0.0.1:5432`, veri dizini `/Library/PostgreSQL/19/data`. Django, `config/settings.py` satır 77–82 üzerinden PostgreSQL’e bağlanıyor. Bağlantı bilgilerini ortam değişkenlerinden alıyor.

```bash
cd ~/Downloads/hotel-management-system
source .venv312/bin/activate
python manage.py show_database
python manage.py runserver
```

İlk komutlardan sonra tabloları, sütunları ve oda sayılarını göster. Son komut web sunucusunu açar. pgAdmin’de yerel sunucuyu açıp Databases → hotel → Schemas → public → Tables yolunu izle. Query Tool içinde HMS-demo.sql dosyasındaki sorguları tek tek çalıştır. Bağlantı parolasını, .env dosyasını, personel kayıtlarını veya gerçek misafir bilgilerini ekrana getirme.

`accounts/management/commands/show_database.py` satır 12–35 canlı veritabanını okur. Satır 36–39’deki şifreleme ve sorgu örnekleri kurgusaldır. Kayıt sayısı sıfırsa önce bunu söyle. Örnek çıktı, kayıt varmış gibi yorumlanmamalı.

## 2. Kimlik numarası veritabanında nasıl gizleniyor?

“Kimlik numarasını kaydetmeden önce şifreliyorum. Aynı kimlik tekrar girildiğinde bunu anlayabilmek için ikinci bir anahtarla sabit bir karşılaştırma değeri üretiyorum.”

- `stays/models.py` satır 8–22 iki sütunu ve gösterim kuralını tanımlar. `identity_number` artık bir Python özelliğidir. Bu adla düz metin sütunu yoktur.
- `stays/privacy.py` satır 9–20 boşlukları temizler, harfleri büyütür, Fernet ile şifreler ve HMAC-SHA256 ile karşılaştırma değeri üretir. Aynı kimliğin şifreli çıktısı değişebilir. Karşılaştırma değeri aynı kalır. UNIQUE kısıtı ikinci kaydı engeller.
- `stays/migrations/0004_guest_privacy.py` eski kayıtları dönüştürür ve eski sütunu kaldırır. Yerel geçiş sırasında misafir tablosu boştu.
- Detay ekranı en fazla son dört karakteri gösterir. Düzenleme formu kimliği geri göndermez. Boş bırakırsan mevcut kimlik korunur.
- İsim, telefon ve e-posta hâlâ okunabilir durumdadır. Veritabanının tamamı şifrelenmiş değildir. Uygulama anahtarlara erişebildiği için kimliği çözebilir.

## 3. Try-catch nasıl çalışıyor?

Resepsiyon hesabıyla kurgusal bir misafir oluştur. Örneğin kimlik DEMO-12345, telefon 5551234567 ve e-posta demo@example.org olsun. Aynı kimlikle tekrar kayıt dene.

`stays/views.py` satır 75–88 içinde `try` kayıt işlemini dener. İçteki `transaction.atomic()` hata durumunda o işlemi geri alır. Python’daki `except IntegrityError` bölümü PostgreSQL’in 23505 benzersizlik hatasını forma yansıtır. Diğer hatalar yeniden yükseltilir. İlk kayıt korunur. Satır 97–103 rezervasyonu olan misafirin silinmesini engeller.

`templates/room_summary.html` satır 8–22 gerçek JavaScript try/catch örneğidir. Sunucu başarısız bir HTTP yanıtı verirse kod hata üretir. catch kullanıcıya anlaşılır bir mesaj gösterir.

## 4. SQL injection için ne yapıldı?

“Misafir aramasını Django ORM ile yapıyorum. Kullanıcının yazdığı metin SQL komutuna doğrudan eklenmiyor. Sorgu ve değerler ayrı taşınıyor.”

`stays/views.py` satır 51–59 içindeki filter ve Q ifadelerini göster. `show_database` çıktısında SQL içinde %s görünür. O'Neil soyadı ayrı parametredir. `stays/test_security.py` içinde test_query_parameters arama sorgusunda bunu doğrular. Veritabanı gösterim komutundaki sabit SQL sorguları kullanıcı girdisi kabul etmez.

## 5. E-posta kontrol ediliyor mu?

`stays/models.py` satır 24, `stays/views.py` satır 30–32 ve 78. ModelForm, EmailField üzerinden biçimi sunucuda kontrol eder. Geçersiz adresi reddeder. Boş bırakmak serbesttir. Adrese doğrulama bağlantısı gönderilmez. Adresin gerçekten o kişiye ait olduğunu doğrulamıyoruz.

## 6. API’ye nereden bağlandın?

“Uygulamanın kendi JSON API’sini yazdım. Resepsiyon ve yönetici paneli bu API’yi oturum bilgisiyle çağırıyor.”

1. Tarayıcıda geliştirici araçlarından Network sekmesini aç. Resepsiyon panelini yenile ve summary isteğine tıkla.
2. `templates/room_summary.html` satır 9 fetch ile GET isteği gönderir.
3. `config/urls.py` satır 11 isteği `inventory/api.py` satır 10–19 içindeki room_summary fonksiyonuna yönlendirir.
4. Fonksiyon oturumu ve rolü kontrol eder. PostgreSQL’de odaları duruma göre sayar. JSON yanıtında sadece Available, Occupied ve Cleaning sayılarını döndürür. Bu sayılar şu anki durumu gösterir. İleri tarihli rezervasyon uygunluğu ayrı hesaplanır.
5. Giriş yoksa 401, temizlik hesabında 403, POST isteğinde 405 döner. Dış servise bağlanılmaz.

## 7. Başka hangi güvenlik önlemleri var?

`config/settings.py` satır 30–33 parola özetleme için Argon2 kullanır. Kimlik şifrelemesinden farklı olarak parolayı geri çözmeyiz. Satır 48 CSRF kontrolünü etkinleştirir. `stays/reservation_views.py` satır 17–27 sunucu tarafında rol kontrolü yapar. Resepsiyon misafir ve rezervasyonları değiştirebilir. Yönetici bu ekranları okuyabilir. Temizlik görevlisi erişemez.

```bash
python manage.py test stays.test_security stays.test_guests -v 2
python manage.py test
```

İlk komut ayrı test veritabanında misafir ve güvenlik senaryolarını çalıştırır. İkinci komut tüm testleri çalıştırır. Sunum için gerçek müşteri bilgisi kullanma.

## Sınırlar ve anahtarların korunması

Bu yerel ders ortamında DEBUG kapalıdır. PostgreSQL bağlantısı halen süper kullanıcı yetkisine sahiptir. Canlı kullanımdan önce uygulama için sınırlı yetkili bir hesap, HTTPS, güvenli oturum ve CSRF çerezleri ve uygun HSTS ayarları gerekir. İki misafir anahtarını veritabanı yedeğinden ayrı ve güvenli sakla. Mevcut veritabanını geri yüklerken özgün anahtarları kullan. Yeni anahtar üretmek eski kimlikleri kurtarmaz.

Teknik kaynaklar arasında [Django güvenlik belgeleri](https://docs.djangoproject.com/en/5.2/topics/security/), [form alanları](https://docs.djangoproject.com/en/5.2/ref/forms/fields/#emailfield) ve [Fernet belgeleri](https://cryptography.io/en/latest/fernet/) bulunur.
