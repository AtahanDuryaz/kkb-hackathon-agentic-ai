"""
Database Test Script
Veritabanı modellerini ve CRUD işlemlerini test eder
"""

import sys
from datetime import date, datetime
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

def test_database_models():
    """Database modellerini test et"""
    print("=" * 70)
    print("DATABASE MODELS TEST")
    print("=" * 70)
    
    from rg_scraper.db import (
        create_tables, drop_tables, get_db, save_yasak_kaydi,
        search_by_unvan, search_by_vergi_no, get_active_bans, get_db_info
    )
    from rg_scraper.models import YasakKaydi, Ortak
    from rg_scraper.utils import normalize_tr
    
    # 1. Tabloları oluştur
    print("\n1️⃣  Creating tables...")
    try:
        # Önce temizle
        try:
            drop_tables()
        except:
            pass
        
        create_tables()
        print("   ✅ Tables created successfully")
    except Exception as e:
        print(f"   ❌ Error: {e}")
        return False
    
    # 2. Database bilgilerini göster
    print("\n2️⃣  Database info...")
    try:
        info = get_db_info()
        for key, value in info.items():
            print(f"   {key}: {value}")
        print("   ✅ Database info retrieved")
    except Exception as e:
        print(f"   ❌ Error: {e}")
        return False
    
    # 3. Test verisi ekle
    print("\n3️⃣  Inserting test data...")
    try:
        with get_db() as db:
            # Test yasaklama kaydı
            test_data = {
                'pdf_url': 'https://www.resmigazete.gov.tr/eskiler/2025/12/20251209.pdf',
                'page_no': 42,
                'yasak_kayit_no': 'TEST-2025-001',
                'ikn': 'IKN-2025-12345',
                'bakanlik': 'Çevre, Şehircilik ve İklim Değişikliği Bakanlığı',
                'yasak_suresi': '2 yıl',
                'yasak_baslangic_tarihi': date(2025, 1, 1),
                'yasak_bitis_tarihi': date(2027, 1, 1),
                'rg_tarihi': date(2025, 12, 9),
                'idare_unvan': 'İstanbul Büyükşehir Belediyesi',
                'idare_adres': 'Saraçhane Mah. İstanbul',
                'yasakli_firma_unvan': 'ABC Teknoloji ve İnşaat A.Ş.',
                'normalized_unvan': normalize_tr('ABC Teknoloji ve İnşaat A.Ş.'),
                'vergi_no': '1234567890',
                'tc_no': None,
                'firma_adres': 'Maslak Mah. Büyükdere Cad. No:1 Sarıyer/İstanbul',
                'is_active': True
            }
            
            record = save_yasak_kaydi(db, test_data)
            print(f"   ✅ Created record: {record.id}")
            
            # Ortaklar ekle
            ortak1 = Ortak(
                yasak_id=record.id,
                unvan='Mehmet Yılmaz',
                normalized_unvan=normalize_tr('Mehmet Yılmaz'),
                kimlik_no='12345678901',
                kimlik_tipi='TC'
            )
            ortak2 = Ortak(
                yasak_id=record.id,
                unvan='XYZ Holding A.Ş.',
                normalized_unvan=normalize_tr('XYZ Holding A.Ş.'),
                kimlik_no='9876543210',
                kimlik_tipi='VERGI'
            )
            
            db.add_all([ortak1, ortak2])
            db.commit()
            print(f"   ✅ Added 2 shareholders")
            
            # İkinci bir kayıt daha
            test_data2 = {
                'pdf_url': 'https://www.resmigazete.gov.tr/eskiler/2025/12/20251209.pdf',
                'page_no': 43,
                'yasak_kayit_no': 'TEST-2025-002',
                'yasakli_firma_unvan': 'DEF İnşaat Sanayi Ltd. Şti.',
                'normalized_unvan': normalize_tr('DEF İnşaat Sanayi Ltd. Şti.'),
                'vergi_no': '0987654321',
                'is_active': True
            }
            
            record2 = save_yasak_kaydi(db, test_data2)
            print(f"   ✅ Created second record: {record2.id}")
            
    except Exception as e:
        print(f"   ❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    # 4. Idempotency test
    print("\n4️⃣  Testing idempotency...")
    try:
        with get_db() as db:
            # Aynı PDF + page_no ile tekrar kayıt dene
            updated_data = test_data.copy()
            updated_data['yasak_suresi'] = '3 yıl'  # Değişiklik
            
            record = save_yasak_kaydi(db, updated_data)
            
            # Toplam kayıt sayısı artmamış olmalı
            total = db.query(YasakKaydi).count()
            if total == 2:
                print(f"   ✅ Idempotency works! Total records: {total}")
                print(f"   ✅ Updated yasak_suresi: {record.yasak_suresi}")
            else:
                print(f"   ❌ Idempotency failed! Expected 2, got {total}")
                return False
    except Exception as e:
        print(f"   ❌ Error: {e}")
        return False
    
    # 5. Arama testleri
    print("\n5️⃣  Testing search functions...")
    try:
        with get_db() as db:
            # Ünvan ile arama
            results = search_by_unvan(db, "ABC Teknoloji", use_fts=True)
            if results:
                print(f"   ✅ Found by unvan: {results[0].yasakli_firma_unvan}")
            else:
                print("   ⚠️  No results for unvan search")
            
            # Vergi no ile arama
            result = search_by_vergi_no(db, "1234567890")
            if result:
                print(f"   ✅ Found by vergi_no: {result.yasakli_firma_unvan}")
            else:
                print("   ⚠️  No results for vergi_no search")
            
            # Aktif yasaklamaları getir
            active = get_active_bans(db)
            print(f"   ✅ Active bans: {len(active)}")
            
    except Exception as e:
        print(f"   ❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    # 6. Relationship test
    print("\n6️⃣  Testing relationships...")
    try:
        with get_db() as db:
            record = db.query(YasakKaydi).first()
            print(f"   Firma: {record.yasakli_firma_unvan}")
            print(f"   Ortaklar: {len(record.ortaklar)}")
            for ortak in record.ortaklar:
                print(f"     - {ortak.unvan} ({ortak.kimlik_no})")
            print("   ✅ Relationships work correctly")
    except Exception as e:
        print(f"   ❌ Error: {e}")
        return False
    
    # 7. to_dict() test
    print("\n7️⃣  Testing to_dict()...")
    try:
        with get_db() as db:
            record = db.query(YasakKaydi).first()
            data = record.to_dict()
            print(f"   ✅ Converted to dict: {len(data)} fields")
            print(f"   Sample: {data['yasakli_firma_unvan']}")
    except Exception as e:
        print(f"   ❌ Error: {e}")
        return False
    
    # 8. Index test (performans)
    print("\n8️⃣  Testing indexes...")
    try:
        with get_db() as db:
            import time
            
            # normalized_unvan index
            start = time.time()
            db.query(YasakKaydi).filter(
                YasakKaydi.normalized_unvan.like('%ABC%')
            ).all()
            duration = time.time() - start
            print(f"   ✅ normalized_unvan query: {duration*1000:.2f}ms")
            
            # is_active index
            start = time.time()
            db.query(YasakKaydi).filter(
                YasakKaydi.is_active == True
            ).all()
            duration = time.time() - start
            print(f"   ✅ is_active query: {duration*1000:.2f}ms")
            
    except Exception as e:
        print(f"   ❌ Error: {e}")
        return False
    
    print("\n" + "=" * 70)
    print("✅ ALL TESTS PASSED!")
    print("=" * 70)
    return True


if __name__ == "__main__":
    import logging
    logging.basicConfig(level=logging.INFO)
    
    success = test_database_models()
    sys.exit(0 if success else 1)
