# 📦 RG SCRAPER - PROJE YAPISI

## 🎯 Proje Özeti

Resmi Gazete'den yasaklama kararlarını otomatik olarak çeken, OCR ile işleyen ve veritabanına kaydeden profesyonel Python backend uygulaması.

## 📁 Dosya Yapısı

```
kkb-hackathon-agentic-ai-KKB-Frontend-Feature/
│
├── rg_scraper/                    # 🏗️ Ana Modül Paketi
│   ├── __init__.py               # Modül başlatıcı (exports)
│   ├── cli.py                    # 🖥️ CLI (Typer ile komut satırı arayüzü)
│   ├── config.py                 # ⚙️ Konfigürasyon yönetimi (.env okuma)
│   ├── db.py                     # 🗄️ Veritabanı bağlantı ve işlemleri
│   ├── models.py                 # 📊 SQLAlchemy ORM modelleri (BanRecord, Shareholder)
│   ├── parser.py                 # 📄 PDF parser ve OCR (RGPDFParser class)
│   └── utils.py                  # 🛠️ Utility fonksiyonlar (normalize_tr, clean_ocr)
│
├── .env.example                  # 📝 Örnek environment dosyası
├── .gitignore                    # 🚫 Git ignore kuralları
├── requirements.txt              # 📦 Python bağımlılıkları
├── setup_test.py                 # 🧪 Kurulum test script'i
├── README_RG_SCRAPER.md          # 📖 Detaylı dokümantasyon
│
├── app.py                        # 🌐 Streamlit web arayüzü
├── tool_banned_check.py          # 🔧 Standalone scraper tool (eski versiyon)
│
└── data_sources/                 # 📁 Veri kaynakları modülleri
    ├── __init__.py
    ├── corporate.py
    ├── dashboard.py
    ├── evidence.py
    └── sentiment.py
```

## 🗂️ Modül Detayları

### 1. `rg_scraper/__init__.py`
**Amaç:** Modül başlatıcı ve public API  
**Exports:** `settings`, `normalize_tr`, `clean_ocr`

### 2. `rg_scraper/cli.py`
**Amaç:** Komut satırı arayüzü (Typer)  
**Komutlar:**
- `scrape <date>` - Belirli tarih için scraping
- `search` - Veritabanında arama
- `stats` - İstatistikler

**Kullanım:**
```bash
python -m rg_scraper.cli scrape 20251129
python -m rg_scraper.cli search --name "ABC Teknoloji"
```

### 3. `rg_scraper/config.py`
**Amaç:** Konfigürasyon yönetimi  
**Sınıflar:** `Settings`

**Ayarlar:**
- `DATABASE_URL` - Veritabanı bağlantı string
- `RATE_LIMIT` - Rate limiting (saniye)
- `USE_GPU` - OCR için GPU kullanımı
- `LOG_LEVEL` - Log seviyesi
- `OCR_CONFIDENCE_THRESHOLD` - OCR güven eşiği
- `PDF_RESOLUTION_SCALE` - PDF render çözünürlüğü

### 4. `rg_scraper/db.py`
**Amaç:** Veritabanı bağlantı ve CRUD işlemleri  
**Fonksiyonlar:**
- `init_db()` - Tabloları oluştur
- `get_db()` - Context manager (session)
- `save_ban_record()` - Kayıt kaydetme
- `search_company()` - Şirket arama

**SQLAlchemy:** Engine, SessionLocal, Base

### 5. `rg_scraper/models.py`
**Amaç:** ORM Modelleri  
**Modeller:**

#### `BanRecord` Tablosu
- `yasak_kayit_no` (String, unique)
- `ikn` (String)
- `firma_unvan` (String, indexed)
- `vergi_no` (String, indexed)
- `tc_no` (String)
- `idare_unvan` (String)
- `yasak_suresi` (String)
- `rg_tarihi` (Date)
- İlişki: `ortaklar` → `Shareholder`

#### `Shareholder` Tablosu
- `ban_record_id` (ForeignKey)
- `unvan` (String)
- `kimlik_no` (String)

### 6. `rg_scraper/parser.py`
**Amaç:** PDF parsing ve OCR  
**Sınıflar:** `RGPDFParser`, `TLSAdapter`

**Metodlar:**
- `download_pdf(date_str)` - PDF indir
- `extract_ban_pages(pdf_bytes)` - Yasaklama sayfalarını çıkar
- `init_ocr()` - EasyOCR başlat
- `process_page(img, page_num)` - Sayfayı işle

**Özellikler:**
- TLS/SSL uyumluluğu
- State machine logic (Çeşitli İlanlar tespiti)
- Rate limiting

### 7. `rg_scraper/utils.py`
**Amaç:** Yardımcı fonksiyonlar  
**Fonksiyonlar:**

| Fonksiyon | Açıklama |
|-----------|----------|
| `normalize_tr(text)` | Türkçe → Latin, uppercase |
| `clean_ocr(text)` | OCR temizleme |
| `extract_number(text)` | Sayı çıkarma |
| `clean_company_name(name)` | Şirket adı temizleme |
| `is_valid_tax_number(tax_no)` | Vergi no validasyon (10 hane) |
| `is_valid_tc_number(tc_no)` | TC no validasyon (11 hane) |
| `format_date(date_str)` | YYYYMMDD → YYYY-MM-DD |

## 📦 Bağımlılıklar (`requirements.txt`)

