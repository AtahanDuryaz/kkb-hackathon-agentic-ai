# FastAPI Backend Mikroservis Çalıştırma Kılavuzu

## 🚀 Hızlı Başlangıç

### 1. Bağımlılıkları Yükle
```bash
pip install fastapi uvicorn sqlalchemy pydantic python-dotenv
```

### 2. Ortam Değişkenlerini Ayarla

`.env` dosyası oluştur:
```bash
# RG Scraper DB (Salt Okunur)
RG_DATABASE_URL=sqlite:///./rg_yasak.db

# Production'da PostgreSQL örneği:
# RG_DATABASE_URL=postgresql://user:pass@localhost:5432/rg_scraper
```

### 3. Servisi Başlat

**Development Mode (Auto-reload)**:
```bash
python report_service.py
```

**Production Mode**:
```bash
uvicorn report_service:app --host 0.0.0.0 --port 8000 --workers 4
```

**Docker ile**:
```bash
docker build -t kkb-report-service .
docker run -p 8000:8000 --env-file .env kkb-report-service
```

---

## 📡 API Endpoints

### 1. Health Check
```bash
GET http://localhost:8000/health
```

**Response**:
```json
{
  "status": "healthy",
  "database": "connected",
  "timestamp": "2024-12-09T10:30:00"
}
```

---

### 2. Rapor Üretimi (Ana Endpoint)
```bash
POST http://localhost:8000/generate_report
Content-Type: application/json
```

**Request Body**:
```json
{
  "corporate_data": {
    "company_name": "ABC İnşaat Ltd. Şti.",
    "trade_registry_no": "123456",
    "start_date": "2024-01-01",
    "end_date": "2024-12-31"
  },
  "evidence_config": {
    "news_sources": ["reuters", "bloomberg"],
    "sentiment_analysis": true,
    "include_partners": true
  }
}
```

**Response**:
```json
{
  "success": true,
  "message": "2 yasak kaydı bulundu (1 aktif)",
  "total_bans": 2,
  "active_bans": 1,
  "ban_records": [
    {
      "yasak_kayit_no": "2024-001",
      "ikn": "123456",
      "bakanlik": "Çevre, Şehircilik ve İklim Değişikliği Bakanlığı",
      "yasak_suresi": "1 Yıl",
      "yasak_baslangic_tarihi": "2024-01-15",
      "yasak_bitis_tarihi": "2025-01-15",
      "rg_tarihi": "2024-01-15",
      "idare_unvan": "İzmir Büyükşehir Belediyesi",
      "yasakli_firma_unvan": "ABC İNŞAAT LTD. ŞTİ.",
      "vergi_no": "1234567890",
      "is_active": true,
      "pdf_url": "https://www.resmigazete.gov.tr/eskiler/2024/01/20240115.pdf",
      "page_no": 42
    }
  ],
  "query_info": {
    "company_name": "ABC İnşaat Ltd. Şti.",
    "trade_registry_no": "123456",
    "date_range": "2024-01-01 - 2024-12-31",
    "search_normalized": "ABC INSAAT LTD. STI.",
    "include_partners": true
  },
  "generated_at": "2024-12-09T10:35:00"
}
```

---

### 3. Hızlı Yasak Kontrolü
```bash
POST http://localhost:8000/check_ban?company_name=ABC%20%C4%B0n%C5%9Faat&only_active=true
```

**Query Parameters**:
- `company_name` (optional): Firma ünvanı
- `tax_id` (optional): Vergi numarası
- `registry_no` (optional): Ticaret sicil numarası
- `only_active` (default: true): Sadece aktif yasaklar mı?

**Response**:
```json
{
  "banned": true,
  "total_bans": 2,
  "active_bans": 1,
  "records": [...],
  "query": {
    "company_name": "ABC İnşaat",
    "tax_id": null,
    "registry_no": null,
    "only_active": true
  }
}
```

---

## 🔗 Streamlit Entegrasyonu

### app.py'den Servis Çağrısı

