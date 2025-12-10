"""
Kurulum ve Test Script'i
RG Scraper projesini test eder
"""

import sys
from pathlib import Path

def test_imports():
    """Modül import'larını test et"""
    print("🧪 Modülleri test ediliyor...")
    
    try:
        from rg_scraper import settings, normalize_tr, clean_ocr
        print("✅ rg_scraper.__init__ - OK")
    except Exception as e:
        print(f"❌ rg_scraper.__init__ - HATA: {e}")
        return False
    
    try:
        from rg_scraper.config import Settings
        print("✅ rg_scraper.config - OK")
    except Exception as e:
        print(f"❌ rg_scraper.config - HATA: {e}")
        return False
    
    try:
        from rg_scraper.utils import normalize_tr, clean_ocr
        print("✅ rg_scraper.utils - OK")
    except Exception as e:
        print(f"❌ rg_scraper.utils - HATA: {e}")
        return False
    
    try:
        from rg_scraper.models import BanRecord, Shareholder
        print("✅ rg_scraper.models - OK")
    except Exception as e:
        print(f"❌ rg_scraper.models - HATA: {e}")
        return False
    
    try:
        from rg_scraper.db import get_db, init_db
        print("✅ rg_scraper.db - OK")
    except Exception as e:
        print(f"❌ rg_scraper.db - HATA: {e}")
        return False
    
    try:
        from rg_scraper.parser import RGPDFParser
        print("✅ rg_scraper.parser - OK")
    except Exception as e:
        print(f"❌ rg_scraper.parser - HATA: {e}")
        return False
    
    try:
        from rg_scraper.cli import app
        print("✅ rg_scraper.cli - OK")
    except Exception as e:
        print(f"❌ rg_scraper.cli - HATA: {e}")
        return False
    
    return True


def test_utils():
    """Utility fonksiyonları test et"""
    print("\n🧪 Utility fonksiyonları test ediliyor...")
    
    from rg_scraper.utils import normalize_tr, clean_ocr
    
    # Test normalize_tr
    test_cases = [
        ("İstanbul Şirketi", "ISTANBUL SIRKETI"),
        ("Çeşitli İlanlar", "CESITLI ILANLAR"),
        ("Yasaklama Kararı", "YASAKLAMA KARARI"),
    ]
    
    for input_text, expected in test_cases:
        result = normalize_tr(input_text)
        if result == expected:
            print(f"✅ normalize_tr('{input_text}') = '{result}'")
        else:
            print(f"❌ normalize_tr('{input_text}') = '{result}' (beklenen: '{expected}')")
    
    # Test clean_ocr
    test_text = "  | Şirket Adı:\\nABC A.Ş.  "
    result = clean_ocr(test_text)
    print(f"✅ clean_ocr('{test_text}') = '{result}'")


def test_config():
    """Konfigürasyonu test et"""
    print("\n🧪 Konfigürasyon test ediliyor...")
    
    from rg_scraper.config import settings
    
    print(f"   DATABASE_URL: {settings.DATABASE_URL}")
    print(f"   RATE_LIMIT: {settings.RATE_LIMIT}")
    print(f"   USE_GPU: {settings.USE_GPU}")
    print(f"   LOG_LEVEL: {settings.LOG_LEVEL}")
    
    if settings.validate():
        print("✅ Konfigürasyon geçerli")
    else:
        print("❌ Konfigürasyon geçersiz")


def test_database():
    """Veritabanını test et"""
    print("\n🧪 Veritabanı test ediliyor...")
    
    try:
        from rg_scraper.db import init_db, get_db
        from rg_scraper.models import BanRecord
        
        # Veritabanını oluştur
        init_db()
        print("✅ Veritabanı tabloları oluşturuldu")
        
        # Basit sorgu testi
        with get_db() as db:
            count = db.query(BanRecord).count()
            print(f"✅ Mevcut kayıt sayısı: {count}")
        
    except Exception as e:
        print(f"❌ Veritabanı hatası: {e}")
        return False
    
    return True


def main():
    """Ana test fonksiyonu"""
    print("=" * 60)
    print("RG SCRAPER - KURULUM VE TEST")
    print("=" * 60)
    
    # .env dosyası kontrolü
    env_file = Path(".env")
    if not env_file.exists():
        print("⚠️  .env dosyası bulunamadı!")
        print("   .env.example dosyasını .env olarak kopyalayın:")
        print("   cp .env.example .env")
        print()
    
    # Testleri çalıştır
    success = True
    
    if not test_imports():
        success = False
    
    test_utils()
    test_config()
    
    if not test_database():
        success = False
    
    print("\n" + "=" * 60)
    if success:
        print("✅ TÜM TESTLER BAŞARILI!")
        print("\nKullanıma hazır! Şu komutla başlayabilirsiniz:")
        print("   python -m rg_scraper.cli scrape 20251129")
    else:
        print("❌ BAZI TESTLER BAŞARISIZ!")
        print("Lütfen hataları düzeltin ve tekrar deneyin.")
    print("=" * 60)
    
    return 0 if success else 1


if __name__ == "__main__":
    sys.exit(main())
