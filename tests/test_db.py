"""
Unit Tests for rg_scraper/db.py
Pytest ile upsert_yasak_kaydi fonksiyonunun idempotent çalıştığını test eder
SQLite in-memory database kullanarak gerçek DB testleri yapar
"""

import pytest
from datetime import date, datetime
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# rg_scraper modülünden import
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from rg_scraper.models import Base, YasakKaydi, Ortak
from rg_scraper.db import upsert_yasak_kaydi, deactivate_expired_bans


# ============================================================
# FIXTURES
# ============================================================

@pytest.fixture(scope="function")
def in_memory_db():
    """
    SQLite in-memory database oluştur (her test için yeni)
    
    Yields:
        Session: SQLAlchemy session
    """
    # In-memory SQLite engine
    engine = create_engine(
        "sqlite:///:memory:",
        echo=False,
        connect_args={"check_same_thread": False}
    )
    
    # Tabloları oluştur
    Base.metadata.create_all(engine)
    
    # Session factory
    SessionLocal = sessionmaker(bind=engine)
    session = SessionLocal()
    
    yield session
    
    # Cleanup
    session.close()
    Base.metadata.drop_all(engine)
    engine.dispose()


@pytest.fixture
def sample_yasak_kaydi():
    """Örnek yasak kaydı fixture"""
    return YasakKaydi(
        pdf_url="https://www.resmigazete.gov.tr/test.pdf",
        page_no=42,
        yasak_kayit_no="2024-001",
        ikn="123456",
        bakanlik="Test Bakanlığı",
        yasak_suresi="1 Yıl",
        yasak_baslangic_tarihi=date(2024, 1, 15),
        yasak_bitis_tarihi=date(2025, 1, 15),
        rg_tarihi=date(2024, 1, 15),
        idare_unvan="Test İdaresi",
        idare_adres="Test Adresi",
        yasakli_firma_unvan="ABC İNŞAAT LTD. ŞTİ.",
        normalized_unvan="ABC INSAAT LTD. STI.",
        vergi_no="1234567890",
        firma_adres="Firma Adresi",
        is_active=True
    )


@pytest.fixture
def sample_yasak_with_ortaklar():
    """Ortakları olan örnek yasak kaydı"""
    yasak = YasakKaydi(
        pdf_url="https://www.resmigazete.gov.tr/test2.pdf",
        page_no=10,
        yasak_kayit_no="2024-002",
        yasakli_firma_unvan="XYZ YAPI A.Ş.",
        normalized_unvan="XYZ YAPI A.S.",
        is_active=True
    )
    
    # Ortaklar
    yasak.ortaklar = [
        Ortak(
            unvan="Ahmet Yılmaz",
            normalized_unvan="AHMET YILMAZ",
            kimlik_no="12345678901",
            kimlik_tipi="TC"
        ),
        Ortak(
            unvan="Mehmet Demir",
            normalized_unvan="MEHMET DEMIR",
            kimlik_no="98765432109",
            kimlik_tipi="TC"
        )
    ]
    
    return yasak


# ============================================================
# UPSERT IDEMPOTENCY TESTS
# ============================================================

