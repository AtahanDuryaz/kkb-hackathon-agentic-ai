"""
Veritabanı bağlantı ve CRUD işlemleri
SQLAlchemy kullanarak veritabanı yönetimi

Özellikler:
- Otomatik engine oluşturma (config'den DATABASE_URL)
- Session management (context manager)
- FTS5 desteği (SQLite için)
- Idempotent tablo oluşturma
- Connection pooling
"""

from datetime import date
from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import StaticPool
from contextlib import contextmanager
from typing import Generator, Optional
import logging

from .config import settings
from .models import Base, YasakKaydi, Ortak

# Logging
logger = logging.getLogger(__name__)

# ============================================================
# ENGINE CONFIGURATION
# ============================================================

def _get_engine_kwargs():
    """
    Database type'a göre engine kwargs'ları ayarla
    """
    kwargs = {
        "echo": settings.LOG_LEVEL == "DEBUG",
        "pool_pre_ping": True,  # Connection health check
        "future": True  # SQLAlchemy 2.0 style
    }
    
    # SQLite specific
    if settings.DATABASE_URL.startswith("sqlite"):
        kwargs.update({
            "connect_args": {
                "check_same_thread": False,  # Multi-threading için
                "timeout": 30  # Lock timeout
            },
            "poolclass": StaticPool  # SQLite için StaticPool kullan
        })
    
    # PostgreSQL specific
    elif "postgresql" in settings.DATABASE_URL:
        kwargs.update({
            "pool_size": 10,
            "max_overflow": 20,
            "pool_timeout": 30,
            "pool_recycle": 3600  # 1 saat sonra connection'ları yenile
        })
    
    return kwargs


# Engine oluştur
engine = create_engine(
    settings.DATABASE_URL,
    **_get_engine_kwargs()
)

# SessionLocal factory
SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
    expire_on_commit=False  # Performance için
)


# ============================================================
# SQLITE FTS5 SETUP
# ============================================================

def _is_sqlite():
    """Database SQLite mi?"""
    return settings.DATABASE_URL.startswith("sqlite")


@event.listens_for(engine, "connect")
def _set_sqlite_pragma(dbapi_conn, connection_record):
    """
    SQLite connection'lar için pragma ayarları
    """
    if _is_sqlite():
        cursor = dbapi_conn.cursor()
        # Performance optimizations
        cursor.execute("PRAGMA journal_mode=WAL")  # Write-Ahead Logging
        cursor.execute("PRAGMA synchronous=NORMAL")  # Daha hızlı write
        cursor.execute("PRAGMA cache_size=10000")  # Cache boyutu
        cursor.execute("PRAGMA temp_store=MEMORY")  # Temp data memory'de
        cursor.close()


def _create_fts5_table(conn):
    """
    SQLite FTS5 virtual table ve trigger'ları oluştur
    
    Bu fonksiyon:
    1. FTS5 virtual table oluşturur
    2. INSERT/UPDATE/DELETE trigger'ları ekler
    3. Mevcut verileri FTS5'e kopyalar
    """
    logger.info("Creating FTS5 virtual table...")
    
    # 1. FTS5 Virtual Table oluştur
    conn.execute(text("""
        CREATE VIRTUAL TABLE IF NOT EXISTS yasak_kaydi_fts 
        USING fts5(
            yasak_id UNINDEXED,
            normalized_unvan,
            content='yasak_kaydi',
            content_rowid='id'
        )
    """))
    
    # 2. INSERT Trigger - Yeni kayıt eklendiğinde FTS5'e de ekle
    conn.execute(text("""
        CREATE TRIGGER IF NOT EXISTS yasak_kaydi_fts_insert 
        AFTER INSERT ON yasak_kaydi
        BEGIN
            INSERT INTO yasak_kaydi_fts(rowid, yasak_id, normalized_unvan)
            VALUES (new.id, new.id, new.normalized_unvan);
        END
    """))
    
    # 3. UPDATE Trigger - Kayıt güncellendiğinde FTS5'i de güncelle
    conn.execute(text("""
        CREATE TRIGGER IF NOT EXISTS yasak_kaydi_fts_update
        AFTER UPDATE ON yasak_kaydi
        BEGIN
            UPDATE yasak_kaydi_fts 
            SET normalized_unvan = new.normalized_unvan
            WHERE rowid = new.id;
        END
    """))
    
    # 4. DELETE Trigger - Kayıt silindiğinde FTS5'den de sil
    conn.execute(text("""
        CREATE TRIGGER IF NOT EXISTS yasak_kaydi_fts_delete
        AFTER DELETE ON yasak_kaydi
        BEGIN
            DELETE FROM yasak_kaydi_fts WHERE rowid = old.id;
        END
    """))
    
    conn.commit()
    logger.info("FTS5 setup completed successfully")


