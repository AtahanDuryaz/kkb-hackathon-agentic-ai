"""
Unit Tests for rg_scraper/utils.py
Pytest ile normalize_tr ve calculate_date_range fonksiyonlarını test eder
"""

import pytest
from datetime import date, timedelta
from dateutil.relativedelta import relativedelta

# rg_scraper modülünden import
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from rg_scraper.utils import normalize_tr, calculate_date_range, get_date_range


# ============================================================
# normalize_tr() TESTS
# ============================================================

class TestNormalizeTr:
    """normalize_tr fonksiyonu için test suite"""
    
    def test_normalize_basic_turkish_chars(self):
        """Temel Türkçe karakterlerin normalize edilmesi"""
        # İ, Ş, Ğ, Ü, Ö, Ç dönüşümleri
        assert normalize_tr("İstanbul") == "ISTANBUL"
        assert normalize_tr("Şirket") == "SIRKET"
        assert normalize_tr("Ağrı") == "AGRI"
        assert normalize_tr("Ülke") == "ULKE"
        assert normalize_tr("Özel") == "OZEL"
        assert normalize_tr("Çevre") == "CEVRE"
    
    def test_normalize_lowercase_turkish_chars(self):
        """Küçük harf Türkçe karakterler"""
        assert normalize_tr("ışık") == "ISIK"
        assert normalize_tr("şehir") == "SEHIR"
        assert normalize_tr("ğ harfi") == "G HARFI"
        assert normalize_tr("üzüm") == "UZUM"
        assert normalize_tr("öğrenci") == "OGRENCI"
        assert normalize_tr("çocuk") == "COCUK"
    
    def test_normalize_mixed_case(self):
        """Karışık büyük-küçük harf"""
        assert normalize_tr("İnŞaAt LtD. ŞTİ.") == "INSAAT LTD. STI."
        assert normalize_tr("ÖZel ŞİrKeT") == "OZEL SIRKET"
    
    def test_normalize_circumflex_accents(self):
        """Şapkalı karakterler (Â, Î, Û)"""
        assert normalize_tr("Kâr") == "KAR"
        assert normalize_tr("Millî") == "MILLI"
        assert normalize_tr("Resmî") == "RESMI"
        assert normalize_tr("Âdet") == "ADET"
    
    def test_normalize_company_names(self):
        """Gerçek şirket ismi örnekleri"""
        assert normalize_tr("ABC İnşaat Ltd. Şti.") == "ABC INSAAT LTD. STI."
        assert normalize_tr("Özyeğin Holding A.Ş.") == "OZYEGIN HOLDING A.S."
        assert normalize_tr("Türk Telekom") == "TURK TELEKOM"
    
    def test_normalize_whitespace_handling(self):
        """Fazla boşlukların temizlenmesi"""
        assert normalize_tr("ABC   İnşaat") == "ABC INSAAT"
        assert normalize_tr("  Şirket  İsmi  ") == "SIRKET ISMI"
        assert normalize_tr("A\t\tB\t\tC") == "A B C"
    
    def test_normalize_empty_string(self):
        """Boş string testi"""
        assert normalize_tr("") == ""
        assert normalize_tr("   ") == ""
    
    def test_normalize_none_value(self):
        """None değeri kontrolü"""
        assert normalize_tr(None) == ""
    
    def test_normalize_special_chars_preserved(self):
        """Özel karakterlerin korunması"""
        assert normalize_tr("ABC-DEF") == "ABC-DEF"
        assert normalize_tr("Şirket (LTD)") == "SIRKET (LTD)"
        assert normalize_tr("A.Ş.") == "A.S."
    
    def test_normalize_numbers_preserved(self):
        """Rakamların korunması"""
        assert normalize_tr("Şirket 123") == "SIRKET 123"
        assert normalize_tr("2024 İnşaat") == "2024 INSAAT"
    
    def test_normalize_idempotent(self):
        """İki kez çağrılınca aynı sonuç vermeli"""
        text = "İstanbul Şirket"
        once = normalize_tr(text)
        twice = normalize_tr(once)
        assert once == twice


# ============================================================
# calculate_date_range() TESTS
# ============================================================