class TestUpsertIdempotency:
    """upsert_yasak_kaydi fonksiyonunun idempotent çalıştığını test eder"""
    
    def test_upsert_insert_new_record(self, in_memory_db, sample_yasak_kaydi):
        """Yeni kayıt ekleme - INSERT senaryosu"""
        db = in_memory_db
        
        # İlk ekleme
        result = upsert_yasak_kaydi(db, sample_yasak_kaydi, commit=True)
        
        # Kayıt eklenmeli
        assert result is not None
        assert result.id is not None
        assert result.yasak_kayit_no == "2024-001"
        assert result.yasakli_firma_unvan == "ABC İNŞAAT LTD. ŞTİ."
        
        # DB'de 1 kayıt olmalı
        count = db.query(YasakKaydi).count()
        assert count == 1
    
    def test_upsert_update_existing_record(self, in_memory_db, sample_yasak_kaydi):
        """Aynı kayıt tekrar eklenirse - UPDATE senaryosu"""
        db = in_memory_db
        
        # İlk ekleme
        first_insert = upsert_yasak_kaydi(db, sample_yasak_kaydi, commit=True)
        first_id = first_insert.id
        first_created_at = first_insert.created_at
        
        # Aynı pdf_url ve page_no ile tekrar ekleme
        # (Farklı bir field güncellenmiş olabilir)
        updated_record = YasakKaydi(
            pdf_url=sample_yasak_kaydi.pdf_url,  # AYNI
            page_no=sample_yasak_kaydi.page_no,  # AYNI
            yasak_kayit_no="2024-001-UPDATED",  # FARKLI
            yasakli_firma_unvan="ABC İNŞAAT LTD. ŞTİ. (GÜNCELLENDİ)",  # FARKLI
            normalized_unvan="ABC INSAAT LTD. STI.",
            is_active=False  # FARKLI
        )
        
        second_insert = upsert_yasak_kaydi(db, updated_record, commit=True)
        
        # Aynı ID olmalı (yeni kayıt oluşturulmamalı)
        assert second_insert.id == first_id
        
        # Veriler güncellenmiş olmalı
        assert second_insert.yasak_kayit_no == "2024-001-UPDATED"
        assert second_insert.yasakli_firma_unvan == "ABC İNŞAAT LTD. ŞTİ. (GÜNCELLENDİ)"
        assert second_insert.is_active == False
        
        # DB'de hala 1 kayıt olmalı (çoğaltılmamalı)
        count = db.query(YasakKaydi).count()
        assert count == 1
        
        # created_at değişmemeli (aynı kayıt)
        assert second_insert.created_at == first_created_at
    
    def test_upsert_no_duplicate_records(self, in_memory_db, sample_yasak_kaydi):
        """Aynı kayıt 10 kez eklenirse - sadece 1 kayıt olmalı"""
        db = in_memory_db
        
        # Aynı kaydı 10 kez ekle
        for i in range(10):
            upsert_yasak_kaydi(db, sample_yasak_kaydi, commit=True)
        
        # DB'de sadece 1 kayıt olmalı
        count = db.query(YasakKaydi).count()
        assert count == 1
        
        # Kayıt doğru olmalı
        record = db.query(YasakKaydi).first()
        assert record.yasak_kayit_no == "2024-001"
    
    def test_upsert_different_pages_different_records(self, in_memory_db):
        """Farklı page_no ile kayıtlar ayrı ayrı eklenmeli"""
        db = in_memory_db
        
        # Aynı PDF, farklı sayfalar
        record1 = YasakKaydi(
            pdf_url="https://www.resmigazete.gov.tr/test.pdf",
            page_no=10,  # Farklı sayfa
            yasak_kayit_no="2024-001",
            yasakli_firma_unvan="Firma 1"
        )
        
        record2 = YasakKaydi(
            pdf_url="https://www.resmigazete.gov.tr/test.pdf",
            page_no=20,  # Farklı sayfa
            yasak_kayit_no="2024-002",
            yasakli_firma_unvan="Firma 2"
        )
        
        upsert_yasak_kaydi(db, record1, commit=True)
        upsert_yasak_kaydi(db, record2, commit=True)
        
        # 2 ayrı kayıt olmalı
        count = db.query(YasakKaydi).count()
        assert count == 2
    
    def test_upsert_updated_at_changes(self, in_memory_db, sample_yasak_kaydi):
        """updated_at alanı güncellenmeli"""
        db = in_memory_db
        
        # İlk ekleme
        first = upsert_yasak_kaydi(db, sample_yasak_kaydi, commit=True)
        first_updated_at = first.updated_at
        
        # Biraz bekle (timestamp değişsin)
        import time
        time.sleep(0.1)
        
        # Aynı kaydı tekrar ekle
        updated_record = YasakKaydi(
            pdf_url=sample_yasak_kaydi.pdf_url,
            page_no=sample_yasak_kaydi.page_no,
            yasak_kayit_no="2024-001-UPDATED"
        )
        
        second = upsert_yasak_kaydi(db, updated_record, commit=True)
        second_updated_at = second.updated_at
        
        # updated_at güncellenmiş olmalı
        # NOT: SQLite'ta datetime precision düşük olabilir, bu yüzden >= kullanıyoruz
        assert second_updated_at >= first_updated_at


# ============================================================
# ORTAKLAR (PARTNERS) TESTS
# ============================================================

