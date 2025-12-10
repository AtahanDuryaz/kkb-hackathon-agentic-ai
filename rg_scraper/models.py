"""
SQLAlchemy ORM Modelleri
Yasaklama kararları için veritabanı şeması

Özellikler:
- Idempotency: (pdf_url, page_no) UniqueConstraint
- Indexing: Performance için kritik alanlar indexli
- FTS5: SQLite için full-text search desteği
- Normalization: Fuzzy search için normalized_unvan
"""

from sqlalchemy import (
    Column, Integer, String, Date, ForeignKey, Text, 
    DateTime, Boolean, UniqueConstraint, Index
)
from sqlalchemy.orm import relationship, declarative_base
from sqlalchemy.sql import func
from datetime import datetime, date
from typing import Optional

# Declarative Base
Base = declarative_base()


class YasakKaydi(Base):
    """
    Yasaklama Kararı ana tablosu
    
    Bu tablo Resmi Gazete'den çekilen yasaklama kararlarını saklar.
    Idempotency için (pdf_url, page_no) birleşik unique constraint kullanır.
    """
    __tablename__ = "yasak_kaydi"
    
    # ============================================================
    # PRIMARY KEY
    # ============================================================
    id = Column(Integer, primary_key=True, autoincrement=True)
    
    # ============================================================
    # PDF KAYNAK BİLGİLERİ (Idempotency için)
    # ============================================================
    pdf_url = Column(String(500), nullable=False, index=True, 
                     comment="PDF kaynak URL'si")
    page_no = Column(Integer, nullable=False, 
                     comment="PDF içindeki sayfa numarası")
    
    # ============================================================
    # YASAKLAMA BİLGİLERİ
    # ============================================================
    yasak_kayit_no = Column(String(100), unique=True, index=True, nullable=True,
                            comment="KİK Yasaklama Kayıt Numarası")
    ikn = Column(String(100), index=True, nullable=True,
                 comment="İhale Kayıt Numarası")
    bakanlik = Column(String(300), nullable=True,
                      comment="İhaleyi yapan bakanlık/kurum")
    yasak_suresi = Column(String(100), nullable=True,
                          comment="Yasaklama süresi (örn: '2 yıl')")
    
    # ============================================================
    # TARİHLER (Kritik: Arama ve filtreleme için)
    # ============================================================
    yasak_baslangic_tarihi = Column(Date, index=True, nullable=True,
                                    comment="Yasaklamanın başlangıç tarihi")
    yasak_bitis_tarihi = Column(Date, index=True, nullable=True,
                                comment="Yasaklamanın bitiş tarihi")
    rg_tarihi = Column(Date, index=True, nullable=True,
                      comment="Resmi Gazete yayın tarihi")
    
    # ============================================================
    # İDARE BİLGİLERİ
    # ============================================================
    idare_unvan = Column(String(500), nullable=True,
                        comment="İhaleyi yapan idarenin ünvanı")
    idare_adres = Column(Text, nullable=True,
                        comment="İhaleyi yapan idarenin adresi")
    
    # ============================================================
    # YASAKLI FİRMA BİLGİLERİ
    # ============================================================
    yasakli_firma_unvan = Column(String(500), index=True, nullable=True,
                                 comment="Yasaklı firmanın ünvanı")
    normalized_unvan = Column(String(500), index=True, nullable=True,
                             comment="Fuzzy search için normalize edilmiş ünvan")
    vergi_no = Column(String(20), index=True, nullable=True,
                     comment="Vergi Kimlik Numarası (10 hane)")
    tc_no = Column(String(11), index=True, nullable=True,
                  comment="T.C. Kimlik Numarası (11 hane)")
    firma_adres = Column(Text, nullable=True,
                        comment="Yasaklı firmanın adresi")
    
    # ============================================================
    # DURUM VE METADATA
    # ============================================================
    is_active = Column(Boolean, default=True, index=True, nullable=False,
                      comment="Yasaklama aktif mi? (Süre kontrolü için)")
    created_at = Column(DateTime, default=func.now(), nullable=False,
                       comment="Kayıt oluşturulma zamanı")
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now(), nullable=False,
                       comment="Son güncelleme zamanı")
    
    # ============================================================
    # İLİŞKİLER
    # ============================================================
    ortaklar = relationship(
        "Ortak", 
        back_populates="yasak_kaydi",
        cascade="all, delete-orphan",
        lazy="joined"  # N+1 probleminden kaçınmak için
    )
    
    # ============================================================
    # CONSTRAINTS
    # ============================================================
    __table_args__ = (
        # Idempotency: Aynı PDF'in aynı sayfası tekrar eklenemez
        UniqueConstraint('pdf_url', 'page_no', name='uq_pdf_page'),
        
        # Performans: Kompozit index'ler
        Index('idx_unvan_active', 'normalized_unvan', 'is_active'),
        Index('idx_tarih_range', 'yasak_baslangic_tarihi', 'yasak_bitis_tarihi'),
        Index('idx_firma_vergi', 'yasakli_firma_unvan', 'vergi_no'),
        
        {'comment': 'Resmi Gazete Yasaklama Kararları'}
    )
    
    def __repr__(self):
        return (
            f"<YasakKaydi(id={self.id}, "
            f"firma='{self.yasakli_firma_unvan}', "
            f"kayit_no='{self.yasak_kayit_no}', "
            f"aktif={self.is_active})>"
        )
    
    def to_dict(self) -> dict:
        """Model'i dictionary'e çevir"""
        return {
            'id': self.id,
            'pdf_url': self.pdf_url,
            'page_no': self.page_no,
            'yasak_kayit_no': self.yasak_kayit_no,
            'ikn': self.ikn,
            'bakanlik': self.bakanlik,
            'yasak_suresi': self.yasak_suresi,
            'yasak_baslangic_tarihi': self.yasak_baslangic_tarihi.isoformat() if self.yasak_baslangic_tarihi else None,
            'yasak_bitis_tarihi': self.yasak_bitis_tarihi.isoformat() if self.yasak_bitis_tarihi else None,
            'rg_tarihi': self.rg_tarihi.isoformat() if self.rg_tarihi else None,
            'idare_unvan': self.idare_unvan,
            'idare_adres': self.idare_adres,
            'yasakli_firma_unvan': self.yasakli_firma_unvan,
            'normalized_unvan': self.normalized_unvan,
            'vergi_no': self.vergi_no,
            'tc_no': self.tc_no,
            'firma_adres': self.firma_adres,
            'is_active': self.is_active,
            'ortaklar': [ortak.to_dict() for ortak in self.ortaklar],
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }


