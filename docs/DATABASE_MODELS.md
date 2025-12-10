# 🗄️ RG SCRAPER - DATABASE MODELS & ARCHITECTURE

## 📊 Database Schema

### Tablo İlişkileri

```
┌─────────────────────────────────────────────────┐
│              yasak_kaydi                        │
│─────────────────────────────────────────────────│
│ id (PK)                                         │
│ pdf_url, page_no (UNIQUE CONSTRAINT)           │ ◄─┐
│ yasak_kayit_no (UNIQUE INDEX)                  │   │
│ ikn (INDEX)                                    │   │ 1:N
│ yasak_baslangic_tarihi, yasak_bitis_tarihi     │   │
│ yasakli_firma_unvan (INDEX)                    │   │
│ normalized_unvan (INDEX + FTS5)                │   │
│ vergi_no, tc_no (INDEX)                        │   │
│ is_active (INDEX)                              │   │
│ created_at, updated_at                         │   │
└─────────────────────────────────────────────────┘   │
                                                      │
                                                      │
┌─────────────────────────────────────────────────┐   │
│                  ortak                          │   │
│─────────────────────────────────────────────────│   │
│ id (PK)                                         │   │
│ yasak_id (FK) ──────────────────────────────────┼───┘
│ unvan                                           │
│ normalized_unvan (INDEX)                        │
│ kimlik_no (INDEX)                               │
│ kimlik_tipi                                     │
│ created_at                                      │
└─────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────┐
│         yasak_kaydi_fts (SQLite FTS5)          │
│─────────────────────────────────────────────────│
│ rowid                                           │
│ yasak_id                                        │
│ normalized_unvan (FULL TEXT INDEX)             │
└─────────────────────────────────────────────────┘
```

## 📋 Model Detayları

### `YasakKaydi` Modeli

#### Kritik Alanlar

| Alan | Tip | Index | Constraint | Açıklama |
|------|-----|-------|------------|----------|
| `id` | Integer | PK | - | Primary key |
| `pdf_url` | String(500) | ✅ | UNIQUE(pdf_url, page_no) | PDF kaynak URL |
| `page_no` | Integer | - | UNIQUE(pdf_url, page_no) | Sayfa numarası |
| `yasak_kayit_no` | String(100) | ✅ UNIQUE | - | KİK kayıt no |
| `ikn` | String(100) | ✅ | - | İhale kayıt no |
| `yasak_baslangic_tarihi` | Date | ✅ | - | Yasak başlangıç |
| `yasak_bitis_tarihi` | Date | ✅ | - | Yasak bitiş |
| `yasakli_firma_unvan` | String(500) | ✅ | - | Firma ünvanı |
| `normalized_unvan` | String(500) | ✅ | - | Normalize edilmiş ünvan |
| `vergi_no` | String(20) | ✅ | - | Vergi kimlik no |
| `tc_no` | String(11) | ✅ | - | TC kimlik no |
| `is_active` | Boolean | ✅ | - | Yasak aktif mi? |

#### Kompozit Index'ler

```python
Index('idx_unvan_active', 'normalized_unvan', 'is_active')
Index('idx_tarih_range', 'yasak_baslangic_tarihi', 'yasak_bitis_tarihi')
Index('idx_firma_vergi', 'yasakli_firma_unvan', 'vergi_no')
```

#### Unique Constraint (Idempotency)

```python
UniqueConstraint('pdf_url', 'page_no', name='uq_pdf_page')
```

**Amaç:** Aynı PDF'in aynı sayfası birden fazla kez işlenirse duplicate kayıt oluşmasını engeller.

### `Ortak` Modeli

| Alan | Tip | Index | Açıklama |
|------|-----|-------|----------|
| `id` | Integer | PK | Primary key |
| `yasak_id` | Integer | ✅ FK | Foreign key → yasak_kaydi.id |
| `unvan` | String(500) | - | Ortak ünvanı |
| `normalized_unvan` | String(500) | ✅ | Normalize edilmiş ünvan |
| `kimlik_no` | String(20) | ✅ | Vergi/TC no |
| `kimlik_tipi` | String(10) | - | 'VERGI' veya 'TC' |

**Cascade Delete:** Yasaklama kaydı silindiğinde ortaklar da otomatik silinir.