class TestUpsertWithOrtaklar:
    """Ortaklarla birlikte upsert testleri"""
    
    def test_upsert_with_ortaklar_insert(self, in_memory_db, sample_yasak_with_ortaklar):
        """Ortaklarla birlikte yeni kayıt ekleme"""
        db = in_memory_db
        yasak = sample_yasak_with_ortaklar
        
        # Ekle
        result = upsert_yasak_kaydi(db, yasak, commit=True)
        
        # Yasak kaydı eklenmeli
        assert result.id is not None
        
        # Ortaklar eklenmeli
        ortaklar = db.query(Ortak).filter(Ortak.yasak_id == result.id).all()
        assert len(ortaklar) == 2
        assert ortaklar[0].unvan == "Ahmet Yılmaz"
        assert ortaklar[1].unvan == "Mehmet Demir"
    
    def test_upsert_with_ortaklar_update(self, in_memory_db):
        """Ortaklar değiştiğinde güncelleme"""
        db = in_memory_db
        
        # İlk kayıt (2 ortak)
        yasak1 = YasakKaydi(
            pdf_url="https://test.pdf",
            page_no=1,
            yasak_kayit_no="2024-001",
            yasakli_firma_unvan="Test Firma"
        )
        yasak1.ortaklar = [
            Ortak(unvan="Ortak 1", normalized_unvan="ORTAK 1"),
            Ortak(unvan="Ortak 2", normalized_unvan="ORTAK 2")
        ]
        
        first = upsert_yasak_kaydi(db, yasak1, commit=True)
        first_id = first.id
        
        # Ortak sayısını kontrol et
        ortaklar_count = db.query(Ortak).filter(Ortak.yasak_id == first_id).count()
        assert ortaklar_count == 2
        
        # Aynı yasak, farklı ortaklar (3 ortak)
        yasak2 = YasakKaydi(
            pdf_url="https://test.pdf",
            page_no=1,
            yasak_kayit_no="2024-001-UPDATED"
        )
        yasak2.ortaklar = [
            Ortak(unvan="Yeni Ortak 1", normalized_unvan="YENI ORTAK 1"),
            Ortak(unvan="Yeni Ortak 2", normalized_unvan="YENI ORTAK 2"),
            Ortak(unvan="Yeni Ortak 3", normalized_unvan="YENI ORTAK 3")
        ]
        
        second = upsert_yasak_kaydi(db, yasak2, commit=True)
        
        # Aynı ID olmalı
        assert second.id == first_id
        
        # Eski ortaklar silinmiş, yenileri eklenmiş olmalı
        new_ortaklar = db.query(Ortak).filter(Ortak.yasak_id == second.id).all()
        assert len(new_ortaklar) == 3
        assert new_ortaklar[0].unvan == "Yeni Ortak 1"
        assert new_ortaklar[1].unvan == "Yeni Ortak 2"
        assert new_ortaklar[2].unvan == "Yeni Ortak 3"
        
        # Toplam ortak sayısı = 3 (eski ortaklar cascade delete ile silinmiş olmalı)
        total_ortaklar = db.query(Ortak).count()
        assert total_ortaklar == 3


# ============================================================
# DEACTIVATE EXPIRED BANS TESTS
# ============================================================

class TestDeactivateExpiredBans:
    """deactivate_expired_bans fonksiyonu testleri"""
    
    def test_deactivate_single_expired_ban(self, in_memory_db):
        """Tek süresi dolmuş yasaklama"""
        db = in_memory_db
        
        # Süresi dolmuş yasak (geçmiş tarih)
        expired_ban = YasakKaydi(
            pdf_url="https://test1.pdf",
            page_no=1,
            yasak_kayit_no="2020-001",
            yasak_baslangic_tarihi=date(2020, 1, 1),
            yasak_bitis_tarihi=date(2021, 1, 1),  # Geçmiş
            is_active=True  # Henüz aktif
        )
        
        db.add(expired_ban)
        db.commit()
        
        # Deaktive et
        check_date = date(2024, 12, 9)  # Bugün
        count = deactivate_expired_bans(db, check_date, commit=True)
        
        # 1 yasak deaktive edilmeli
        assert count == 1
        
        # Kayıt artık aktif olmamalı
        db.refresh(expired_ban)
        assert expired_ban.is_active == False
    
    def test_deactivate_multiple_expired_bans(self, in_memory_db):
        """Çoklu süresi dolmuş yasaklamalar"""
        db = in_memory_db
        
        # 3 süresi dolmuş yasak
        for i in range(3):
            ban = YasakKaydi(
                pdf_url=f"https://test{i}.pdf",
                page_no=i,
                yasak_kayit_no=f"2020-00{i}",
                yasak_baslangic_tarihi=date(2020, 1, 1),
                yasak_bitis_tarihi=date(2021, 1, 1),
                is_active=True
            )
            db.add(ban)
        
        db.commit()
        
        # Deaktive et
        count = deactivate_expired_bans(db, date(2024, 12, 9), commit=True)
        
        # 3 yasak deaktive edilmeli
        assert count == 3
        
        # Hepsi pasif olmalı
        active_count = db.query(YasakKaydi).filter(YasakKaydi.is_active == True).count()
        assert active_count == 0
    
    def test_deactivate_no_expired_bans(self, in_memory_db):
        """Süresi dolmamış yasaklamalar - değişmemeli"""
        db = in_memory_db
        
        # Gelecek tarihli yasak
        future_ban = YasakKaydi(
            pdf_url="https://test.pdf",
            page_no=1,
            yasak_kayit_no="2024-001",
            yasak_baslangic_tarihi=date(2024, 1, 1),
            yasak_bitis_tarihi=date(2025, 12, 31),  # Gelecek
            is_active=True
        )
        
        db.add(future_ban)
        db.commit()
        
        # Deaktive et
        count = deactivate_expired_bans(db, date(2024, 12, 9), commit=True)
        
        # Hiçbir yasak deaktive edilmemeli
        assert count == 0
        
        # Yasak hala aktif olmalı
        db.refresh(future_ban)
        assert future_ban.is_active == True
    
    def test_deactivate_mixed_bans(self, in_memory_db):
        """Karışık: bazıları dolmuş, bazıları aktif"""
        db = in_memory_db
        
        # 2 süresi dolmuş
        expired1 = YasakKaydi(
            pdf_url="https://test1.pdf",
            page_no=1,
            yasak_bitis_tarihi=date(2020, 1, 1),
            is_active=True
        )
        expired2 = YasakKaydi(
            pdf_url="https://test2.pdf",
            page_no=2,
            yasak_bitis_tarihi=date(2021, 1, 1),
            is_active=True
        )
        
        # 2 hala aktif
        active1 = YasakKaydi(
            pdf_url="https://test3.pdf",
            page_no=3,
            yasak_bitis_tarihi=date(2025, 12, 31),
            is_active=True
        )
        active2 = YasakKaydi(
            pdf_url="https://test4.pdf",
            page_no=4,
            yasak_bitis_tarihi=date(2026, 6, 30),
            is_active=True
        )
        
        db.add_all([expired1, expired2, active1, active2])
        db.commit()
        
        # Deaktive et
        count = deactivate_expired_bans(db, date(2024, 12, 9), commit=True)
        
        # 2 yasak deaktive edilmeli
        assert count == 2
        
        # Kontrol et
        db.refresh(expired1)
        db.refresh(expired2)
        db.refresh(active1)
        db.refresh(active2)
        
        assert expired1.is_active == False
        assert expired2.is_active == False
        assert active1.is_active == True
        assert active2.is_active == True
    
    def test_deactivate_already_inactive(self, in_memory_db):
        """Zaten pasif olan yasaklar - değişmemeli"""
        db = in_memory_db
        
        # Zaten pasif yasak
        inactive_ban = YasakKaydi(
            pdf_url="https://test.pdf",
            page_no=1,
            yasak_bitis_tarihi=date(2020, 1, 1),
            is_active=False  # Zaten pasif
        )
        
        db.add(inactive_ban)
        db.commit()
        
        # Deaktive et
        count = deactivate_expired_bans(db, date(2024, 12, 9), commit=True)
        
        # Hiçbir değişiklik olmamalı (zaten pasif)
        assert count == 0


