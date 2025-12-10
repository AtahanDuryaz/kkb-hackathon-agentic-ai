# Rapor Oluşturma Mantığı - Detaylı Dokümantasyon

## 🎯 Genel Bakış

FastAPI mikroservisinde tam otomatik rapor üretimi implementasyonu tamamlandı. Servis, gelen firma bilgilerine göre RG Scraper DB'den yasak kayıtlarını çeker ve `data_sources/` şemalarına uygun nihai JSON raporu oluşturur.

---

## 🏗️ İş Akışı (Workflow)

### 1. İstek Alınması
```json
POST /generate_report
{
  "corporate_data": {
    "company_name": "ABC İnşaat Ltd. Şti.",
    "trade_registry_no": "123456",
    "start_date": "2024-01-01",
    "end_date": "2024-12-31"
  },
  "evidence_config": {
    "sentiment_analysis": true,
    "include_partners": true
  }
}
```

### 2. Yasak Kayıtlarını Sorgulama
```python
ban_records = query_yasak_by_firm(
    db=db,
    firm_name=corporate.company_name,
    start_date=corporate.start_date,
    end_date=corporate.end_date,
    only_active=False  # Hem aktif hem pasif yasaklar
)
```

**Fonksiyon Özellikleri**:
- Firma adını normalize eder (İ→I, Ş→S, vb.)
- `normalized_unvan` alanında LIKE araması yapar
- Tarih aralığı filtresi uygular
- Sonuçları tarihe göre sıralar (DESC)

### 3. Nihai Rapor Oluşturma

#### `build_final_report()` Fonksiyonu

Bu fonksiyon 4 ana şemayı oluşturur:

---

## 📋 Şema Detayları

### 1. CORPORATE Şeması

```python
{
  "company_name": "ABC İnşaat Ltd. Şti.",
  "tax_id": None,
  "trade_registry_no": "123456",
  "current_capital": None,
  "address": None,
  "managers": [],
  "shareholders": [],
  "query_period": {
    "start_date": "2024-01-01",
    "end_date": "2024-12-31"
  }
}
```

**Kaynak**: `data_sources/corporate.py`  
**Doldurulan Alanlar**:
- ✅ `company_name` - İstekten alınır
- ✅ `trade_registry_no` - İstekten alınır
- ✅ `query_period` - Tarih aralığı eklenir
- ⏸️ `tax_id`, `managers`, `shareholders` - Şu an boş (ileride genişletilebilir)

---

### 2. EVIDENCE Şeması

```python
{
  "news_sources": [...],
  "agent_search_config": {...},
  "agent_search_results": [
    {
      "title": "Yasaklama Kararı - Kayıt No: 2024-001",
      "source": "Resmi Gazete",
      "source_key": "official_gazette",
      "url": "https://www.resmigazete.gov.tr/eskiler/2024/01/20240115.pdf",
      "date": "2024-01-15",
      "content_summary": "Firma: ABC İNŞAAT | Bakanlık: ... | Süre: 1 Yıl | ...",
      "metadata": {
        "yasak_kayit_no": "2024-001",
        "ikn": "123456",
        "bakanlik": "...",
        "yasak_suresi": "1 Yıl",
        "yasak_baslangic_tarihi": "2024-01-15",
        "yasak_bitis_tarihi": "2025-01-15",
        "is_active": true,
        "idare_unvan": "...",
        "page_no": 42
      }
    }
  ],
  "files": [],
  "extracted_raw_text": null
}
```

**Kaynak**: `data_sources/evidence.py`

**⭐ ÖNEMLİ**: Her yasak kaydı bir `agent_search_results` elemanı olarak eklenir!

**Dönüşüm Mantığı**:
```python
for ban in ban_records:
    search_result = {
        "title": f"Yasaklama Kararı - Kayıt No: {ban.yasak_kayit_no}",
        "source": "Resmi Gazete",  # Sabit
        "source_key": "official_gazette",  # Sabit
        "url": ban.pdf_url,  # RG PDF URL'i
        "date": ban.rg_tarihi.isoformat(),
        "content_summary": build_ban_summary(ban),  # Özet metin
        "metadata": {
            # Tüm yasak detayları burada
            "yasak_kayit_no": ban.yasak_kayit_no,
            "ikn": ban.ikn,
            "bakanlik": ban.bakanlik,
            # ... vs
            "is_active": ban.is_active  # ÖNEMLİ: Aktif mi?
        }
    }
    agent_search_results.append(search_result)
```