## 🔍 Full-Text Search (FTS5)

### SQLite FTS5 Virtual Table

```sql
CREATE VIRTUAL TABLE yasak_kaydi_fts 
USING fts5(
    yasak_id UNINDEXED,
    normalized_unvan,
    content='yasak_kaydi',
    content_rowid='id'
)
```

### Triggers (Otomatik Senkronizasyon)

#### INSERT Trigger
```sql
CREATE TRIGGER yasak_kaydi_fts_insert 
AFTER INSERT ON yasak_kaydi
BEGIN
    INSERT INTO yasak_kaydi_fts(rowid, yasak_id, normalized_unvan)
    VALUES (new.id, new.id, new.normalized_unvan);
END
```

#### UPDATE Trigger
```sql
CREATE TRIGGER yasak_kaydi_fts_update
AFTER UPDATE ON yasak_kaydi
BEGIN
    UPDATE yasak_kaydi_fts 
    SET normalized_unvan = new.normalized_unvan
    WHERE rowid = new.id;
END
```

#### DELETE Trigger
```sql
CREATE TRIGGER yasak_kaydi_fts_delete
AFTER DELETE ON yasak_kaydi
BEGIN
    DELETE FROM yasak_kaydi_fts WHERE rowid = old.id;
END
```

## 🔧 Database Functions

### `create_tables()`

Tüm tabloları ve FTS5 setup'ını oluşturur.

```python
from rg_scraper.db import create_tables

create_tables()
```

**İçeriği:**
1. Standard tabloları oluştur (`Base.metadata.create_all()`)
2. SQLite ise FTS5 virtual table oluştur
3. FTS5 trigger'ları ekle

### `get_db()` Context Manager

Session management için context manager.

```python
from rg_scraper.db import get_db

with get_db() as db:
    records = db.query(YasakKaydi).all()
```

**Özellikler:**
- Otomatik commit
- Exception durumunda rollback
- Otomatik close

### `save_yasak_kaydi()`

Idempotent kayıt ekleme/güncelleme.

```python
from rg_scraper.db import save_yasak_kaydi, get_db
from rg_scraper.utils import normalize_tr

with get_db() as db:
    data = {
        'pdf_url': 'https://...',
        'page_no': 42,
        'yasakli_firma_unvan': 'ABC A.Ş.',
        'normalized_unvan': normalize_tr('ABC A.Ş.'),
        'vergi_no': '1234567890',
        'is_active': True
    }
    
    record = save_yasak_kaydi(db, data)
```

**Davranış:**
- Aynı `(pdf_url, page_no)` varsa → UPDATE
- Yoksa → INSERT

### `search_by_unvan()`

Ünvan ile arama (FTS5 desteği).

```python
from rg_scraper.db import search_by_unvan, get_db

with get_db() as db:
    results = search_by_unvan(db, "ABC Teknoloji", use_fts=True)
    for record in results:
        print(record.yasakli_firma_unvan)
```

**FTS5 Arama (SQLite):**
```sql
SELECT yk.* 
FROM yasak_kaydi yk
JOIN yasak_kaydi_fts fts ON yk.id = fts.rowid
WHERE yasak_kaydi_fts MATCH :query
ORDER BY rank
```

**LIKE Arama (Fallback):**
```sql
SELECT * FROM yasak_kaydi
WHERE normalized_unvan LIKE '%ABC%'
```

### `search_by_vergi_no()`

Vergi numarası ile arama.

```python
from rg_scraper.db import search_by_vergi_no, get_db

with get_db() as db:
    record = search_by_vergi_no(db, "1234567890")
    if record:
        print(record.yasakli_firma_unvan)
```

### `get_active_bans()`

Aktif yasaklamaları getir.

```python
from rg_scraper.db import get_active_bans, get_db

with get_db() as db:
    active = get_active_bans(db)
    print(f"Total active bans: {len(active)}")
```

## 🎯 Kullanım Örnekleri

### 1. Veritabanı Başlatma

```python
from rg_scraper.db import init_db

init_db()  # Alias for create_tables()
```

### 2. Kayıt Ekleme (İlişkili Verilerle)