# ============================================================
# TABLE CREATION
# ============================================================

def create_tables():
    """
    Tüm veritabanı tablolarını oluştur
    
    İdempotent: Tablolar zaten varsa hata vermez
    SQLite ise FTS5 table ve trigger'ları da oluşturur
    """
    logger.info("Creating database tables...")
    
    try:
        # Normal tablolar oluştur
        Base.metadata.create_all(bind=engine)
        logger.info("✅ Standard tables created")
        
        # SQLite ise FTS5 setup
        if _is_sqlite():
            with engine.begin() as conn:
                _create_fts5_table(conn)
        
        logger.info("✅ All tables created successfully")
        return True
        
    except Exception as e:
        logger.error(f"❌ Error creating tables: {e}")
        raise


def drop_tables():
    """
    Tüm tabloları sil (UYARI: Veri kaybı!)
    
    Sadece development/testing için kullanın
    """
    logger.warning("⚠️  Dropping all tables...")
    
    # FTS5 trigger'ları sil (SQLite)
    if _is_sqlite():
        with engine.begin() as conn:
            conn.execute(text("DROP TRIGGER IF EXISTS yasak_kaydi_fts_insert"))
            conn.execute(text("DROP TRIGGER IF EXISTS yasak_kaydi_fts_update"))
            conn.execute(text("DROP TRIGGER IF EXISTS yasak_kaydi_fts_delete"))
            conn.execute(text("DROP TABLE IF EXISTS yasak_kaydi_fts"))
    
    # Standard tablolar
    Base.metadata.drop_all(bind=engine)
    logger.info("✅ All tables dropped")


# ============================================================
# SESSION MANAGEMENT
# ============================================================

@contextmanager
def get_db() -> Generator[Session, None, None]:
    """
    Database session context manager
    
    Otomatik commit/rollback ve close işlemleri yapar.
    
    Usage:
        with get_db() as db:
            db.query(YasakKaydi).all()
    
    Yields:
        Session: SQLAlchemy session
    """
    db = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception as e:
        db.rollback()
        logger.error(f"Database error: {e}")
        raise
    finally:
        db.close()


def get_session() -> Session:
    """
    Yeni bir session döndür (manuel yönetim için)
    
    UYARI: Session'ı manuel olarak close etmeyi unutmayın!
    Mümkünse get_db() context manager kullanın.
    
    Returns:
        Session: SQLAlchemy session
    """
    return SessionLocal()


# ============================================================
# CRUD HELPER FUNCTIONS
# ============================================================

def save_yasak_kaydi(
    db: Session, 
    data: dict,
    commit: bool = True
) -> Optional[YasakKaydi]:
    """
    Yasaklama kaydını veritabanına kaydet
    
    Idempotent: Aynı (pdf_url, page_no) varsa günceller
    
    Args:
        db: SQLAlchemy session
        data: Yasaklama verisi (dict)
        commit: Auto-commit yapılsın mı?
    
    Returns:
        YasakKaydi instance veya None
    """
    try:
        # Önce aynı kayıt var mı kontrol et (idempotency)
        existing = db.query(YasakKaydi).filter(
            YasakKaydi.pdf_url == data.get('pdf_url'),
            YasakKaydi.page_no == data.get('page_no')
        ).first()
        
        if existing:
            # Güncelle
            for key, value in data.items():
                if hasattr(existing, key):
                    setattr(existing, key, value)
            logger.info(f"Updated existing record: {existing.id}")
            record = existing
        else:
            # Yeni kayıt oluştur
            record = YasakKaydi(**data)
            db.add(record)
            logger.info(f"Created new record")
        
        if commit:
            db.commit()
            db.refresh(record)
        
        return record
        
    except Exception as e:
        logger.error(f"Error saving yasak_kaydi: {e}")
        if commit:
            db.rollback()
        raise