**`build_ban_summary()` Fonksiyonu**:
- Yasak kaydının tüm önemli bilgilerini tek satır özette birleştirir
- Format: `"Firma: X | Bakanlık: Y | Yasak Süresi: Z | Tarih: ... | İdare: ... | Durum: AKTİF/PASİF"`

---

### 3. SENTIMENT Şeması (Temsili)

```python
{
  "overall_sentiment_score": -5.0,  # -10 (negatif) ... 0 (nötr) ... +10 (pozitif)
  "sentiment_breakdown": {
    "positive": 0,
    "neutral": 1,  # Pasif yasaklar
    "negative": 2  # Aktif yasaklar
  },
  "total_news_analyzed": 3,
  "sentiment_trend": [],
  "analyzed_news_list": [
    {
      "title": "Yasaklama Kararı - Kayıt No: 2024-001",
      "source": "Resmi Gazete",
      "date": "2024-01-15",
      "sentiment": "negative",  # Aktif yasak ise negative
      "sentiment_score": -70.0,
      "url": "...",
      "content_summary": "..."
    }
  ]
}
```

**Kaynak**: `data_sources/sentiment.py`

**Sentiment Hesaplama Mantığı**:
```python
# Aktif yasaklar = negative, Pasif yasaklar = neutral
negative_count = sum(1 for b in ban_records if b.is_active)
neutral_count = total_news - negative_count

# Overall score
if negative_count >= 3:
    overall_score = -8.0  # Çok negatif
elif negative_count > 0:
    overall_score = -5.0  # Negatif
else:
    overall_score = 0.0   # Nötr
```

**`analyzed_news_list`**:
- Her yasak kaydı sentiment bilgisiyle birlikte listelenir
- Aktif yasak → `sentiment: "negative"`, `sentiment_score: -70`
- Pasif yasak → `sentiment: "neutral"`, `sentiment_score: -30`

---

### 4. DASHBOARD Şeması

```python
{
  "confidence_score": 50,  # 0-100 (düşük = yüksek risk)
  "risk_level": "MEDIUM",  # LOW, MEDIUM, HIGH
  "is_banned": true,  # ⭐ ÖNEML İ: Aktif yasak varsa TRUE
  "summary_text": "# Yönetici Özeti\n...",  # Markdown
  "timeline": [
    {
      "date": "2024-01-15",
      "event": "Yasaklama Kararı: 2024-001",
      "type": "ban_start",
      "severity": "high",
      "details": "Bakanlık - İdare"
    },
    {
      "date": "2025-01-15",
      "event": "Yasak Bitiş: 2024-001",
      "type": "ban_end",
      "severity": "low",
      "details": "Süre sonu"
    }
  ]
}
```

**Kaynak**: `data_sources/dashboard.py`

**⭐ KRİTİK ALAN**: `is_banned`

```python
dashboard_section = {
    "is_banned": active_bans > 0  # Aktif yasak varsa TRUE
}
```

**Risk Seviyesi Belirleme**:
```python
if active_bans >= 3:
    risk_level = "HIGH"
    confidence_score = 20
elif active_bans >= 1:
    risk_level = "MEDIUM"
    confidence_score = 50
elif total_bans > 0:
    risk_level = "LOW"
    confidence_score = 70
else:
    risk_level = "LOW"
    confidence_score = 90
```

**Timeline Oluşturma**:
- Her yasak için 2 event:
  1. `ban_start` - Yasak başlangıcı
  2. `ban_end` - Yasak bitişi
- Tarihe göre ters sırada (`reverse=True`)

**Executive Summary (Yönetici Özeti)**:
- Markdown formatında otomatik özet
- 3 senaryoya göre farklı metinler:
  1. **Yasak Yok**: Temiz geçmiş mesajı
  2. **Aktif Yasak Var**: Uyarı mesajı + detaylar + öneri
  3. **Sadece Pasif Yasak**: Bilgilendirme mesajı

---

## 🔄 Tam Akış Diyagramı