```python
from rg_scraper.db import get_db, save_yasak_kaydi
from rg_scraper.models import Ortak
from rg_scraper.utils import normalize_tr
from datetime import date

with get_db() as db:
    # Ana kayıt
    data = {
        'pdf_url': 'https://www.resmigazete.gov.tr/eskiler/2025/12/20251209.pdf',
        'page_no': 42,
        'yasak_kayit_no': 'KİK-2025-001',
        'yasakli_firma_unvan': 'ABC İnşaat A.Ş.',
        'normalized_unvan': normalize_tr('ABC İnşaat A.Ş.'),
        'vergi_no': '1234567890',
        'yasak_baslangic_tarihi': date(2025, 1, 1),
        'yasak_bitis_tarihi': date(2027, 1, 1),
        'is_active': True
    }
    
    record = save_yasak_kaydi(db, data)
    
    # Ortaklar ekle
    ortak1 = Ortak(
        yasak_id=record.id,
        unvan='Ahmet Yılmaz',
        normalized_unvan=normalize_tr('Ahmet Yılmaz'),
        kimlik_no='12345678901',
        kimlik_tipi='TC'
    )
    
    db.add(ortak1)
    db.commit()
```

### 3. Fuzzy Search

```python
from rg_scraper.db import search_by_unvan, get_db

with get_db() as db:
    # FTS5 ile fuzzy arama
    results = search_by_unvan(db, "insaat teknoloji", use_fts=True)
    
    for record in results:
        print(f"{record.yasakli_firma_unvan} - {record.vergi_no}")
```

### 4. İlişkili Verileri Okuma

```python
from rg_scraper.db import get_db
from rg_scraper.models import YasakKaydi

with get_db() as db:
    record = db.query(YasakKaydi).filter(
        YasakKaydi.yasak_kayit_no == 'KİK-2025-001'
    ).first()
    
    print(f"Firma: {record.yasakli_firma_unvan}")
    print(f"Ortaklar:")
    for ortak in record.ortaklar:  # Lazy loading
        print(f"  - {ortak.unvan} ({ortak.kimlik_no})")
```

### 5. JSON Export

```python
from rg_scraper.db import get_db
from rg_scraper.models import YasakKaydi
import json

with get_db() as db:
    records = db.query(YasakKaydi).limit(10).all()
    
    data = [record.to_dict() for record in records]
    
    with open('yasaklar.json', 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
```

## ⚡ Performance Optimizations

### 1. Index Stratejisi

- **Single Column Indexes:** Sık aranan alanlar (`vergi_no`, `normalized_unvan`)
- **Composite Indexes:** Birlikte sorgulanan alanlar (`normalized_unvan + is_active`)
- **Foreign Key Indexes:** Join performansı için

### 2. Connection Pooling

```python
# PostgreSQL
pool_size=10
max_overflow=20
pool_timeout=30
pool_recycle=3600

# SQLite
poolclass=StaticPool
```

### 3. SQLite Pragma Optimizations

```sql
PRAGMA journal_mode=WAL;      -- Write-Ahead Logging
PRAGMA synchronous=NORMAL;    -- Faster writes
PRAGMA cache_size=10000;      -- Memory cache
PRAGMA temp_store=MEMORY;     -- Temp tables in memory
```

### 4. Lazy Loading vs Eager Loading

```python
# Lazy (N+1 problem var)
record = db.query(YasakKaydi).first()
for ortak in record.ortaklar:  # Extra query
    print(ortak.unvan)

# Eager (Tek query)
record = db.query(YasakKaydi).options(
    joinedload(YasakKaydi.ortaklar)
).first()
```

## 🧪 Testing

```bash
# Database test script'ini çalıştır
python test_database.py
```

**Test edilen:**
- ✅ Tablo oluşturma
- ✅ Idempotency (unique constraint)
- ✅ CRUD operasyonları
- ✅ İlişkiler (relationships)
- ✅ FTS5 search (SQLite)
- ✅ Index performansı
- ✅ to_dict() serialization

## 📚 Referanslar

- [SQLAlchemy Documentation](https://docs.sqlalchemy.org/)
- [SQLite FTS5](https://www.sqlite.org/fts5.html)
- [PostgreSQL Full-Text Search](https://www.postgresql.org/docs/current/textsearch.html)

---

**Son Güncelleme:** 2025-12-09  
**Versiyon:** 1.0.0