class TestCalculateDateRange:
    """calculate_date_range fonksiyonu için test suite"""
    
    def test_calculate_exact_one_year(self):
        """Tam 1 yıl hesaplama"""
        start = date(2024, 1, 15)
        duration = "1 YIL"
        end = calculate_date_range(start, duration)
        
        assert end == date(2025, 1, 15)
        assert (end - start).days == 365
    
    def test_calculate_multiple_years(self):
        """Çok yıllı süre hesaplama"""
        start = date(2024, 1, 1)
        
        # 2 yıl
        end_2y = calculate_date_range(start, "2 YIL")
        assert end_2y == date(2026, 1, 1)
        
        # 3 yıl
        end_3y = calculate_date_range(start, "3 YIL")
        assert end_3y == date(2027, 1, 1)
        
        # 5 yıl
        end_5y = calculate_date_range(start, "5 YIL")
        assert end_5y == date(2029, 1, 1)
    
    def test_calculate_months(self):
        """Ay bazlı süre hesaplama"""
        start = date(2024, 1, 15)
        
        # 6 ay
        end_6m = calculate_date_range(start, "6 AY")
        assert end_6m == date(2024, 7, 15)
        
        # 18 ay
        end_18m = calculate_date_range(start, "18 AY")
        assert end_18m == date(2025, 7, 15)
    
    def test_calculate_days(self):
        """Gün bazlı süre hesaplama"""
        start = date(2024, 1, 1)
        
        # 30 gün
        end_30d = calculate_date_range(start, "30 GÜN")
        assert end_30d == date(2024, 1, 31)
        
        # 90 gün
        end_90d = calculate_date_range(start, "90 GÜN")
        assert end_90d == date(2024, 3, 31)
    
    def test_calculate_case_insensitive(self):
        """Büyük-küçük harf duyarsızlığı"""
        start = date(2024, 1, 1)
        
        assert calculate_date_range(start, "1 YIL") == date(2025, 1, 1)
        assert calculate_date_range(start, "1 yıl") == date(2025, 1, 1)
        assert calculate_date_range(start, "1 Yıl") == date(2025, 1, 1)
    
    def test_calculate_turkish_characters(self):
        """Türkçe karakter varyasyonları"""
        start = date(2024, 1, 1)
        
        # "YIL" vs "Yıl"
        assert calculate_date_range(start, "2 YIL") == date(2026, 1, 1)
        assert calculate_date_range(start, "2 Yıl") == date(2026, 1, 1)
        
        # "AY" vs "Ay"
        assert calculate_date_range(start, "6 AY") == date(2024, 7, 1)
        assert calculate_date_range(start, "6 Ay") == date(2024, 7, 1)
        
        # "GÜN" vs "Gün"
        assert calculate_date_range(start, "30 GÜN") == date(2024, 1, 31)
        assert calculate_date_range(start, "30 Gün") == date(2024, 1, 31)
    
    def test_calculate_whitespace_variations(self):
        """Boşluk varyasyonları"""
        start = date(2024, 1, 1)
        
        assert calculate_date_range(start, "1 YIL") == date(2025, 1, 1)
        assert calculate_date_range(start, "1YIL") == date(2025, 1, 1)
        assert calculate_date_range(start, "  1   YIL  ") == date(2025, 1, 1)
    
    def test_calculate_invalid_duration_format(self):
        """Geçersiz format - None döndürmeli"""
        start = date(2024, 1, 1)
        
        assert calculate_date_range(start, "XYZ") is None
        assert calculate_date_range(start, "ABC 123") is None
        assert calculate_date_range(start, "") is None
    
    def test_calculate_none_inputs(self):
        """None girişleri"""
        start = date(2024, 1, 1)
        
        assert calculate_date_range(None, "1 YIL") is None
        assert calculate_date_range(start, None) is None
        assert calculate_date_range(None, None) is None
    
    def test_calculate_leap_year(self):
        """Artık yıl hesaplaması"""
        # 2024 artık yıl
        start = date(2024, 2, 29)
        end = calculate_date_range(start, "1 YIL")
        
        # 2025 artık yıl değil, 28 Şubat'a düşer
        assert end == date(2025, 2, 28) or end == date(2025, 3, 1)
    
    def test_calculate_end_of_month(self):
        """Ay sonu tarihleri"""
        # 31 Ocak + 1 ay = 28/29 Şubat
        start = date(2024, 1, 31)
        end = calculate_date_range(start, "1 AY")
        
        assert end.month == 2  # Şubat
        assert end.day <= 29  # Şubat'ın son günü


# ============================================================
# get_date_range() TESTS
# ============================================================

class TestGetDateRange:
    """get_date_range fonksiyonu için test suite"""
    
    def test_get_date_range_single_day(self):
        """Tek gün aralığı"""
        start = date(2024, 1, 1)
        end = date(2024, 1, 1)
        
        dates = get_date_range(start, end)
        assert len(dates) == 1
        assert dates[0] == start
    
    def test_get_date_range_one_week(self):
        """1 haftalık aralık"""
        start = date(2024, 1, 1)
        end = date(2024, 1, 7)
        
        dates = get_date_range(start, end)
        assert len(dates) == 7
        assert dates[0] == start
        assert dates[-1] == end
    
    def test_get_date_range_one_month(self):
        """1 aylık aralık"""
        start = date(2024, 1, 1)
        end = date(2024, 1, 31)
        
        dates = get_date_range(start, end)
        assert len(dates) == 31
        assert dates[0] == start
        assert dates[-1] == end
    
    def test_get_date_range_consecutive_dates(self):
        """Ardışık tarihler"""
        start = date(2024, 1, 1)
        end = date(2024, 1, 5)
        
        dates = get_date_range(start, end)
        
        # Her tarih bir gün sonrası olmalı
        for i in range(len(dates) - 1):
            assert (dates[i+1] - dates[i]).days == 1
    
    def test_get_date_range_reverse_order(self):
        """Ters sıra (end < start) - Boş liste döndürmeli"""
        start = date(2024, 1, 10)
        end = date(2024, 1, 1)
        
        dates = get_date_range(start, end)
        assert len(dates) == 0 or dates == []
    
    def test_get_date_range_leap_year(self):
        """Artık yıl Şubat ayı"""
        start = date(2024, 2, 28)
        end = date(2024, 3, 1)
        
        dates = get_date_range(start, end)
        
        # 2024 artık yıl, 29 Şubat olmalı
        assert date(2024, 2, 29) in dates
        assert len(dates) == 3  # 28, 29 Şubat + 1 Mart