```python
import requests
import streamlit as st
from datetime import date

# Rapor servisi URL
REPORT_SERVICE_URL = "http://localhost:8000"

def generate_report(company_name, registry_no, start_date, end_date):
    """FastAPI mikroservisini çağır"""
    
    payload = {
        "corporate_data": {
            "company_name": company_name,
            "trade_registry_no": registry_no,
            "start_date": start_date.isoformat(),
            "end_date": end_date.isoformat()
        },
        "evidence_config": {
            "news_sources": [],
            "sentiment_analysis": True,
            "include_partners": True
        }
    }
    
    try:
        response = requests.post(
            f"{REPORT_SERVICE_URL}/generate_report",
            json=payload,
            timeout=30
        )
        response.raise_for_status()
        return response.json()
        
    except requests.exceptions.RequestException as e:
        st.error(f"Servis hatası: {e}")
        return None

# Streamlit UI
st.title("KKB Rapor Sistemi")

with st.form("report_form"):
    company_name = st.text_input("Şirket Ünvanı")
    registry_no = st.text_input("Ticaret Sicil No")
    start_date = st.date_input("Başlangıç Tarihi")
    end_date = st.date_input("Bitiş Tarihi", value=date.today())
    
    submitted = st.form_submit_button("Rapor Oluştur")
    
    if submitted:
        with st.spinner("Rapor oluşturuluyor..."):
            result = generate_report(
                company_name, registry_no, start_date, end_date
            )
            
            if result and result.get("success"):
                st.success(result["message"])
                
                # Yasak kayıtlarını göster
                for ban in result["ban_records"]:
                    with st.expander(f"Yasak: {ban['yasak_kayit_no']}"):
                        st.write(f"**Firma**: {ban['yasakli_firma_unvan']}")
                        st.write(f"**Süre**: {ban['yasak_baslangic_tarihi']} - {ban['yasak_bitis_tarihi']}")
                        st.write(f"**Aktif**: {'✅' if ban['is_active'] else '❌'}")
                        st.write(f"**Bakanlık**: {ban['bakanlik']}")
```

---

## 🔍 Business Logic Fonksiyonları

### query_yasak_by_firm()
```python
def query_yasak_by_firm(
    db: Session,
    firm_name: str,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    only_active: bool = True
) -> List[YasakKaydi]:
    """
    Firma adına göre yasak kayıtlarını sorgula
    
    - Firma adını normalize eder (Türkçe karakter dönüşümü)
    - normalized_unvan alanında LIKE araması yapar
    - Tarih aralığı filtresi uygular
    - Aktif/pasif yasak filtresi
    """
```

**Özellikler**:
- ✅ Türkçe karakter normalize (İ→I, Ş→S, Ğ→G vb.)
- ✅ LIKE search ile kısmi eşleşme
- ✅ Tarih aralığı filtresi
- ✅ Aktif/pasif yasak ayrımı
- ✅ Tarihe göre sıralama (DESC)

### query_yasak_by_tax_id()
```python
def query_yasak_by_tax_id(
    db: Session,
    tax_id: str,
    only_active: bool = True
) -> List[YasakKaydi]:
    """Vergi numarasına göre yasak sorgula"""
```

### query_yasak_by_registry_no()
```python
def query_yasak_by_registry_no(
    db: Session,
    registry_no: str,
    only_active: bool = True
) -> List[YasakKaydi]:
    """Ticaret sicil numarasına göre yasak sorgula (IKN alanı)"""
```

---

## 🗄️ Database Models

