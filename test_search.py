"""
Veritabanında MKA GLOBAL araması test et
"""

import sys
from pathlib import Path

# Proje root'unu sys.path'e ekle
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from rg_scraper.db import get_db
from rg_scraper.models import YasakKaydi

def test_search():
    """MKA GLOBAL araması test et"""
    print("=" * 70)
    print("ARAMA TESTİ")
    print("=" * 70)
    
    with get_db() as db:
        # 1. Tüm kayıtları say
        total = db.query(YasakKaydi).count()
        print(f"\n1️⃣  Toplam kayıt: {total}")
        
        # 2. MKA içeren kayıtları bul
        mka_records = db.query(YasakKaydi).filter(
            YasakKaydi.yasakli_firma_unvan.like('%MKA%')
        ).all()
        print(f"\n2️⃣  'MKA' içeren kayıtlar: {len(mka_records)}")
        for r in mka_records:
            print(f"   - ID: {r.id}, Ünvan: {r.yasakli_firma_unvan}")
            print(f"     Normalized: {r.normalized_unvan}")
        
        # 3. Normalized alanda ara
        normalized_records = db.query(YasakKaydi).filter(
            YasakKaydi.normalized_unvan.like('%MKA%')
        ).all()
        print(f"\n3️⃣  Normalized'da 'MKA' içeren: {len(normalized_records)}")
        for r in normalized_records:
            print(f"   - {r.normalized_unvan}")
        
        # 4. İlk 5 kaydı göster
        print(f"\n4️⃣  İlk 5 kayıt:")
        first_5 = db.query(YasakKaydi).limit(5).all()
        for r in first_5:
            print(f"   - {r.yasakli_firma_unvan}")
            print(f"     Normalized: {r.normalized_unvan}")

if __name__ == "__main__":
    test_search()