class Ortak(Base):
    """
    Ortak/Hissedar bilgileri tablosu
    
    Yasaklı firmaların ortaklarını saklar.
    Cascade delete ile ana kayıt silindiğinde ortaklar da silinir.
    """
    __tablename__ = "ortak"
    
    # ============================================================
    # PRIMARY KEY
    # ============================================================
    id = Column(Integer, primary_key=True, autoincrement=True)
    
    # ============================================================
    # FOREIGN KEY
    # ============================================================
    yasak_id = Column(
        Integer, 
        ForeignKey("yasak_kaydi.id", ondelete="CASCADE"), 
        nullable=False,
        index=True,
        comment="Bağlı olduğu yasaklama kaydının ID'si"
    )
    
    # ============================================================
    # ORTAK BİLGİLERİ
    # ============================================================
    unvan = Column(String(500), nullable=True,
                  comment="Ortağın adı/ünvanı")
    normalized_unvan = Column(String(500), index=True, nullable=True,
                             comment="Fuzzy search için normalize edilmiş ünvan")
    kimlik_no = Column(String(20), index=True, nullable=True,
                      comment="Vergi No veya TC No")
    kimlik_tipi = Column(String(10), nullable=True,
                        comment="'VERGI' veya 'TC'")
    
    # ============================================================
    # METADATA
    # ============================================================
    created_at = Column(DateTime, default=func.now(), nullable=False,
                       comment="Kayıt oluşturulma zamanı")
    
    # ============================================================
    # İLİŞKİLER
    # ============================================================
    yasak_kaydi = relationship("YasakKaydi", back_populates="ortaklar")
    
    # ============================================================
    # CONSTRAINTS
    # ============================================================
    __table_args__ = (
        Index('idx_ortak_kimlik', 'kimlik_no', 'kimlik_tipi'),
        Index('idx_ortak_unvan', 'normalized_unvan'),
        {'comment': 'Yasaklı Firma Ortakları'}
    )
    
    def __repr__(self):
        return (
            f"<Ortak(id={self.id}, "
            f"unvan='{self.unvan}', "
            f"kimlik='{self.kimlik_no}')>"
        )
    
    def to_dict(self) -> dict:
        """Model'i dictionary'e çevir"""
        return {
            'id': self.id,
            'yasak_id': self.yasak_id,
            'unvan': self.unvan,
            'normalized_unvan': self.normalized_unvan,
            'kimlik_no': self.kimlik_no,
            'kimlik_tipi': self.kimlik_tipi,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }


# ============================================================
# FTS5 FULL-TEXT SEARCH (SQLite için)
# ============================================================
class YasakKaydiFTS(Base):
    """
    SQLite FTS5 Full-Text Search Virtual Table
    
    Bu tablo fuzzy/full-text search için kullanılır.
    Sadece SQLite veritabanı kullanıldığında aktiftir.
    
    PostgreSQL kullanıyorsanız, pg_trgm extension kullanabilirsiniz.
    """
    __tablename__ = "yasak_kaydi_fts"
    
    rowid = Column(Integer, primary_key=True)
    yasak_id = Column(Integer, nullable=False, index=True,
                     comment="yasak_kaydi.id foreign key")
    normalized_unvan = Column(Text, nullable=False,
                             comment="Full-text search için normalize edilmiş ünvan")
    
    # FTS5 için gerekli: Virtual table olarak oluşturulacak
    # __table_args__ ile FTS5 tanımı yapılacak (db.py'de)
    
    def __repr__(self):
        return f"<YasakKaydiFTS(rowid={self.rowid}, yasak_id={self.yasak_id})>"