def upsert_yasak_kaydi(
    db: Session,
    record: YasakKaydi,
    commit: bool = True
) -> YasakKaydi:
    """
    YasakKaydi modelini idempotent şekilde upsert et
    
    pdf_url ve page_no kombinasyonu unique constraint olduğu için,
    aynı kayıt varsa günceller, yoksa ekler.
    
    Args:
        db: SQLAlchemy session
        record: YasakKaydi model instance (ortaklar ile birlikte)
        commit: Auto-commit yapılsın mı?
    
    Returns:
        YasakKaydi instance (saved/updated)
        
    Example:
        >>> with get_db() as db:
        ...     record = YasakKaydi(pdf_url="...", page_no=42, ...)
        ...     saved = upsert_yasak_kaydi(db, record)
    """
    try:
        # Mevcut kaydı kontrol et
        existing = db.query(YasakKaydi).filter(
            YasakKaydi.pdf_url == record.pdf_url,
            YasakKaydi.page_no == record.page_no
        ).first()
        
        if existing:
            # UPDATE: Mevcut kaydı güncelle
            logger.info(f"Updating existing record (ID: {existing.id}, Page: {record.page_no})")
            
            # Ana kayıt alanlarını güncelle
            existing.yasak_kayit_no = record.yasak_kayit_no
            existing.ikn = record.ikn
            existing.bakanlik = record.bakanlik
            existing.yasak_suresi = record.yasak_suresi
            existing.yasak_baslangic_tarihi = record.yasak_baslangic_tarihi
            existing.yasak_bitis_tarihi = record.yasak_bitis_tarihi
            existing.rg_tarihi = record.rg_tarihi
            existing.idare_unvan = record.idare_unvan
            existing.idare_adres = record.idare_adres
            existing.yasakli_firma_unvan = record.yasakli_firma_unvan
            existing.normalized_unvan = record.normalized_unvan
            existing.vergi_no = record.vergi_no
            existing.tc_no = record.tc_no
            existing.firma_adres = record.firma_adres
            existing.is_active = record.is_active
            
            # Ortakları güncelle (eski ortakları sil, yenilerini ekle)
            # Cascade delete sayesinde eski ortaklar otomatik silinir
            existing.ortaklar = []
            db.flush()  # Silme işlemini uygula
            
            # Yeni ortakları ekle
            for ortak in record.ortaklar:
                new_ortak = Ortak(
                    yasak_id=existing.id,
                    unvan=ortak.unvan,
                    normalized_unvan=ortak.normalized_unvan,
                    kimlik_no=ortak.kimlik_no,
                    kimlik_tipi=ortak.kimlik_tipi
                )
                existing.ortaklar.append(new_ortak)
            
            result = existing
            
        else:
            # INSERT: Yeni kayıt ekle
            logger.info(f"Inserting new record (Page: {record.page_no})")
            db.add(record)
            result = record
        
        if commit:
            db.commit()
            db.refresh(result)
        
        logger.info(f"Upsert successful (ID: {result.id}, Firma: {result.yasakli_firma_unvan})")
        return result
        
    except Exception as e:
        logger.error(f"Error in upsert_yasak_kaydi: {e}")
        if commit:
            db.rollback()
        raise


