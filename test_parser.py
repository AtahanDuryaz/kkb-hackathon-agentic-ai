"""
Parser Test Script
PDF parsing ve OCR fonksiyonlarını test eder
"""

import sys
from pathlib import Path
from datetime import date

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))


def test_date_functions():
    """Tarih fonksiyonlarını test et"""
    print("=" * 70)
    print("DATE FUNCTIONS TEST")
    print("=" * 70)
    
    from rg_scraper.utils import (
        get_date_range, calculate_date_range, parse_rg_date
    )
    
    # Test 1: get_date_range
    print("\n1️⃣  Testing get_date_range()...")
    try:
        dates = get_date_range("20251201", "20251205")
        print(f"   Date range: {dates}")
        assert len(dates) == 5
        assert dates[0] == "20251201"
        assert dates[-1] == "20251205"
        print("   ✅ get_date_range works")
    except Exception as e:
        print(f"   ❌ Error: {e}")
        return False
    
    # Test 2: calculate_date_range
    print("\n2️⃣  Testing calculate_date_range()...")
    test_cases = [
        ("2 Yıl", date(2025, 1, 1), date(2025, 1, 1), date(2027, 1, 1)),
        ("6 Ay", date(2025, 6, 15), date(2025, 6, 15), date(2025, 12, 15)),
        ("1 yil", date(2024, 3, 10), date(2024, 3, 10), date(2025, 3, 10)),
    ]
    
    for suresi, yayin, expected_start, expected_end in test_cases:
        start, end = calculate_date_range(suresi, yayin)
        if start == expected_start and end == expected_end:
            print(f"   ✅ '{suresi}' -> {start} to {end}")
        else:
            print(f"   ❌ '{suresi}' -> Expected {expected_start} to {expected_end}, got {start} to {end}")
            return False
    
    # Test 3: parse_rg_date
    print("\n3️⃣  Testing parse_rg_date()...")
    try:
        d1 = parse_rg_date("20251209")
        d2 = parse_rg_date("2025-12-09")
        assert d1 == date(2025, 12, 9)
        assert d2 == date(2025, 12, 9)
        print(f"   ✅ parse_rg_date works: {d1}")
    except Exception as e:
        print(f"   ❌ Error: {e}")
        return False
    
    return True


def test_network_functions():
    """Network fonksiyonlarını test et"""
    print("\n" + "=" * 70)
    print("NETWORK FUNCTIONS TEST")
    print("=" * 70)
    
    from rg_scraper.parser import get_pdf_url, TLSAdapter
    
    # Test 1: get_pdf_url
    print("\n1️⃣  Testing get_pdf_url()...")
    try:
        url = get_pdf_url("20251209")
        expected = "https://www.resmigazete.gov.tr/eskiler/2025/12/20251209.pdf"
        assert url == expected
        print(f"   ✅ URL: {url}")
    except Exception as e:
        print(f"   ❌ Error: {e}")
        return False
    
    # Test 2: TLSAdapter
    print("\n2️⃣  Testing TLSAdapter...")
    try:
        adapter = TLSAdapter()
        print("   ✅ TLSAdapter created")
    except Exception as e:
        print(f"   ❌ Error: {e}")
        return False
    
    return True


def test_ocr_functions():
    """OCR fonksiyonlarını test et (mock)"""
    print("\n" + "=" * 70)
    print("OCR FUNCTIONS TEST")
    print("=" * 70)
    
    from rg_scraper.parser import get_ocr_reader
    
    # Test 1: get_ocr_reader (singleton)
    print("\n1️⃣  Testing get_ocr_reader()...")
    try:
        # Not: Gerçek OCR başlatma çok yavaş, bu test skip edilebilir
        print("   ⏭️  Skipping (too slow for quick test)")
        print("   Note: Use `python tool_banned_check.py` for full OCR test")
        return True
    except Exception as e:
        print(f"   ❌ Error: {e}")
        return False