```
┌─────────────────────────────────────────────────────────────┐
│ 1. POST /generate_report                                   │
│    {corporate_data, evidence_config}                        │
└────────────────────┬────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────┐
│ 2. query_yasak_by_firm()                                    │
│    - Firma adını normalize et                               │
│    - DB'den yasak kayıtlarını çek                           │
│    - Tarih aralığı filtrele                                 │
└────────────────────┬────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────┐
│ 3. build_final_report()                                     │
│                                                               │
│  ┌─────────────────────────────────────────────────────┐   │
│  │ 3a. CORPORATE Şeması Oluştur                        │   │
│  │     - company_name, trade_registry_no               │   │
│  │     - query_period                                   │   │
│  └─────────────────────────────────────────────────────┘   │
│                                                               │
│  ┌─────────────────────────────────────────────────────┐   │
│  │ 3b. EVIDENCE Şeması Oluştur                         │   │
│  │     FOR EACH ban_record:                            │   │
│  │       - Yasak → agent_search_results elemanı        │   │
│  │       - title: "Yasaklama Kararı - Kayıt No: X"    │   │
│  │       - source: "Resmi Gazete"                      │   │
│  │       - content_summary: build_ban_summary()        │   │
│  │       - metadata: Tüm yasak detayları               │   │
│  └─────────────────────────────────────────────────────┘   │
│                                                               │
│  ┌─────────────────────────────────────────────────────┐   │
│  │ 3c. SENTIMENT Şeması Oluştur                        │   │
│  │     - negative_count = Aktif yasak sayısı           │   │
│  │     - neutral_count = Pasif yasak sayısı            │   │
│  │     - overall_score hesapla                         │   │
│  │     - analyzed_news_list doldur                     │   │
│  └─────────────────────────────────────────────────────┘   │
│                                                               │
│  ┌─────────────────────────────────────────────────────┐   │
│  │ 3d. DASHBOARD Şeması Oluştur                        │   │
│  │     - is_banned = (active_bans > 0)  ⭐            │   │
│  │     - risk_level hesapla                            │   │
│  │     - confidence_score hesapla                      │   │
│  │     - summary_text = generate_executive_summary()   │   │
│  │     - timeline oluştur                              │   │
│  └─────────────────────────────────────────────────────┘   │
│                                                               │
└────────────────────┬────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────┐
│ 4. ReportResponse Oluştur                                   │
│    - success: true                                          │
│    - message: "X yasak kaydı bulundu (Y aktif)"            │
│    - ban_records: [BanRecord, ...]                         │
│    - total_bans, active_bans                               │
│    - final_report: {corporate, evidence, sentiment, ...}   │
└────────────────────┬────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────┐
│ 5. JSON Response (200 OK)                                   │
│    {success, message, ban_records, final_report, ...}       │
└─────────────────────────────────────────────────────────────┘
```

---

## 🧪 Test Senaryoları

### Test 1: Yasak Yok
```python
# Input
company_name = "Temiz Firma A.Ş."

# Output
{
  "total_bans": 0,
  "active_bans": 0,
  "dashboard": {
    "is_banned": false,
    "risk_level": "LOW",
    "confidence_score": 90
  }
}
```

### Test 2: Sadece Pasif Yasak
```python
# Input
company_name = "Eski Yasak Firma Ltd."

# DB'den gelen: 2 yasak (is_active=False)

# Output
{
  "total_bans": 2,
  "active_bans": 0,
  "dashboard": {
    "is_banned": false,  # ⭐ Pasif yasak var ama FALSE
    "risk_level": "LOW",
    "confidence_score": 70
  },
  "sentiment": {
    "overall_sentiment_score": 0.0,  # Nötr
    "sentiment_breakdown": {
      "negative": 0,
      "neutral": 2
    }
  }
}
```

