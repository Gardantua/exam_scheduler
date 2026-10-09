# Sınav planlama uygulaması

Üniversite sınavları için tarih, derslik ve oturma düzeni planlamak üzere geliştirdiğim Python masaüstü uygulaması. Ders ve öğrenci listelerini Excel'den alıp öğrencilerin sınav çakışmalarını ve derslik kapasitesini birlikte ele almaya çalıştım.

## Neler yapıyor?

- Ders, öğrenci ve derslik yönetimi; Excel dosyasından veri aktarma.
- Tarih aralığı, sınav süresi ve ara süreye göre greedy planlama.
- Öğrenci çakışması ve sınıf seviyesine göre günlük sınav sınırı kontrolleri.
- Oturma düzeni görüntüleme ve PDF çıktısı.
- Admin ve bölüm koordinatörü için ayrı ekran akışları.

Arayüz CustomTkinter, veri tabanı SQLite; Excel için pandas/openpyxl, PDF için fpdf2 kullanılıyor. Planlama [planner.py](planner.py), veri erişimi [db_manager.py](db_manager.py) içinde.

## İlk kurulum

```bash
python -m venv .venv
python -m pip install customtkinter pandas openpyxl fpdf2 pillow
python dbMaker.py
python desktopApp.py
```

Paketleri sanal ortamı etkinleştirerek yükle. Komutları repo kökünde çalıştır; logo ve font dosyaları buradan okunuyor. **`dbMaker.py` şema dosyasındaki tabloları silip yeniden oluşturur. Mevcut veri tabanında tekrar çalıştırma.** İlk kurulum boş bir yerel kopyada yapılmalı.

Demo koordinatör hesabı: `bilgisayar_coord@kocaeli.edu.tr` / `12345`. Bu, yalnız örnek yerel hesaptır; gerçek üniversite hesabı değildir.

## Durum

Ders projesi olarak saklıyorum. Parolalar veri tabanında düz metin tutuluyor; bu haliyle gerçek kullanıcı/öğrenci verisi için uygun değil. Greedy yaklaşım uygulanabilir bir plan arar, her veri için çözüm veya en iyi plan garantisi vermez. Kendi Excel ve SQLite dosyalarını repoya eklememelisin.