# ============================================================
# INTEGRATION TESTS
# ============================================================

class TestUtilsIntegration:
    """Utils fonksiyonlarının birlikte çalışması"""
    
    def test_normalize_and_compare(self):
        """Normalize edilmiş isimlerin karşılaştırılması"""
        name1 = "ABC İnşaat Ltd. Şti."
        name2 = "abc inşaat ltd. şti."
        name3 = "ABC INSAAT LTD STI"
        
        # Hepsi aynı normalize edilmiş forma dönüşmeli
        norm1 = normalize_tr(name1)
        norm2 = normalize_tr(name2)
        norm3 = normalize_tr(name3)
        
        assert norm1 == norm2
        assert norm2 == norm3
    
    def test_date_range_with_calculated_end(self):
        """calculate_date_range ile hesaplanan bitiş tarihini get_date_range'de kullanma"""
        start = date(2024, 1, 1)
        duration = "1 YIL"
        
        # Bitiş tarihini hesapla
        end = calculate_date_range(start, duration)
        
        # Tarih aralığını al
        dates = get_date_range(start, end)
        
        assert dates[0] == start
        assert dates[-1] == end
        assert len(dates) == 366  # 2024 artık yıl


# ============================================================
# PARAMETRIZED TESTS
# ============================================================

class TestNormalizeParametrized:
    """Parametrize edilmiş normalize testleri"""
    
    @pytest.mark.parametrize("input_text,expected", [
        ("İstanbul", "ISTANBUL"),
        ("Şirket", "SIRKET"),
        ("Çevre", "CEVRE"),
        ("Ağrı", "AGRI"),
        ("Ülke", "ULKE"),
        ("Özel", "OZEL"),
        ("Kâr", "KAR"),
        ("", ""),
        (None, ""),
    ])
    def test_normalize_parametrized(self, input_text, expected):
        """Çeşitli input/output kombinasyonları"""
        assert normalize_tr(input_text) == expected


class TestCalculateDateRangeParametrized:
    """Parametrize edilmiş tarih hesaplama testleri"""
    
    @pytest.mark.parametrize("duration,expected_days", [
        ("1 YIL", 365),
        ("2 YIL", 730),
        ("6 AY", 183),  # Yaklaşık
        ("1 AY", 31),   # Yaklaşık
        ("30 GÜN", 30),
        ("90 GÜN", 90),
    ])
    def test_calculate_duration_parametrized(self, duration, expected_days):
        """Çeşitli süre hesaplamaları"""
        start = date(2024, 1, 1)
        end = calculate_date_range(start, duration)
        
        if end:
            actual_days = (end - start).days
            # Yaklaşık karşılaştırma (ay hesaplamaları için)
            assert abs(actual_days - expected_days) <= 2


# ============================================================
# EDGE CASES
# ============================================================

class TestEdgeCases:
    """Uç durumlar ve hata senaryoları"""
    
    def test_normalize_very_long_text(self):
        """Çok uzun metin"""
        long_text = "İstanbul Şirket " * 1000
        result = normalize_tr(long_text)
        assert "ISTANBUL SIRKET" in result
    
    def test_normalize_special_unicode(self):
        """Özel Unicode karakterler"""
        text = "Şirket™ İnşaat® A.Ş.©"
        result = normalize_tr(text)
        assert "SIRKET" in result
        assert "INSAAT" in result
    
    def test_calculate_very_long_duration(self):
        """Çok uzun süre"""
        start = date(2024, 1, 1)
        end = calculate_date_range(start, "100 YIL")
        
        assert end == date(2124, 1, 1)
    
    def test_get_date_range_very_long_period(self):
        """Çok uzun tarih aralığı"""
        start = date(2024, 1, 1)
        end = date(2025, 12, 31)
        
        dates = get_date_range(start, end)
        
        # 2 yıldan fazla = 730+ gün
        assert len(dates) > 700


if __name__ == "__main__":
    # Testleri çalıştır
    pytest.main([__file__, "-v", "--tb=short"])