### Web & PDF
- `requests` - HTTP istekleri
- `PyMuPDF` - PDF işleme

### Computer Vision & OCR
- `opencv-python` - Görüntü işleme
- `easyocr` - OCR
- `torch` - Deep learning (GPU)

### Database
- `SQLAlchemy` - ORM
- `psycopg2-binary` - PostgreSQL
- `alembic` - Migrations

### CLI & Utils
- `typer` - CLI framework
- `rapidfuzz` - Fuzzy matching
- `python-dotenv` - Environment variables

## ⚙️ Konfigürasyon (`.env.example`)

```env
# Veritabanı
DATABASE_URL=sqlite:///./yasaklar.db

# Scraper
RATE_LIMIT=1.5
USE_GPU=True
LOG_LEVEL=INFO

# OCR
OCR_LANGUAGE=tr
OCR_CONFIDENCE_THRESHOLD=0.5

# PDF
PDF_RESOLUTION_SCALE=2.5
DOWNLOAD_TIMEOUT=60
PROCESSING_TIMEOUT=300
```

## 🚀 Kurulum ve Kullanım

### 1. Kurulum
```bash
# Bağımlılıkları yükle
pip install -r requirements.txt

# Environment dosyasını oluştur
cp .env.example .env

# Test et
python setup_test.py
```

### 2. Kullanım Örnekleri

#### CLI ile
```bash
# Scraping yap
python -m rg_scraper.cli scrape 20251129

# GPU'suz çalıştır
python -m rg_scraper.cli scrape 20251129 --cpu

# Arama yap
python -m rg_scraper.cli search --name "ABC Teknoloji"
python -m rg_scraper.cli search --tax "1234567890"

# İstatistikler
python -m rg_scraper.cli stats
```

#### Python ile
```python
from rg_scraper.parser import RGPDFParser
from rg_scraper.db import init_db, get_db

# Veritabanını başlat
init_db()

# Parser oluştur
parser = RGPDFParser(use_gpu=True)

# PDF işle
pdf_data = parser.download_pdf("20251129")
if pdf_data:
    parser.init_ocr()
    for page_num, img in parser.extract_ban_pages(pdf_data):
        data = parser.process_page(img, page_num)
        print(data)
```

## 🧪 Test Script (`setup_test.py`)

Modül import'larını, utility fonksiyonlarını ve veritabanını test eder:

```bash
python setup_test.py
```

**Test edilen:**
- ✅ Tüm modül import'ları
- ✅ `normalize_tr()` fonksiyonu
- ✅ `clean_ocr()` fonksiyonu
- ✅ Konfigürasyon validasyonu
- ✅ Veritabanı bağlantısı

## 🎯 Özellukler

✅ **Modüler Mimari** - Ayrı modüller (parser, db, utils)  
✅ **ORM** - SQLAlchemy ile tip-güvenli veritabanı  
✅ **CLI** - Typer ile profesyonel komut satırı  
✅ **OCR** - EasyOCR ile Türkçe metin tanıma  
✅ **TLS/SSL** - Resmi Gazete uyumluluğu  
✅ **Rate Limiting** - Sunucu koruması  
✅ **Konfigürasyon** - .env ile esnek ayarlar  
✅ **Utilities** - Türkçe normalizasyon ve temizleme  
✅ **Type Hints** - Python type annotations  
✅ **Docstrings** - Detaylı dokümantasyon  

## 📊 Veri Akışı

```
1. CLI/API Request
   ↓
2. RGPDFParser.download_pdf() → PDF bytes
   ↓
3. RGPDFParser.extract_ban_pages() → Images (state machine)
   ↓
4. RGPDFParser.process_page() → OCR + parsing
   ↓
5. utils.normalize_tr() + clean_ocr() → Cleaned data
   ↓
6. db.save_ban_record() → SQLAlchemy ORM
   ↓
7. Database (SQLite/PostgreSQL)
```

## 🔐 Güvenlik

- ✅ Environment variables (.env)
- ✅ .gitignore (secrets koruması)
- ✅ SQL Injection koruması (ORM)
- ✅ Rate limiting
- ✅ Timeout ayarları

## 📝 TODO / Gelecek Geliştirmeler

- [ ] `parser.py` - OCR tablo parsing logic
- [ ] `cli.py` - Ana scraping fonksiyonu entegrasyonu
- [ ] `db.py` - CRUD fonksiyonları implementasyonu
- [ ] Unit testler (pytest)
- [ ] Logging sistemi
- [ ] API endpoint'leri (FastAPI)
- [ ] Docker container
- [ ] CI/CD pipeline

## 👨‍💻 Geliştirici Notları

### Türkçe Karakter Normalizasyonu
`normalize_tr()` fonksiyonu özellikle önemli çünkü:
- Resmi Gazete'de İ/i karışıklığı var
- OCR Türkçe karakterleri yanlış okuyabiliyor
- String matching için kritik

### State Machine Logic
`parser.py` içinde:
1. "ÇEŞİTLİ İLÂNLAR" başlığını bul
2. "YASAKLAMA KARARI" anahtar kelimesini ara
3. Footer "-1" kontrolü yap
4. Sayfayı işle

### Veritabanı İlişkileri
- `BanRecord` 1 → N `Shareholder`
- Cascade delete ayarlanmış
- Index'ler performans için

---

**Versiyon:** 1.0.0  
**Yazar:** RG Scraper Team  
**Tarih:** 2025-12-09
