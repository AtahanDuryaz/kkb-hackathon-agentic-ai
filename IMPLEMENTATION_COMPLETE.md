# RG Scraper - Implementation Summary

## ✅ Completed Tasks

### 1. Database Layer (`rg_scraper/db.py`)

#### `upsert_yasak_kaydi(db, record, commit=True)`
- **Purpose**: Idempotent insert/update for `YasakKaydi` records
- **Key Features**:
  - Uses `UniqueConstraint(pdf_url, page_no)` for idempotency
  - If record exists → UPDATE all fields including ortaklar (partners)
  - If record doesn't exist → INSERT new record
  - Handles cascade delete for ortaklar (old partners removed, new ones added)
  - Optional auto-commit
  
#### `deactivate_expired_bans(db, check_date, commit=True)`
- **Purpose**: Deactivate bans that have expired
- **Logic**: 
  - Query: `is_active=True AND yasak_bitis_tarihi < check_date`
  - Action: Set `is_active=False` for matching records
  - Returns count of deactivated records

---

### 2. CLI Commands (`rg_scraper/cli.py`)

#### `backfill` Command
```bash
rg-scraper backfill 2024-01-01 2024-12-31
```

**Workflow**:
1. Parse start/end dates
2. Call `get_date_range(start, end)` to get list of dates
3. For each date:
   - Download PDF: `download_pdf_to_memory(date)`
   - Parse PDF: `pdf_bytes_to_records(pdf_bytes, pdf_url, use_gpu)`
   - Upsert records: `upsert_yasak_kaydi(db, record, commit=False)`
   - Batch commit after all records processed
4. Display success/error counts

**Options**:
- `--gpu/--cpu`: Toggle GPU for OCR (default: GPU)

#### `daily` Command
```bash
rg-scraper daily
```

**Workflow**:
1. **Deactivate expired bans**: `deactivate_expired_bans(db, today)`
2. **Process today's PDF**:
   - Download: `download_pdf_to_memory(today)`
   - Parse: `pdf_bytes_to_records()`
   - Upsert: `upsert_yasak_kaydi()`
3. Batch commit

**Options**:
- `--gpu/--cpu`: Toggle GPU for OCR
- `--deactivate/--no-deactivate`: Toggle ban deactivation step

---

### 3. Fuzzy Matching (`rg_scraper/fuzzy.py`)

#### `find_fuzzy_match(db, firm_name, limit=5, threshold=60)`

**Purpose**: Find similar company names using fuzzy string matching

**Algorithm**:
1. Normalize input: `normalize_tr(firm_name).strip()`
2. Query all active records with `normalized_unvan`
3. Calculate similarity score using **RapidFuzz `token_set_ratio`**:
   - Compares word sets (order doesn't matter)
   - Example: "ABC LTD ŞTİ" ≈ "ŞTİ ABC LTD" → high score
4. Filter by threshold (default: 60%)
5. Sort by score (descending)
6. Return top N matches

**Returns**: `List[Tuple[YasakKaydi, int]]` - (record, score) pairs

**Example**:
```python
from rg_scraper.db import get_db
from rg_scraper.fuzzy import find_fuzzy_match

with get_db() as db:
    matches = find_fuzzy_match(db, "ACME İnşaat Ltd", limit=3)
    for record, score in matches:
        print(f"{score}% - {record.yasakli_firma_unvan}")
```

Output:
```
95% - ACME İNŞAAT LTD. ŞTİ.
87% - ACME İNŞ. TİC. LTD. ŞTİ.
72% - ACME YAPI İNŞAAT LTD.
```

---

## 📦 Dependencies Added

All dependencies already in `requirements.txt`:
- `typer>=0.9.0` - CLI framework
- `rapidfuzz>=3.0.0` - Fuzzy string matching
- `python-dateutil>=2.8.0` - Date manipulation
- `SQLAlchemy>=2.0.0` - ORM

---

## 🔧 Usage Examples

### Install Dependencies
```bash
pip install -r requirements.txt
```

### Backfill Historical Data
```bash
# Process all PDFs from Q1 2024
python -m rg_scraper.cli backfill 2024-01-01 2024-03-31

# Use CPU instead of GPU
python -m rg_scraper.cli backfill 2024-01-01 2024-03-31 --cpu
```

### Daily Cron Job
```bash
# Run daily to process today's PDF and deactivate expired bans
python -m rg_scraper.cli daily
```

### Fuzzy Search (Python API)
```python
from rg_scraper.db import get_db
from rg_scraper.fuzzy import find_fuzzy_match

with get_db() as db:
    # Find similar company names
    matches = find_fuzzy_match(db, "Yapı İnşaat", limit=10, threshold=70)
    
    for record, score in matches:
        print(f"[{score}%] {record.yasakli_firma_unvan}")
        print(f"  Yasak Süresi: {record.yasak_baslangic_tarihi} - {record.yasak_bitis_tarihi}")
        print(f"  Aktif: {record.is_active}")
```

---

## 🏗️ Architecture

```
┌─────────────┐
│   CLI       │  (cli.py)
│  backfill   │
│   daily     │
└─────┬───────┘
      │
      ├─────> download_pdf_to_memory()  (parser.py)
      │
      ├─────> pdf_bytes_to_records()    (parser.py)
      │
      ├─────> upsert_yasak_kaydi()      (db.py)
      │
      └─────> deactivate_expired_bans() (db.py)

┌─────────────┐
│  Fuzzy      │  (fuzzy.py)
│  Search     │
└─────┬───────┘
      │
      ├─────> normalize_tr()            (utils.py)
      │
      └─────> RapidFuzz token_set_ratio
```

---

## 🎯 Key Features

1. **Idempotency**: Running the same PDF multiple times won't create duplicates
2. **Automatic Expiry**: Daily command deactivates expired bans
3. **Fuzzy Matching**: Find similar company names even with typos/variations
4. **Batch Processing**: Efficient date range processing with backfill
5. **GPU Support**: Optional GPU acceleration for OCR
6. **Error Handling**: Continues processing even if individual dates fail

---

## 📝 Notes

- **UniqueConstraint**: `(pdf_url, page_no)` ensures each page is processed exactly once
- **FTS5**: Full-text search automatically updated via triggers
- **normalized_unvan**: Pre-normalized field for faster fuzzy matching
- **is_active**: Flag for tracking ban status (expired bans set to False)

---

## 🚀 Next Steps

1. Install dependencies: `pip install -r requirements.txt`
2. Run database setup: `python -c "from rg_scraper.db import create_tables; create_tables()"`
3. Test with single date: `python -m rg_scraper.cli daily --cpu`
4. Backfill historical data: `python -m rg_scraper.cli backfill 2023-01-01 2024-12-31`

---

**Status**: ✅ All requested features implemented and ready for testing!
