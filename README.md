# RG Scraper - Resmi Gazete Yasak Kaydı Otomasyonu

> **KKB Hackathon - Agentic AI Projesi**  
> Resmi Gazete PDF'lerinden yasak kayıtlarını otomatik olarak parse eden, veritabanına kaydeden ve FastAPI üzerinden rapor oluşturan tam entegre sistem.

---

## 📋 İçindekiler

- [Proje Genel Bakış](#proje-genel-bakış)
- [Özellikler](#özellikler)
- [Mimari](#mimari)
- [Kurulum](#kurulum)
  - [Docker ile Kurulum (Önerilen)](#docker-ile-kurulum-önerilen)
  - [Manuel Kurulum](#manuel-kurulum)
- [Kullanım](#kullanım)
  - [CLI Komutları](#cli-komutları)
  - [FastAPI Mikroservisi](#fastapi-mikroservisi)
  - [Docker Compose](#docker-compose)
- [Konfigürasyon](#konfigürasyon)
- [API Dokümantasyonu](#api-dokümantasyonu)
- [Test](#test)
- [Deployment](#deployment)
- [Proje Yapısı](#proje-yapısı)
- [Geliştirme](#geliştirme)

---

## 🎯 Proje Genel Bakış

**RG Scraper**, Resmi Gazete'de yayınlanan kamu ihale yasaklarını otomatik olarak:
1. **Scrape eder** (PDF'lerden parse)
2. **Veritabanına kaydeder** (PostgreSQL/SQLite)
3. **Rapor oluşturur** (FastAPI mikroservisi)
4. **Analiz eder** (Sentiment, Dashboard, Timeline)

### Temel Bileşenler

| Bileşen | Teknoloji | Açıklama |
|---------|-----------|----------|
| **rg_scraper_core** | Python 3.11, PDFPlumber, SQLAlchemy | PDF parser & CLI |
| **report_service** | FastAPI, Uvicorn, Pydantic | REST API mikroservisi |
| **Database** | PostgreSQL 15 / SQLite | Yasak kayıtları DB |
| **Orchestration** | Docker Compose | Servis yönetimi |

---

## ✨ Özellikler

### 🔍 RG Scraper Core
- ✅ **PDF Parsing**: Resmi Gazete PDF'lerinden metin çıkarma
- ✅ **Fuzzy Matching**: Firma adları için akıllı eşleştirme
- ✅ **Date Range Calculation**: Yasak süresi hesaplama
- ✅ **Turkish Character Normalization**: Türkçe karakter desteği
- ✅ **Partner Extraction**: Ortak bilgileri parse etme
- ✅ **Idempotent Upsert**: Çift kayıt engelleme
- ✅ **CLI Interface**: Backfill, daily, deactivate komutları

### 🚀 Report Service (FastAPI)
- ✅ **REST API**: `/generate_report`, `/check_ban` endpoints
- ✅ **Multi-Schema Response**: Corporate, Evidence, Sentiment, Dashboard
- ✅ **Executive Summary**: Markdown formatında özet rapor
- ✅ **Timeline Events**: Kronolojik yasak zaman çizelgesi
- ✅ **Sentiment Analysis**: Active=Negative, Passive=Neutral
- ✅ **CORS Support**: Frontend entegrasyonu

### 🧪 Testing & QA
- ✅ **57+ Test Case**: pytest ile kapsamlı testler
- ✅ **Idempotency Tests**: Upsert fonksiyonu doğrulaması
- ✅ **In-Memory DB**: SQLite ile izole testler
- ✅ **Coverage Report**: HTML coverage raporları

---

## 🏗️ Mimari

```
┌─────────────────────────────────────────────────────────────┐
│                     DOCKER COMPOSE                          │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐     │
│  │  PostgreSQL  │  │ RG Scraper   │  │   Report     │     │
│  │   Database   │◄─┤    Core      │◄─┤   Service    │     │
│  │   (Port:     │  │  (CLI)       │  │  (FastAPI)   │     │
│  │    5432)     │  │              │  │  (Port:8000) │     │
│  └──────────────┘  └──────────────┘  └──────────────┘     │
│         │                 │                  ▲              │
│         │                 │                  │              │
│         ▼                 ▼                  │              │
│  ┌──────────────────────────────────────────┘              │
│  │          rg_network (Bridge)                            │
│  └─────────────────────────────────────────────────────────┘
│                                                             │
└─────────────────────────────────────────────────────────────┘
         │                                      ▲
         │                                      │
         ▼                                      │
┌─────────────────┐                  ┌──────────────────┐
│  Resmi Gazete   │                  │   Streamlit App  │
│   PDF Source    │                  │   (Frontend)     │
└─────────────────┘                  └──────────────────┘
```

---

## 🚀 Kurulum

### Gereksinimler

- **Docker** 20.10+ & **Docker Compose** 2.0+ (önerilen)
- **Python** 3.10+ (manuel kurulum için)
- **PostgreSQL** 15+ (manuel kurulum için)

---

## 🐳 Docker ile Kurulum (Önerilen)

### 1. Projeyi Klonlayın

```bash
git clone https://github.com/your-org/rg-scraper.git
cd rg-scraper
```

### 2. .env Dosyası Oluşturun

```bash
# .env
POSTGRES_PASSWORD=your_secure_password_here
```

### 3. Docker Compose ile Başlatın

```bash
# Tüm servisleri başlat (PostgreSQL + API)
docker-compose up -d

# Logları izle
docker-compose logs -f
```

### 4. İlk Backfill (PDF Parse)

```bash
# Son 30 günün PDF'lerini parse et
docker-compose run --rm scraper backfill --days 30

# Belirli tarih aralığı
docker-compose run --rm scraper backfill --start-date 2024-01-01 --end-date 2024-12-31
```

### 5. API'yi Test Edin

```bash
# Health check
curl http://localhost:8000/health

# Rapor oluştur
curl -X POST http://localhost:8000/generate_report \
  -H "Content-Type: application/json" \
  -d '{
    "firm_name": "ABC İnşaat A.Ş.",
    "tax_id": "1234567890",
    "registry_no": "12345"
  }'
```

---

## 💻 Manuel Kurulum

### 1. Python Ortamı Oluşturun

```bash
# Virtual environment
python -m venv venv

# Activate (Windows)
venv\Scripts\activate

# Activate (Linux/macOS)
source venv/bin/activate
```

### 2. Bağımlılıkları Yükleyin

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

### 3. PostgreSQL Kurulumu

```bash
# Ubuntu/Debian
sudo apt-get install postgresql-15

# macOS
brew install postgresql@15

# Windows
# https://www.postgresql.org/download/windows/
```

### 4. Veritabanı Oluşturun

```sql
-- PostgreSQL shell
CREATE DATABASE rg_yasak ENCODING 'UTF8' LC_COLLATE 'tr_TR.UTF-8' LC_CTYPE 'tr_TR.UTF-8';
CREATE USER rg_admin WITH PASSWORD 'your_password';
GRANT ALL PRIVILEGES ON DATABASE rg_yasak TO rg_admin;
```

### 5. .env Dosyası Yapılandırın

```bash
# .env
DATABASE_URL=postgresql://rg_admin:your_password@localhost:5432/rg_yasak
RG_DATABASE_URL=postgresql://rg_admin:your_password@localhost:5432/rg_yasak
```

### 6. CLI ile Backfill

```bash
# Backfill (son 30 gün)
python -m rg_scraper.cli backfill --days 30

# Daily (son 7 gün)
python -m rg_scraper.cli daily
```

### 7. FastAPI Başlatın

```bash
# Development (reload ile)
uvicorn report_service:app --reload --port 8000

# Production (multi-worker)
uvicorn report_service:app --host 0.0.0.0 --port 8000 --workers 4
```

---

## 🎮 Kullanım

### CLI Komutları

#### Backfill (Geçmiş PDF'leri Parse Etme)

```bash
# Son 30 günü parse et
python -m rg_scraper.cli backfill --days 30

# Belirli tarih aralığı
python -m rg_scraper.cli backfill --start-date 2024-01-01 --end-date 2024-12-31

# Tüm geçmişi parse et (dikkatli kullanın!)
python -m rg_scraper.cli backfill
```

**Docker ile**:
```bash
docker-compose run --rm scraper backfill --days 30
```

---

#### Daily (Günlük Parse)

```bash
# Son 7 günü parse et
python -m rg_scraper.cli daily

# Custom gün sayısı
python -m rg_scraper.cli daily --days 14
```

**Docker ile**:
```bash
docker-compose run --rm scraper daily
```

---

#### Deactivate Expired (Süresi Dolmuş Yasakları Deaktive Et)

```bash
# Bugün itibariyle süresi dolmuş yasakları deaktive et
python -m rg_scraper.cli deactivate-expired

# Belirli bir tarih için
python -m rg_scraper.cli deactivate-expired --as-of-date 2024-12-01
```

---

### FastAPI Mikroservisi

#### 1. Health Check

```bash
GET http://localhost:8000/health
```

**Response**:
```json
{
  "status": "healthy",
  "timestamp": "2024-12-09T10:30:00Z",
  "database": "connected"
}
```

---

#### 2. Generate Report

```bash
POST http://localhost:8000/generate_report
Content-Type: application/json

{
  "firm_name": "ABC İnşaat A.Ş.",
  "tax_id": "1234567890",
  "registry_no": "12345"
}
```

**Response** (4 şema):
```json
{
  "corporate": {
    "firm_name": "ABC İnşaat A.Ş.",
    "tax_id": "1234567890",
    "registry_no": "12345"
  },
  "evidence": {
    "agent_search_results": [
      {
        "result_no": 1,
        "ban_type": "GEÇICI YASAK",
        "duration": "2 YIL",
        "start_date": "2024-01-15",
        "end_date": "2026-01-15",
        "pdf_url": "https://...",
        "page_no": 42,
        "metadata": {}
      }
    ]
  },
  "sentiment": {
    "has_active_bans": true,
    "sentiment": "negative",
    "confidence": 0.95,
    "risk_level": "high",
    "active_ban_count": 2,
    "passive_ban_count": 1
  },
  "dashboard": {
    "is_banned": true,
    "active_bans": 2,
    "passive_bans": 1,
    "total_bans": 3,
    "earliest_ban_date": "2023-05-10",
    "latest_ban_date": "2024-08-22"
  },
  "final_report": {
    "executive_summary": "# Yasak Durumu Raporu\n\n**Firma:** ABC İnşaat A.Ş.\n...",
    "timeline_events": [
      {
        "date": "2024-01-15",
        "event": "Geçici Yasak Başlangıcı",
        "details": "2 YIL - 2024-01-15 → 2026-01-15"
      }
    ]
  }
}
```

---

#### 3. Check Ban

```bash
POST http://localhost:8000/check_ban
Content-Type: application/json

{
  "firm_name": "ABC İnşaat A.Ş."
}
```

**Response**:
```json
{
  "is_banned": true,
  "active_bans": 2,
  "passive_bans": 1,
  "total_bans": 3,
  "bans": [
    {
      "ban_type": "GEÇICI YASAK",
      "duration": "2 YIL",
      "start_date": "2024-01-15",
      "end_date": "2026-01-15",
      "is_active": true,
      "pdf_url": "https://...",
      "page_no": 42
    }
  ]
}
```

---

### Docker Compose Komutları

```bash
# Tüm servisleri başlat
docker-compose up -d

# Servisleri durdur
docker-compose down

# Servisleri durdur + verileri sil
docker-compose down -v

# Logları izle
docker-compose logs -f api
docker-compose logs -f scraper
docker-compose logs -f db

# Servis durumu
docker-compose ps

# PostgreSQL shell
docker-compose exec db psql -U rg_admin -d rg_yasak

# Belirli bir servisi restart et
docker-compose restart api

# Build ve başlat
docker-compose build
docker-compose up -d
```

---

## ⚙️ Konfigürasyon

### Environment Variables (.env)

| Variable | Açıklama | Örnek Değer | Gerekli |
|----------|----------|-------------|---------|
| `DATABASE_URL` | PostgreSQL connection string (scraper için) | `postgresql://user:pass@localhost:5432/rg_yasak` | ✅ |
| `RG_DATABASE_URL` | PostgreSQL connection string (API için) | `postgresql://user:pass@localhost:5432/rg_yasak` | ✅ |
| `POSTGRES_PASSWORD` | PostgreSQL şifresi (Docker Compose) | `secure_password_2024` | ✅ |
| `LOG_LEVEL` | Log seviyesi | `INFO`, `DEBUG`, `WARNING` | ❌ |
| `PORT` | FastAPI port | `8000` | ❌ |
| `HOST` | FastAPI host | `0.0.0.0` | ❌ |

### .env Dosyası Örneği

```bash
# Database
DATABASE_URL=postgresql://rg_admin:mypassword@localhost:5432/rg_yasak
RG_DATABASE_URL=postgresql://rg_admin:mypassword@localhost:5432/rg_yasak
POSTGRES_PASSWORD=mypassword

# Logging
LOG_LEVEL=INFO

# API
PORT=8000
HOST=0.0.0.0
```

---

## 📚 API Dokümantasyonu

### Swagger UI (Interactive Docs)

FastAPI otomatik olarak interaktif API dokümantasyonu oluşturur:

```bash
# Swagger UI
http://localhost:8000/docs

# ReDoc (alternatif)
http://localhost:8000/redoc

# OpenAPI JSON
http://localhost:8000/openapi.json
```

### Endpoints

| Endpoint | Method | Açıklama |
|----------|--------|----------|
| `/health` | GET | Health check |
| `/generate_report` | POST | 4-şema rapor oluştur |
| `/check_ban` | POST | Yasak durumu kontrolü |

---

## 🧪 Test

### Pytest ile Test Çalıştırma

```bash
# Tüm testleri çalıştır
pytest tests/ -v

# Sadece utils testleri
pytest tests/test_utils.py -v

# Sadece db testleri
pytest tests/test_db.py -v

# Coverage raporu
pytest tests/ --cov=rg_scraper --cov-report=html

# Coverage raporu aç
start htmlcov/index.html  # Windows
open htmlcov/index.html   # macOS
```

### Test Coverage

- ✅ **test_utils.py**: 40+ test case (`normalize_tr`, `calculate_date_range`, `get_date_range`)
- ✅ **test_db.py**: 17+ test case (`upsert_yasak_kaydi` idempotency, deactivate_expired_bans)
- ✅ **test_report_service.py**: Integration testleri (FastAPI endpoints)

**Toplam**: 57+ test case

---

## 🚢 Deployment

### Production Deployment

#### 1. Docker Compose ile Production

```bash
# .env dosyasını yapılandır
POSTGRES_PASSWORD=your_secure_password_here

# Build ve başlat
docker-compose build
docker-compose up -d

# Health check
curl http://localhost:8000/health
```

#### 2. Cron Job (Günlük Scraping)

```bash
# Crontab düzenle
crontab -e

# Her gün 01:00'de daily scraper
0 1 * * * cd /opt/rg-scraper && /usr/local/bin/docker-compose run --rm scraper daily >> /var/log/rg_scraper.log 2>&1
```

Detaylı cron örnekleri için: `crontab.example` dosyasına bakın.

#### 3. Nginx Reverse Proxy (Opsiyonel)

```nginx
server {
    listen 80;
    server_name api.example.com;

    location / {
        proxy_pass http://localhost:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

#### 4. SSL/TLS (Let's Encrypt)

```bash
# Certbot ile SSL sertifikası
sudo certbot --nginx -d api.example.com
```

---

## 📁 Proje Yapısı

```
rg-scraper/
├── rg_scraper/                 # Core scraper modülü
│   ├── __init__.py
│   ├── cli.py                  # CLI komutları
│   ├── config.py               # Konfigürasyon
│   ├── db.py                   # Database fonksiyonları
│   ├── fuzzy.py                # Fuzzy matching
│   ├── models.py               # SQLAlchemy modelleri
│   ├── parser.py               # PDF parser
│   └── utils.py                # Utility fonksiyonları
├── data_sources/               # Pydantic şemaları
│   ├── corporate.py
│   ├── evidence.py
│   ├── sentiment.py
│   └── dashboard.py
├── tests/                      # Test dosyaları
│   ├── test_utils.py           # Utils testleri (40+)
│   ├── test_db.py              # DB testleri (17+)
│   └── README.md               # Test kılavuzu
├── docs/                       # Dokümantasyon
│   ├── DATABASE_MODELS.md
│   ├── REPORT_GENERATION_LOGIC.md
│   ├── REPORT_SERVICE_GUIDE.md
│   └── gorev dagilimlari/
├── app.py                      # Ana CLI uygulama
├── report_service.py           # FastAPI mikroservisi
├── Dockerfile.scraper          # RG Scraper Dockerfile
├── Dockerfile.api              # Report Service Dockerfile
├── docker-compose.yml          # Docker Compose yapılandırma
├── crontab.example             # Cron job örnekleri
├── requirements.txt            # Python bağımlılıkları
├── pytest.ini                  # Pytest yapılandırma
├── .env.example                # Environment variables örneği
└── README.md                   # Bu dosya
```

---

## 👨‍💻 Geliştirme

### Development Environment

```bash
# Virtual environment
python -m venv venv
source venv/bin/activate  # Linux/macOS
venv\Scripts\activate     # Windows

# Bağımlılıkları yükle
pip install -r requirements.txt

# Development mode FastAPI (auto-reload)
uvicorn report_service:app --reload --port 8000

# Run tests
pytest tests/ -v

# Pre-commit hooks (opsiyonel)
pip install pre-commit
pre-commit install
```

### Code Style

```bash
# Black (code formatter)
pip install black
black rg_scraper/ tests/

# Flake8 (linter)
pip install flake8
flake8 rg_scraper/ tests/

# MyPy (type checker)
pip install mypy
mypy rg_scraper/
```

### Debugging

```bash
# Verbose logging
export LOG_LEVEL=DEBUG
python -m rg_scraper.cli backfill --days 1

# PDB (Python debugger)
pytest tests/ --pdb

# IPython shell
pip install ipython
ipython
```

---

## 📊 Database Schema

### YasakKaydi (Ana Tablo)

| Column | Type | Description |
|--------|------|-------------|
| `id` | Integer | Primary key |
| `pdf_url` | String | PDF URL (unique) |
| `page_no` | Integer | Sayfa numarası |
| `yasak_kayit_no` | String | Yasak kayıt no |
| `firma_unvan` | String | Firma ünvanı |
| `vergi_kimlik_no` | String | Vergi kimlik no |
| `ticaret_sicil_no` | String | Ticaret sicil no |
| `yasak_turu` | String | Yasak türü |
| `yasak_suresi` | String | Yasak süresi |
| `yasak_baslangic_tarihi` | Date | Başlangıç tarihi |
| `yasak_bitis_tarihi` | Date | Bitiş tarihi |
| `is_active` | Boolean | Aktif mi? |
| `created_at` | DateTime | Oluşturulma zamanı |
| `updated_at` | DateTime | Güncellenme zamanı |

### Ortak (İlişkili Tablo)

| Column | Type | Description |
|--------|------|-------------|
| `id` | Integer | Primary key |
| `yasak_id` | Integer | Foreign key → YasakKaydi |
| `ortak_adi` | String | Ortak adı |
| `ortak_tc` | String | Ortak TC |

---

## 🤝 Katkıda Bulunma

1. Fork edin
2. Feature branch oluşturun (`git checkout -b feature/amazing-feature`)
3. Commit edin (`git commit -m 'Add some amazing feature'`)
4. Push edin (`git push origin feature/amazing-feature`)
5. Pull Request açın

---

## 📝 Lisans

Bu proje **MIT License** ile lisanslanmıştır. Detaylar için `LICENSE` dosyasına bakın.

---

## 🙏 Teşekkürler

- **KKB Hackathon Team**
- **Resmi Gazete** (PDF source)
- **FastAPI** Framework
- **PDFPlumber** Library
- **SQLAlchemy** ORM

---

## 📞 İletişim

- **Proje**: [GitHub Repository](https://github.com/your-org/rg-scraper)
- **Issues**: [GitHub Issues](https://github.com/your-org/rg-scraper/issues)
- **Email**: team@example.com

---

## 🎉 Hızlı Başlangıç (TL;DR)

```bash
# 1. Klonla
git clone https://github.com/your-org/rg-scraper.git
cd rg-scraper

# 2. .env dosyası oluştur
echo "POSTGRES_PASSWORD=mypassword" > .env

# 3. Docker Compose ile başlat
docker-compose up -d

# 4. İlk backfill (son 30 gün)
docker-compose run --rm scraper backfill --days 30

# 5. API'yi test et
curl http://localhost:8000/health

# 6. Rapor oluştur
curl -X POST http://localhost:8000/generate_report \
  -H "Content-Type: application/json" \
  -d '{"firm_name": "ABC Şirket", "tax_id": "1234567890"}'
```

**Hepsi bu kadar!** 🚀

---

## 📈 Roadmap

- [ ] Multi-region support (farklı gazeteler)
- [ ] Real-time scraping (webhook based)
- [ ] ML-based fuzzy matching improvement
- [ ] GraphQL API support
- [ ] Kubernetes deployment
- [ ] Prometheus metrics
- [ ] ElasticSearch integration
- [ ] PDF text extraction improvement

---

**⭐ Projeyi beğendiyseniz yıldız vermeyi unutmayın!**