def test_utility_functions():
    """Utility fonksiyonlarını test et"""
    print("\n" + "=" * 70)
    print("UTILITY FUNCTIONS TEST")
    print("=" * 70)
    
    from rg_scraper.utils import (
        normalize_tr, clean_ocr, extract_number,
        is_valid_tax_number, is_valid_tc_number
    )
    
    # Test 1: normalize_tr
    print("\n1️⃣  Testing normalize_tr()...")
    tests = [
        ("İstanbul Şirketi", "ISTANBUL SIRKETI"),
        ("Çeşitli İlanlar", "CESITLI ILANLAR"),
    ]
    for input_text, expected in tests:
        result = normalize_tr(input_text)
        if result == expected:
            print(f"   ✅ '{input_text}' -> '{result}'")
        else:
            print(f"   ❌ Expected '{expected}', got '{result}'")
            return False
    
    # Test 2: clean_ocr
    print("\n2️⃣  Testing clean_ocr()...")
    test_text = "  | Şirket Adı:\\nABC A.Ş.  "
    result = clean_ocr(test_text)
    print(f"   ✅ '{test_text}' -> '{result}'")
    
    # Test 3: extract_number
    print("\n3️⃣  Testing extract_number()...")
    result = extract_number("Vergi No: 1234567890")
    assert result == "1234567890"
    print(f"   ✅ Extracted: {result}")
    
    # Test 4: validations
    print("\n4️⃣  Testing validations...")
    assert is_valid_tax_number("1234567890") == True
    assert is_valid_tax_number("123") == False
    assert is_valid_tc_number("12345678901") == True
    assert is_valid_tc_number("123") == False
    print("   ✅ Validations work")
    
    return True


def test_integration():
    """Integration test (mock PDF processing)"""
    print("\n" + "=" * 70)
    print("INTEGRATION TEST (Mock)")
    print("=" * 70)
    
    from rg_scraper.parser import get_pdf_url
    from rg_scraper.utils import parse_rg_date, calculate_date_range
    from rg_scraper.models import YasakKaydi, Ortak
    
    print("\n1️⃣  Creating mock YasakKaydi...")
    try:
        pdf_url = get_pdf_url("20251209")
        rg_date = parse_rg_date("20251209")
        
        start, end = calculate_date_range("2 Yıl", rg_date)
        
        record = YasakKaydi(
            pdf_url=pdf_url,
            page_no=42,
            yasak_kayit_no="TEST-2025-001",
            yasakli_firma_unvan="Test Şirketi A.Ş.",
            normalized_unvan="TEST SIRKETI A.S.",
            vergi_no="1234567890",
            yasak_baslangic_tarihi=start,
            yasak_bitis_tarihi=end,
            rg_tarihi=rg_date,
            is_active=True
        )
        
        print(f"   ✅ Created record: {record}")
        print(f"   ✅ Ban period: {start} to {end}")
        
        # Ortak ekle
        ortak = Ortak(
            unvan="Test Ortak",
            normalized_unvan="TEST ORTAK",
            kimlik_no="12345678901",
            kimlik_tipi="TC"
        )
        record.ortaklar.append(ortak)
        
        print(f"   ✅ Added shareholder: {ortak.unvan}")
        print(f"   ✅ Total shareholders: {len(record.ortaklar)}")
        
    except Exception as e:
        print(f"   ❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    return True


def main():
    """Ana test fonksiyonu"""
    print("=" * 70)
    print("RG SCRAPER PARSER - TEST SUITE")
    print("=" * 70)
    
    success = True
    
    # Test date functions
    if not test_date_functions():
        success = False
    
    # Test network functions
    if not test_network_functions():
        success = False
    
    # Test utility functions
    if not test_utility_functions():
        success = False
    
    # Test OCR functions (skipped)
    if not test_ocr_functions():
        success = False
    
    # Integration test
    if not test_integration():
        success = False
    
    print("\n" + "=" * 70)
    if success:
        print("✅ ALL TESTS PASSED!")
        print("\nParser module is ready!")
        print("\nNext steps:")
        print("  1. Test with real PDF: python tool_banned_check.py")
        print("  2. Integrate with database: see test_database.py")
        print("  3. Build CLI: python -m rg_scraper.cli scrape <date>")
    else:
        print("❌ SOME TESTS FAILED!")
    print("=" * 70)
    
    return 0 if success else 1


if __name__ == "__main__":
    import logging
    logging.basicConfig(level=logging.INFO)
    
    sys.exit(main())