# ============================================================
# EDGE CASES
# ============================================================

class TestEdgeCases:
    """Uç durumlar ve hata senaryoları"""
    
    def test_upsert_without_commit(self, in_memory_db, sample_yasak_kaydi):
        """commit=False ile ekleme"""
        db = in_memory_db
        
        result = upsert_yasak_kaydi(db, sample_yasak_kaydi, commit=False)
        
        # Kayıt session'da olmalı ama DB'de commit edilmemeli
        assert result is not None
        
        # Manuel commit
        db.commit()
        
        # Şimdi DB'de olmalı
        count = db.query(YasakKaydi).count()
        assert count == 1
    
    def test_upsert_rollback_on_error(self, in_memory_db):
        """Hata durumunda rollback"""
        db = in_memory_db
        
        # Geçersiz veri (örn: çok uzun string)
        invalid_record = YasakKaydi(
            pdf_url="https://test.pdf",
            page_no=1,
            # Diğer alanlar eksik - hata vermeli mi kontrol et
        )
        
        try:
            upsert_yasak_kaydi(db, invalid_record, commit=True)
        except Exception:
            db.rollback()
        
        # DB temiz kalmalı
        count = db.query(YasakKaydi).count()
        assert count == 0
    
    def test_concurrent_upserts(self, in_memory_db):
        """Aynı kayıt eş zamanlı eklenirse"""
        db = in_memory_db
        
        # Aynı pdf_url ve page_no ile 2 kayıt
        record1 = YasakKaydi(
            pdf_url="https://test.pdf",
            page_no=42,
            yasak_kayit_no="First"
        )
        
        record2 = YasakKaydi(
            pdf_url="https://test.pdf",
            page_no=42,
            yasak_kayit_no="Second"
        )
        
        # İki kez ekle
        upsert_yasak_kaydi(db, record1, commit=True)
        upsert_yasak_kaydi(db, record2, commit=True)
        
        # Sadece 1 kayıt olmalı
        count = db.query(YasakKaydi).count()
        assert count == 1
        
        # Son eklenen değer olmalı
        record = db.query(YasakKaydi).first()
        assert record.yasak_kayit_no == "Second"


if __name__ == "__main__":
    # Testleri çalıştır
    pytest.main([__file__, "-v", "--tb=short"])