### YasakKaydi (Read-Only)
- `rg_scraper/models.py`'den kopyalandı
- **Salt okunur** (RG Scraper DB'ye yazma yapılmaz)
- Tüm alanlar mevcut (27+ field)
- `is_active` flag ile aktif/pasif ayrımı

### Ortak (Read-Only)
- Yasaklı firmanın ortakları
- Foreign key: `yasak_id`

---

## 🔒 Güvenlik ve Best Practices

### 1. Environment Variables
```bash
# Production'da mutlaka ayarla
RG_DATABASE_URL=postgresql://readonly_user:pass@db-host:5432/rg_scraper
```

### 2. Read-Only DB User
```sql
-- PostgreSQL örneği
CREATE USER readonly_user WITH PASSWORD 'secure_password';
GRANT CONNECT ON DATABASE rg_scraper TO readonly_user;
GRANT USAGE ON SCHEMA public TO readonly_user;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO readonly_user;
```

### 3. CORS Configuration
```python
# Production'da sadece Streamlit URL'i
allow_origins=["https://your-streamlit-app.com"]
```

### 4. Rate Limiting (Opsiyonel)
```bash
pip install slowapi
```

```python
from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter

@app.post("/generate_report")
@limiter.limit("10/minute")
async def generate_report(...):
    ...
```

---

## 📊 Monitoring & Logging

### Structured Logging
```python
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.post("/generate_report")
async def generate_report(request: ReportRequest, db: Session = Depends(...)):
    logger.info(f"Report request: {request.corporate_data.company_name}")
    # ... logic
    logger.info(f"Found {total_bans} bans")
```

### Prometheus Metrics (Opsiyonel)
```bash
pip install prometheus-fastapi-instrumentator
```

```python
from prometheus_fastapi_instrumentator import Instrumentator

Instrumentator().instrument(app).expose(app)
# Metrics: http://localhost:8000/metrics
```

---

## 🐳 Docker Deployment

### Dockerfile
```dockerfile
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY report_service.py .
COPY rg_scraper/ ./rg_scraper/

EXPOSE 8000

CMD ["uvicorn", "report_service:app", "--host", "0.0.0.0", "--port", "8000"]
```

### docker-compose.yml
```yaml
version: '3.8'

services:
  report-service:
    build: .
    ports:
      - "8000:8000"
    environment:
      - RG_DATABASE_URL=postgresql://user:pass@db:5432/rg_scraper
    depends_on:
      - db
    restart: unless-stopped
  
  db:
    image: postgres:15
    environment:
      POSTGRES_DB: rg_scraper
      POSTGRES_USER: user
      POSTGRES_PASSWORD: pass
    volumes:
      - postgres_data:/var/lib/postgresql/data

volumes:
  postgres_data:
```

---

## ✅ Testing

### 1. Health Check
```bash
curl http://localhost:8000/health
```

### 2. Sample Report Request
```bash
curl -X POST http://localhost:8000/generate_report \
  -H "Content-Type: application/json" \
  -d '{
    "corporate_data": {
      "company_name": "ABC İnşaat",
      "trade_registry_no": "123456",
      "start_date": "2024-01-01",
      "end_date": "2024-12-31"
    }
  }'
```

### 3. Unit Tests
```python
from fastapi.testclient import TestClient
from report_service import app

client = TestClient(app)

def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"

def test_generate_report():
    payload = {...}
    response = client.post("/generate_report", json=payload)
    assert response.status_code == 200
    assert response.json()["success"] == True
```

---

## 📝 Summary

✅ **FastAPI Mikroservis Oluşturuldu**:
- POST `/generate_report` - Ana rapor endpoint'i
- POST `/check_ban` - Hızlı yasak kontrolü
- GET `/health` - Sağlık kontrolü

✅ **Pydantic Models**:
- `ReportRequest` (CorporateData + EvidenceConfig)
- `ReportResponse` (BanRecord listesi + istatistikler)

✅ **DB Okuma Bağlantısı**:
- Salt okunur RG Scraper DB session
- ENV değişkeninden `RG_DATABASE_URL` alınıyor
- Context manager ile otomatik cleanup

✅ **Yasak Sorgu Fonksiyonları**:
- `query_yasak_by_firm()` - Firma adı ile arama
- `query_yasak_by_tax_id()` - Vergi No ile arama
- `query_yasak_by_registry_no()` - Sicil No ile arama
- Türkçe karakter normalizasyonu
- Tarih aralığı filtresi
- Aktif/pasif yasak ayrımı

🚀 **Servis Hazır!** `python report_service.py` ile başlatabilirsiniz.
