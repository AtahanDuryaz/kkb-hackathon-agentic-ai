# RG Scraper - Resmi Gazete Yasaklama Kararları Scraper

Resmi Gazete'den yasaklama kararlarını otomatik olarak çeken, işleyen ve veritabanına kaydeden Python uygulaması.

## 📁 Proje Yapısı

```
.
├── rg_scraper/              # Ana modül
│   ├── __init__.py         # Modül başlatıcı
│   ├── cli.py              # Komut satırı arayüzü (Typer)
│   ├── config.py           # Konfigürasyon yönetimi
│   ├── db.py               # Veritabanı bağlantı ve işlemleri
│   ├── models.py           # SQLAlchemy ORM modelleri
│   ├── parser.py           # PDF parser ve OCR
│   └── utils.py            # Yardımcı fonksiyonlar
├── .env.example            # Örnek environment dosyası
├── requirements.txt        # Python bağımlılıkları
└── README.md              # Bu dosya
```

## 🚀 Kurulum

### 1. Gereksinimleri Yükle

```bash
pip install -r requirements.txt
```

### 2. Environment Dosyasını Ayarla

```bash
cp .env.example .env
```

`.env` dosyasını düzenleyerek ayarlarınızı yapılandırın:

```env
DATABASE_URL=sqlite:///./yasaklar.db
RATE_LIMIT=1.5
USE_GPU=True
LOG_LEVEL=INFO
```

### 3. Veritabanını Başlat

```python
from rg_scraper.db import init_db
init_db()
```

## 💻 Kullanım

### CLI ile Kullanım

```bash
# Belirli bir tarih için scraping yap
python -m rg_scraper.cli scrape 20251129

# GPU kullanmadan scraping
python -m rg_scraper.cli scrape 20251129 --cpu

# Veritabanına kaydetmeden sadece JSON çıktı
python -m rg_scraper.cli scrape 20251129 --no-db -o output.json

# Şirket arama
python -m rg_scraper.cli search --name "ABC Teknoloji"
python -m rg_scraper.cli search --tax "1234567890"

# İstatistikler
python -m rg_scraper.cli stats
```

### Python Kodu ile Kullanım

```python
from rg_scraper.parser import RGPDFParser
from rg_scraper.db import get_db, init_db

# Veritabanını başlat
init_db()

# Parser oluştur
parser = RGPDFParser(use_gpu=True)

# PDF indir ve işle
pdf_data = parser.download_pdf("20251129")

if pdf_data:
    parser.init_ocr()
    
    for page_num, img in parser.extract_ban_pages(pdf_data):
        data = parser.process_page(img, page_num)
        
        # Veritabanına kaydet
        with get_db() as db:
            save_ban_record(db, data)
```

## 🛠️ Modüller

### `config.py`
Environment değişkenlerini yönetir:
- Database URL
- Rate limiting
- GPU kullanımı
- OCR ayarları

### `utils.py`
Yardımcı fonksiyonlar:
- `normalize_tr(text)`: Türkçe karakterleri normalize eder
- `clean_ocr(text)`: OCR çıktısını temizler
- `extract_number(text)`: Metinden sayı çıkarır
- `is_valid_tax_number(tax_no)`: Vergi no doğrulama
- `is_valid_tc_number(tc_no)`: TC kimlik no doğrulama

### `parser.py`
PDF işleme ve OCR:
- PDF indirme (TLS/SSL desteği)
- Sayfa çıkarma (state machine logic)
- OCR ile veri çıkarma
- Tablo parsing

### `db.py` & `models.py`
Veritabanı işlemleri:
- SQLAlchemy ORM modelleri
- CRUD operasyonları
- İlişkisel veri yapısı

## 📊 Veritabanı Şeması

### `ban_records` Tablosu
- `yasak_kayit_no`: Yasaklama kayıt numarası
- `ikn`: İhale kayıt numarası
- `firma_unvan`: Yasaklı firma ünvanı
- `vergi_no`: Vergi numarası
- `tc_no`: TC kimlik numarası
- `idare_unvan`: İhaleyi yapan idare
- `yasak_suresi`: Yasaklama süresi

### `shareholders` Tablosu
- `ban_record_id`: İlişkili yasaklama kaydı
- `unvan`: Ortak ünvanı
- `kimlik_no`: Vergi/TC numarası

## 🔧 Geliştirme

### Testler Çalıştırma

```bash
pytest tests/
```

### Linting

```bash
flake8 rg_scraper/
black rg_scraper/
```

## 📝 Lisans

MIT License

## 🤝 Katkıda Bulunma

Pull request'ler memnuniyetle karşılanır!

## ⚠️ Notlar

- GPU kullanımı için CUDA yüklü olmalıdır
- Rate limiting'e dikkat edin (RATE_LIMIT ayarı)
- PDF indirme için TLS/SSL uyumluluğu sağlanmıştır

## 📧 İletişim

Sorularınız için issue açabilirsiniz.