### Test 3: Aktif Yasak Var
```python
# Input
company_name = "Yasaklı Firma İnş."

# DB'den gelen: 3 yasak (2 aktif, 1 pasif)

# Output
{
  "total_bans": 3,
  "active_bans": 2,
  "dashboard": {
    "is_banned": true,  # ⭐ AKTİF YASAK VAR!
    "risk_level": "MEDIUM",
    "confidence_score": 50,
    "summary_text": "# Yönetici Özeti - UYARI ⚠️\n..."
  },
  "sentiment": {
    "overall_sentiment_score": -5.0,  # Negatif
    "sentiment_breakdown": {
      "negative": 2,  # Aktif yasaklar
      "neutral": 1    # Pasif yasak
    }
  },
  "evidence": {
    "agent_search_results": [
      {
        "title": "Yasaklama Kararı - Kayıt No: 2024-001",
        "source": "Resmi Gazete",
        "metadata": {
          "is_active": true  # ⭐
        }
      },
      {
        "title": "Yasaklama Kararı - Kayıt No: 2023-042",
        "source": "Resmi Gazete",
        "metadata": {
          "is_active": true  # ⭐
        }
      },
      {
        "title": "Yasaklama Kararı - Kayıt No: 2022-015",
        "source": "Resmi Gazete",
        "metadata": {
          "is_active": false  # Pasif
        }
      }
    ]
  }
}
```

---

## 🚀 Kullanım

### Servisi Başlatma
```bash
# Terminal 1: FastAPI servisi
python report_service.py
# veya
uvicorn report_service:app --reload
```

### Test Çalıştırma
```bash
# Terminal 2: Test script
python test_report_service.py
```

### Manuel Test (cURL)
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
  }' | jq .final_report
```

---

## 📊 Response Örneği

```json
{
  "success": true,
  "message": "Rapor başarıyla oluşturuldu: 2 yasak kaydı bulundu (1 aktif)",
  "total_bans": 2,
  "active_bans": 1,
  "ban_records": [...],
  "query_info": {...},
  "final_report": {
    "corporate": {
      "company_name": "ABC İnşaat Ltd. Şti.",
      "trade_registry_no": "123456",
      "query_period": {
        "start_date": "2024-01-01",
        "end_date": "2024-12-31"
      }
    },
    "evidence": {
      "agent_search_results": [
        {
          "title": "Yasaklama Kararı - Kayıt No: 2024-001",
          "source": "Resmi Gazete",
          "url": "https://www.resmigazete.gov.tr/...",
          "date": "2024-01-15",
          "content_summary": "Firma: ABC İNŞAAT | ...",
          "metadata": {
            "yasak_kayit_no": "2024-001",
            "is_active": true
          }
        }
      ]
    },
    "sentiment": {
      "overall_sentiment_score": -5.0,
      "sentiment_breakdown": {
        "negative": 1,
        "neutral": 1
      }
    },
    "dashboard": {
      "is_banned": true,
      "risk_level": "MEDIUM",
      "confidence_score": 50,
      "summary_text": "# Yönetici Özeti - UYARI ⚠️\n...",
      "timeline": [...]
    },
    "metadata": {
      "report_generated_at": "2024-12-09T10:00:00",
      "total_ban_records_found": 2,
      "active_ban_records": 1
    }
  }
}
```

---

## ✅ Checklist

- [x] `generate_report` endpoint'i oluşturuldu
- [x] `query_yasak_by_firm()` ile DB sorgulaması yapılıyor
- [x] Yasak kayıtları `evidence.agent_search_results`'a dönüştürülüyor
- [x] `build_ban_summary()` ile özet metin oluşturuluyor
- [x] Sentiment analizi yapılıyor (aktif/pasif yasak ayrımı)
- [x] Dashboard `is_banned` alanı doğru hesaplanıyor
- [x] Executive summary otomatik oluşturuluyor
- [x] Timeline events oluşturuluyor
- [x] Risk seviyesi ve confidence score hesaplanıyor
- [x] Nihai JSON raporu `final_report` alanında döndürülüyor
- [x] 200 OK response
- [x] Test script oluşturuldu

---

## 🎉 Sonuç

FastAPI mikroservisi artık tam otomatik rapor üretimi yapıyor:

1. ✅ RG Scraper DB'den yasak kayıtlarını çekiyor
2. ✅ `data_sources/` şemalarına uygun JSON oluşturuyor
3. ✅ `evidence.agent_search_results`'a yasak kayıtlarını ekliyor
4. ✅ `dashboard.is_banned` alanını doğru hesaplıyor
5. ✅ Sentiment analizi ve executive summary oluşturuyor
6. ✅ 200 OK ile nihai JSON'u döndürüyor

**Servis hazır! 🚀**