def deactivate_expired_bans(
    db: Session,
    check_date: date,
    commit: bool = True
) -> int:
    """
    Süresi dolmuş yasaklamaları deaktive et
    
    yasak_bitis_tarihi < check_date olan ve hala aktif olan
    kayıtları is_active=False yapar.
    
    Args:
        db: SQLAlchemy session
        check_date: Kontrol tarihi (genelde bugün)
        commit: Auto-commit yapılsın mı?
    
    Returns:
        Deaktive edilen kayıt sayısı
        
    Example:
        >>> from datetime import date
        >>> with get_db() as db:
        ...     count = deactivate_expired_bans(db, date.today())
        ...     print(f"Deactivated {count} expired bans")
    """
    try:
        # Süresi dolmuş aktif kayıtları bul
        expired_bans = db.query(YasakKaydi).filter(
            YasakKaydi.is_active == True,
            YasakKaydi.yasak_bitis_tarihi < check_date,
            YasakKaydi.yasak_bitis_tarihi.isnot(None)  # Bitiş tarihi olan kayıtlar
        ).all()
        
        count = len(expired_bans)
        
        if count > 0:
            logger.info(f"Deactivating {count} expired bans (check_date: {check_date})")
            
            # Tümünü deaktive et
            for ban in expired_bans:
                ban.is_active = False
                logger.debug(f"  -> Deactivated: {ban.yasakli_firma_unvan} (ended: {ban.yasak_bitis_tarihi})")
            
            if commit:
                db.commit()
            
            logger.info(f"✅ Successfully deactivated {count} bans")
        else:
            logger.info(f"No expired bans found (check_date: {check_date})")
        
        return count
        
    except Exception as e:
        logger.error(f"Error in deactivate_expired_bans: {e}")
        if commit:
            db.rollback()
        raise


def search_by_unvan(
    db: Session,
    unvan: str,
    use_fts: bool = True,
    limit: int = 100
) -> list[YasakKaydi]:
    """
    Şirket ünvanı ile arama
    
    Args:
        db: SQLAlchemy session
        unvan: Aranacak şirket ünvanı
        use_fts: FTS5 kullan (SQLite için)
        limit: Maksimum sonuç sayısı
    
    Returns:
        YasakKaydi listesi
    """
    from .utils import normalize_tr
    
    normalized = normalize_tr(unvan)
    
    if use_fts and _is_sqlite():
        # FTS5 ile arama
        result = db.execute(text("""
            SELECT yk.* 
            FROM yasak_kaydi yk
            JOIN yasak_kaydi_fts fts ON yk.id = fts.rowid
            WHERE yasak_kaydi_fts MATCH :query
            ORDER BY rank
            LIMIT :limit
        """), {"query": normalized, "limit": limit})
        
        ids = [row[0] for row in result]
        return db.query(YasakKaydi).filter(YasakKaydi.id.in_(ids)).all()
    else:
        # Normal LIKE arama
        return db.query(YasakKaydi).filter(
            YasakKaydi.normalized_unvan.like(f"%{normalized}%")
        ).limit(limit).all()


def search_by_vergi_no(
    db: Session,
    vergi_no: str
) -> Optional[YasakKaydi]:
    """
    Vergi numarası ile arama
    
    Args:
        db: SQLAlchemy session
        vergi_no: Vergi numarası
    
    Returns:
        YasakKaydi veya None
    """
    return db.query(YasakKaydi).filter(
        YasakKaydi.vergi_no == vergi_no
    ).first()


def get_active_bans(db: Session) -> list[YasakKaydi]:
    """
    Aktif yasaklamaları getir
    
    Args:
        db: SQLAlchemy session
    
    Returns:
        Aktif YasakKaydi listesi
    """
    return db.query(YasakKaydi).filter(
        YasakKaydi.is_active == True
    ).all()


# ============================================================
# DATABASE INFO
# ============================================================

def get_db_info() -> dict:
    """
    Veritabanı bilgilerini döndür
    
    Returns:
        Database istatistikleri
    """
    with get_db() as db:
        total_bans = db.query(YasakKaydi).count()
        active_bans = db.query(YasakKaydi).filter(
            YasakKaydi.is_active == True
        ).count()
        total_ortaklar = db.query(Ortak).count()
        
        return {
            'database_url': settings.DATABASE_URL,
            'database_type': 'SQLite' if _is_sqlite() else 'PostgreSQL',
            'total_yasak_kaydi': total_bans,
            'active_yasak_kaydi': active_bans,
            'total_ortaklar': total_ortaklar,
            'fts5_enabled': _is_sqlite()
        }


# ============================================================
# INITIALIZATION
# ============================================================

def init_db():
    """
    Veritabanını başlat (alias for create_tables)
    """
    create_tables()
    logger.info("✅ Database initialized")


# Startup message
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    logger.info("=" * 60)
    logger.info("RG SCRAPER - DATABASE MODULE")
    logger.info("=" * 60)
    
    info = get_db_info()
    for key, value in info.items():
        logger.info(f"  {key}: {value}")
    
    logger.info("=" * 60)
