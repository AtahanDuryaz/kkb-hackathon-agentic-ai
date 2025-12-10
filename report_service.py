"""
FastAPI Backend Mikroservis - Rapor Üretimi
Streamlit uygulamasından çağrılacak mikroservis

Endpoints:
- POST /generate_report: Kurumsal veri ve konfigürasyonla rapor üret
- GET /health: Servis sağlık kontrolü
- POST /check_ban: Firma yasak kontrolü
"""

from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime, date
import os
from contextlib import contextmanager

from sqlalchemy import create_engine, and_
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.ext.declarative import declarative_base

# ============================================================
# MONKEY PATCH: Normalize TR Fix
# ============================================================
def normalize_tr_fixed(text: str) -> str:
    """Türkçe karakterleri Latin'e çevir"""
    if not text:
        return ""
    replacements = [
        ('İ', 'I'), ('ı', 'i'), ('Ş', 'S'), ('ş', 's'),
        ('Ğ', 'G'), ('ğ', 'g'), ('Ü', 'U'), ('ü', 'u'),
        ('Ö', 'O'), ('ö', 'o'), ('Ç', 'C'), ('ç', 'c')
    ]
    for tr_char, latin_char in replacements:
        text = text.replace(tr_char, latin_char)
    return text.upper()

# Patch uygula
try:
    import rg_scraper.utils as utils_module
    utils_module.normalize_tr = normalize_tr_fixed
except:
    pass

# ============================================================
# CONFIGURATION
# ============================================================
RG_DATABASE_URL = os.getenv(
    "RG_DATABASE_URL",
    "sqlite:///./rg_yasak.db"  # Default: Local SQLite DB
)

# FastAPI uygulaması
app = FastAPI(
    title="KKB Report Service",
    description="Resmi Gazete Yasak Kontrolü ve Rapor Üretimi Mikroservisi",
    version="1.0.0"
)

# CORS Middleware (Streamlit'ten gelen istekleri kabul et)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Production'da sınırla
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================================
# DATABASE MODELS (RG Scraper DB - Read-Only Access)
# ============================================================
Base = declarative_base()

# RG Scraper DB Engine (Salt Okunur)
rg_engine = create_engine(
    RG_DATABASE_URL,
    echo=False,
    pool_pre_ping=True,
    connect_args={"check_same_thread": False} if "sqlite" in RG_DATABASE_URL else {}
)
RGSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=rg_engine)


# YasakKaydi Modeli (rg_scraper/models.py'den kopyalandı - salt okunur)
from sqlalchemy import Column, Integer, String, Date, Boolean, Text, Index

class YasakKaydi(Base):
    """
    Resmi Gazete Yasaklama Kararı Kaydı
    (Read-Only Model - rg_scraper DB'den veri okumak için)
    """
    __tablename__ = "yasak_kaydi"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    
    # PDF Meta
    pdf_url = Column(String(500), nullable=False)
    page_no = Column(Integer, nullable=False)
    
    # Ana Bilgiler
    yasak_kayit_no = Column(String(100))
    ikn = Column(String(100))
    bakanlik = Column(String(200))
    yasak_suresi = Column(String(100))
    yasak_baslangic_tarihi = Column(Date)
    yasak_bitis_tarihi = Column(Date)
    rg_tarihi = Column(Date)
    
    # İdare Bilgileri
    idare_unvan = Column(Text)
    idare_adres = Column(Text)
    
    # Yasaklı Firma
    yasakli_firma_unvan = Column(Text)
    normalized_unvan = Column(String(500))  # Normalized firma adı (fuzzy search için)
    vergi_no = Column(String(50))
    tc_no = Column(String(11))
    firma_adres = Column(Text)
    
    # Status
    is_active = Column(Boolean, default=True, nullable=False)
    
    # Timestamps
    created_at = Column(Date, default=datetime.utcnow)
    updated_at = Column(Date, default=datetime.utcnow, onupdate=datetime.utcnow)


class Ortak(Base):
    """
    Yasaklı Firmanın Ortakları
    (Read-Only Model)
    """
    __tablename__ = "ortak"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    yasak_id = Column(Integer, nullable=False)  # Foreign key to yasak_kaydi
    
    unvan = Column(String(500))
    normalized_unvan = Column(String(500))
    kimlik_no = Column(String(50))
    kimlik_tipi = Column(String(20))


# ============================================================
# PYDANTIC MODELS (Request/Response Schemas)
# ============================================================

class CorporateData(BaseModel):
    """Kurumsal Veri (app.py'den gelen)"""
    company_name: str = Field(..., description="Şirket ünvanı")
    trade_registry_no: str = Field(..., description="Ticaret sicil numarası")
    start_date: date = Field(..., description="Tarama başlangıç tarihi")
    end_date: date = Field(..., description="Tarama bitiş tarihi")
    
    class Config:
        json_schema_extra = {
            "example": {
                "company_name": "ABC İnşaat Ltd. Şti.",
                "trade_registry_no": "123456",
                "start_date": "2024-01-01",
                "end_date": "2024-12-31"
            }
        }


class EvidenceConfig(BaseModel):
    """Kanıt Toplama Konfigürasyonu"""
    news_sources: Optional[List[str]] = Field(default=[], description="Haber kaynakları")
    sentiment_analysis: bool = Field(default=True, description="Duygu analizi yapılsın mı?")
    include_partners: bool = Field(default=True, description="Ortak bilgileri dahil edilsin mi?")
    
    class Config:
        json_schema_extra = {
            "example": {
                "news_sources": ["reuters", "bloomberg"],
                "sentiment_analysis": True,
                "include_partners": True
            }
        }


class ReportRequest(BaseModel):
    """Rapor Üretim İsteği (Streamlit'ten gelen)"""
    corporate_data: CorporateData
    evidence_config: Optional[EvidenceConfig] = Field(default_factory=EvidenceConfig)
    
    class Config:
        json_schema_extra = {
            "example": {
                "corporate_data": {
                    "company_name": "ABC İnşaat Ltd. Şti.",
                    "trade_registry_no": "123456",
                    "start_date": "2024-01-01",
                    "end_date": "2024-12-31"
                },
                "evidence_config": {
                    "news_sources": ["reuters"],
                    "sentiment_analysis": True,
                    "include_partners": True
                }
            }
        }


class BanRecord(BaseModel):
    """Yasak Kaydı (Response)"""
    yasak_kayit_no: Optional[str]
    ikn: Optional[str]
    bakanlik: Optional[str]
    yasak_suresi: Optional[str]
    yasak_baslangic_tarihi: Optional[date]
    yasak_bitis_tarihi: Optional[date]
    rg_tarihi: Optional[date]
    idare_unvan: Optional[str]
    yasakli_firma_unvan: Optional[str]
    vergi_no: Optional[str]
    tc_no: Optional[str]
    is_active: bool
    pdf_url: Optional[str]
    page_no: Optional[int]
    
    class Config:
        from_attributes = True


class ReportResponse(BaseModel):
    """Rapor Üretim Sonucu"""
    success: bool
    message: str
    ban_records: List[BanRecord] = Field(default_factory=list)
    total_bans: int = 0
    active_bans: int = 0
    query_info: Dict[str, Any] = Field(default_factory=dict)
    generated_at: datetime = Field(default_factory=datetime.utcnow)
    final_report: Optional[Dict[str, Any]] = Field(default=None, description="Nihai JSON raporu (corporate + evidence + sentiment + dashboard)")
    
    class Config:
        json_schema_extra = {
            "example": {
                "success": True,
                "message": "2 yasak kaydı bulundu",
                "total_bans": 2,
                "active_bans": 1,
                "ban_records": [
                    {
                        "yasak_kayit_no": "2024-001",
                        "yasakli_firma_unvan": "ABC İNŞAAT LTD. ŞTİ.",
                        "yasak_baslangic_tarihi": "2024-01-15",
                        "yasak_bitis_tarihi": "2025-01-15",
                        "is_active": True
                    }
                ],
                "query_info": {
                    "company_name": "ABC İnşaat Ltd. Şti.",
                    "date_range": "2024-01-01 - 2024-12-31"
                },
                "final_report": {
                    "corporate": {},
                    "evidence": {},
                    "sentiment": {},
                    "dashboard": {}
                }
            }
        }


# ============================================================
# REPORT BUILDING LOGIC
# ============================================================

def build_final_report(
    corporate_data: CorporateData,
    ban_records: List[YasakKaydi],
    evidence_config: EvidenceConfig
) -> Dict[str, Any]:
    """
    Nihai JSON raporunu oluştur
    
    Şema: corporate + evidence + sentiment + dashboard
    
    Args:
        corporate_data: Şirket bilgileri (app.py'den gelen)
        ban_records: Bulunan yasak kayıtları
        evidence_config: Kanıt toplama konfigürasyonu
    
    Returns:
        Dict: Nihai rapor JSON'u
    """
    # ============================================================
    # 1. CORPORATE ŞEMASI
    # ============================================================
    corporate_section = {
        "company_name": corporate_data.company_name,
        "tax_id": None,  # Streamlit'ten gelmiyor, opsiyonel
        "trade_registry_no": corporate_data.trade_registry_no,
        "current_capital": None,
        "address": None,
        "managers": [],
        "shareholders": [],
        "query_period": {
            "start_date": corporate_data.start_date.isoformat(),
            "end_date": corporate_data.end_date.isoformat()
        }
    }
    
    # ============================================================
    # 2. EVIDENCE ŞEMASI
    # ============================================================
    # Yasak kayıtlarını agent_search_results'a dönüştür
    agent_search_results = []
    
    for ban in ban_records:
        # Her yasak kaydını bir haber/kaynak gibi formatla
        search_result = {
            "title": f"Yasaklama Kararı - Kayıt No: {ban.yasak_kayit_no or 'N/A'}",
            "source": "Resmi Gazete",
            "source_key": "official_gazette",
            "url": ban.pdf_url or "",
            "date": ban.rg_tarihi.isoformat() if ban.rg_tarihi else None,
            "content_summary": build_ban_summary(ban),
            "metadata": {
                "yasak_kayit_no": ban.yasak_kayit_no,
                "ikn": ban.ikn,
                "bakanlik": ban.bakanlik,
                "yasak_suresi": ban.yasak_suresi,
                "yasak_baslangic_tarihi": ban.yasak_baslangic_tarihi.isoformat() if ban.yasak_baslangic_tarihi else None,
                "yasak_bitis_tarihi": ban.yasak_bitis_tarihi.isoformat() if ban.yasak_bitis_tarihi else None,
                "is_active": ban.is_active,
                "idare_unvan": ban.idare_unvan,
                "page_no": ban.page_no
            }
        }
        agent_search_results.append(search_result)
    
    evidence_section = {
        "news_sources": [
            {
                "name": "Resmi Gazete",
                "source_key": "official_gazette",
                "base_url": "https://www.resmigazete.gov.tr",
                "search_endpoint": "/search",
                "priority": 1
            }
        ],
        "agent_search_config": {
            "keywords": ["yasaklama", "ihale", corporate_data.company_name],
            "start_year": corporate_data.start_date.year,
            "end_year": corporate_data.end_date.year,
            "max_results_per_source": 20,
            "timeout": 30,
            "retry_count": 3
        },
        "agent_search_results": agent_search_results,
        "files": [],
        "extracted_raw_text": None
    }
    
    # ============================================================
    # 3. SENTIMENT ŞEMASI (Temsili)
    # ============================================================
    # Yasaklar negatif sentiment olarak değerlendirilir
    total_news = len(ban_records)
    negative_count = sum(1 for b in ban_records if b.is_active)
    neutral_count = total_news - negative_count
    
    # Sentiment skoru: Aktif yasak varsa negatif
    overall_score = -5.0 if negative_count > 0 else 0.0
    if negative_count >= 3:
        overall_score = -8.0  # Çok sayıda yasak
    
    sentiment_section = {
        "overall_sentiment_score": overall_score,
        "sentiment_breakdown": {
            "positive": 0,
            "neutral": neutral_count,
            "negative": negative_count
        },
        "total_news_analyzed": total_news,
        "sentiment_trend": [],
        "analyzed_news_list": [
            {
                "title": result["title"],
                "source": result["source"],
                "date": result["date"],
                "sentiment": "negative" if result["metadata"]["is_active"] else "neutral",
                "sentiment_score": -70.0 if result["metadata"]["is_active"] else -30.0,
                "url": result["url"],
                "content_summary": result["content_summary"]
            }
            for result in agent_search_results
        ]
    }
    
    # ============================================================
    # 4. DASHBOARD ŞEMASI
    # ============================================================
    active_bans = sum(1 for b in ban_records if b.is_active)
    total_bans = len(ban_records)
    
    # Risk seviyesi belirleme
    if active_bans >= 3:
        risk_level = "HIGH"
        confidence_score = 20
    elif active_bans >= 1:
        risk_level = "MEDIUM"
        confidence_score = 50
    elif total_bans > 0:
        risk_level = "LOW"
        confidence_score = 70
    else:
        risk_level = "LOW"
        confidence_score = 90
    
    # Özet metni oluştur
    summary_text = generate_executive_summary(
        company_name=corporate_data.company_name,
        total_bans=total_bans,
        active_bans=active_bans,
        ban_records=ban_records
    )
    
    # Timeline oluştur
    timeline = []
    for ban in sorted(ban_records, key=lambda x: x.yasak_baslangic_tarihi or date.min):
        if ban.yasak_baslangic_tarihi:
            timeline.append({
                "date": ban.yasak_baslangic_tarihi.isoformat(),
                "event": f"Yasaklama Kararı: {ban.yasak_kayit_no or 'N/A'}",
                "type": "ban_start",
                "severity": "high" if ban.is_active else "medium",
                "details": f"{ban.bakanlik or 'N/A'} - {ban.idare_unvan or 'N/A'}"
            })
        
        if ban.yasak_bitis_tarihi:
            timeline.append({
                "date": ban.yasak_bitis_tarihi.isoformat(),
                "event": f"Yasak Bitiş: {ban.yasak_kayit_no or 'N/A'}",
                "type": "ban_end",
                "severity": "low",
                "details": f"Süre sonu"
            })
    
    dashboard_section = {
        "confidence_score": confidence_score,
        "risk_level": risk_level,
        "is_banned": active_bans > 0,  # ÖNEMLİ: Aktif yasak varsa True
        "summary_text": summary_text,
        "timeline": sorted(timeline, key=lambda x: x["date"], reverse=True)
    }
    
    # ============================================================
    # 5. NİHAİ RAPOR
    # ============================================================
    final_report = {
        "corporate": corporate_section,
        "evidence": evidence_section,
        "sentiment": sentiment_section,
        "dashboard": dashboard_section,
        "metadata": {
            "report_generated_at": datetime.utcnow().isoformat(),
            "total_ban_records_found": total_bans,
            "active_ban_records": active_bans,
            "query_period": f"{corporate_data.start_date} - {corporate_data.end_date}"
        }
    }
    
    return final_report


def build_ban_summary(ban: YasakKaydi) -> str:
    """
    Yasak kaydı için özet metin oluştur
    
    Args:
        ban: YasakKaydi model instance
    
    Returns:
        str: Özet metin
    """
    parts = []
    
    if ban.yasakli_firma_unvan:
        parts.append(f"Firma: {ban.yasakli_firma_unvan}")
    
    if ban.bakanlik:
        parts.append(f"Bakanlık: {ban.bakanlik}")
    
    if ban.yasak_suresi:
        parts.append(f"Yasak Süresi: {ban.yasak_suresi}")
    
    if ban.yasak_baslangic_tarihi and ban.yasak_bitis_tarihi:
        parts.append(
            f"Tarih: {ban.yasak_baslangic_tarihi.strftime('%d.%m.%Y')} - "
            f"{ban.yasak_bitis_tarihi.strftime('%d.%m.%Y')}"
        )
    
    if ban.idare_unvan:
        parts.append(f"İdare: {ban.idare_unvan}")
    
    parts.append(f"Durum: {'AKTİF' if ban.is_active else 'PASİF'}")
    
    return " | ".join(parts)


def generate_executive_summary(
    company_name: str,
    total_bans: int,
    active_bans: int,
    ban_records: List[YasakKaydi]
) -> str:
    """
    Yönetici özeti oluştur (Markdown formatında)
    
    Args:
        company_name: Şirket adı
        total_bans: Toplam yasak sayısı
        active_bans: Aktif yasak sayısı
        ban_records: Yasak kayıtları
    
    Returns:
        str: Markdown formatında özet
    """
    if total_bans == 0:
        return f"""
# Yönetici Özeti

**{company_name}** firması için yapılan Resmi Gazete taramasında **herhangi bir yasaklama kararı bulunmamıştır**.

## Sonuç
✅ Firma, kamu ihaleleri açısından temiz bir geçmişe sahiptir.
"""
    
    # Aktif yasaklar varsa
    if active_bans > 0:
        summary = f"""
# Yönetici Özeti - UYARI ⚠️

**{company_name}** firması için yapılan Resmi Gazete taramasında **{active_bans} adet AKTİF yasaklama kararı** tespit edilmiştir.

## Kritik Bulgular

- **Toplam Yasak Sayısı**: {total_bans}
- **Aktif Yasak Sayısı**: {active_bans} ⚠️
- **Risk Seviyesi**: {'YÜKSEK 🔴' if active_bans >= 3 else 'ORTA 🟡'}

## Yasak Detayları

"""
        for idx, ban in enumerate(ban_records[:5], 1):  # İlk 5 yasakı göster
            if ban.is_active:
                summary += f"""
### {idx}. Yasak Kaydı (AKTİF)
- **Kayıt No**: {ban.yasak_kayit_no or 'N/A'}
- **Bakanlık**: {ban.bakanlik or 'N/A'}
- **Süre**: {ban.yasak_suresi or 'N/A'}
- **Başlangıç**: {ban.yasak_baslangic_tarihi.strftime('%d.%m.%Y') if ban.yasak_baslangic_tarihi else 'N/A'}
- **Bitiş**: {ban.yasak_bitis_tarihi.strftime('%d.%m.%Y') if ban.yasak_bitis_tarihi else 'N/A'}
- **İdare**: {ban.idare_unvan or 'N/A'}

"""
        
        summary += f"""
## Öneri
❌ Bu firma ile ticari ilişki kurulması **önerilmez**. Aktif yasaklama kararları nedeniyle kamu ihalelerine katılım yasağı bulunmaktadır.
"""
    
    else:
        # Sadece pasif yasaklar var
        summary = f"""
# Yönetici Özeti

**{company_name}** firması için yapılan Resmi Gazete taramasında **{total_bans} adet geçmiş yasaklama kararı** bulunmuştur.

## Bulgular

- **Toplam Yasak Sayısı**: {total_bans}
- **Aktif Yasak Sayısı**: 0 ✅
- **Risk Seviyesi**: DÜŞÜK 🟢

## Not
Firmaya ait yasaklama kararları **süresi dolmuş** durumda. Güncel olarak aktif bir yasak bulunmamaktadır.

## Öneri
⚠️ Geçmiş yasaklar göz önünde bulundurularak dikkatli değerlendirme yapılması önerilir.
"""
    
    return summary.strip()


# ============================================================
# DATABASE DEPENDENCY
# ============================================================

@contextmanager
def get_rg_db():
    """
    RG Scraper DB Session (Salt Okunur)
    Context manager ile otomatik kapatma
    """
    db = RGSessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_rg_db_dependency():
    """FastAPI Dependency Injection için"""
    db = RGSessionLocal()
    try:
        yield db
    finally:
        db.close()


# ============================================================
# BUSINESS LOGIC - YASAK SORGULAMA
# ============================================================

def normalize_tr(text: str) -> str:
    """
    Türkçe karakterleri normalize et (fuzzy matching için)
    rg_scraper/utils.py'den kopyalandı
    """
    if not text:
        return ""
    
    char_map = {
        'İ': 'I', 'ı': 'i', 'Ş': 'S', 'ş': 's',
        'Ğ': 'G', 'ğ': 'g', 'Ü': 'U', 'ü': 'u',
        'Ö': 'O', 'ö': 'o', 'Ç': 'C', 'ç': 'c',
        'Â': 'A', 'â': 'a', 'Î': 'I', 'î': 'i',
        'Û': 'U', 'û': 'u'
    }
    
    result = text.upper()
    for tr_char, eng_char in char_map.items():
        result = result.replace(tr_char, eng_char)
    
    # Fazla boşlukları temizle
    result = ' '.join(result.split())
    
    return result


def query_yasak_by_firm(
    db: Session,
    firm_name: str,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    only_active: bool = True
) -> List[YasakKaydi]:
    """
    Firma adına göre yasak kayıtlarını sorgula
    
    Args:
        db: SQLAlchemy session
        firm_name: Firma ünvanı (normalize edilecek)
        start_date: Yasak başlangıç tarihi filtresi (opsiyonel)
        end_date: Yasak bitiş tarihi filtresi (opsiyonel)
        only_active: Sadece aktif yasaklar mı? (default: True)
    
    Returns:
        List[YasakKaydi]: Bulunan yasak kayıtları
    
    Example:
        >>> with get_rg_db() as db:
        ...     records = query_yasak_by_firm(db, "ABC İnşaat", only_active=True)
        ...     print(f"Found {len(records)} bans")
    """
    # Firma adını normalize et
    normalized_name = normalize_tr(firm_name)
    
    # Base query
    query = db.query(YasakKaydi).filter(
        YasakKaydi.normalized_unvan.like(f"%{normalized_name}%")
    )
    
    # Aktif yasak filtresi
    if only_active:
        query = query.filter(YasakKaydi.is_active == True)
    
    # Tarih filtresi
    if start_date:
        query = query.filter(
            YasakKaydi.yasak_baslangic_tarihi >= start_date
        )
    
    if end_date:
        query = query.filter(
            YasakKaydi.yasak_bitis_tarihi <= end_date
        )
    
    # Sonuçları döndür (tarihe göre sırala)
    results = query.order_by(
        YasakKaydi.yasak_baslangic_tarihi.desc()
    ).all()
    
    return results


def query_yasak_by_tax_id(
    db: Session,
    tax_id: str,
    only_active: bool = True
) -> List[YasakKaydi]:
    """
    Vergi numarasına göre yasak kayıtlarını sorgula
    
    Args:
        db: SQLAlchemy session
        tax_id: Vergi numarası
        only_active: Sadece aktif yasaklar mı?
    
    Returns:
        List[YasakKaydi]: Bulunan yasak kayıtları
    """
    # Sadece rakamları al
    tax_id_clean = ''.join(filter(str.isdigit, tax_id))
    
    query = db.query(YasakKaydi).filter(
        YasakKaydi.vergi_no.like(f"%{tax_id_clean}%")
    )
    
    if only_active:
        query = query.filter(YasakKaydi.is_active == True)
    
    return query.order_by(
        YasakKaydi.yasak_baslangic_tarihi.desc()
    ).all()


def query_yasak_by_registry_no(
    db: Session,
    registry_no: str,
    only_active: bool = True
) -> List[YasakKaydi]:
    """
    Sicil numarasına göre yasak kayıtlarını sorgula
    
    NOT: Sicil numarası DB'de IKN alanında saklanıyor
    
    Args:
        db: SQLAlchemy session
        registry_no: Ticaret sicil numarası
        only_active: Sadece aktif yasaklar mı?
    
    Returns:
        List[YasakKaydi]: Bulunan yasak kayıtları
    """
    registry_clean = ''.join(filter(str.isdigit, registry_no))
    
    query = db.query(YasakKaydi).filter(
        YasakKaydi.ikn.like(f"%{registry_clean}%")
    )
    
    if only_active:
        query = query.filter(YasakKaydi.is_active == True)
    
    return query.order_by(
        YasakKaydi.yasak_baslangic_tarihi.desc()
    ).all()


# ============================================================
# API ENDPOINTS
# ============================================================

@app.get("/")
async def root():
    """Root endpoint - Servis bilgisi"""
    return {
        "service": "KKB Report Service",
        "version": "1.0.0",
        "status": "running",
        "endpoints": {
            "health": "/health",
            "generate_report": "POST /generate_report",
            "check_ban": "POST /check_ban"
        }
    }


@app.get("/health")
async def health_check():
    """Servis sağlık kontrolü"""
    try:
        # DB bağlantısını test et
        with get_rg_db() as db:
            db.execute("SELECT 1")
        
        return {
            "status": "healthy",
            "database": "connected",
            "timestamp": datetime.utcnow()
        }
    except Exception as e:
        raise HTTPException(
            status_code=503,
            detail=f"Service unhealthy: {str(e)}"
        )


@app.post("/generate_report", response_model=ReportResponse)
async def generate_report(
    request: ReportRequest,
    db: Session = Depends(get_rg_db_dependency)
):
    """
    Kurumsal veri ve konfigürasyonla tam rapor üret
    
    Workflow:
    1. Firma adına göre yasak kayıtlarını sorgula (query_yasak_by_firm)
    2. Yasak kayıtlarını evidence.agent_search_results'a dönüştür
    3. Nihai JSON raporu oluştur (corporate, evidence, sentiment, dashboard)
    4. dashboard.is_banned alanını yasak durumuna göre ayarla
    5. 200 OK ile döndür
    
    Args:
        request: ReportRequest (corporate_data + evidence_config)
        db: RG Scraper DB session
    
    Returns:
        ReportResponse: Tam rapor JSON'u
    """
    try:
        corporate = request.corporate_data
        config = request.evidence_config or EvidenceConfig()
        
        # ============================================================
        # 1. YASAK KAYITLARINI SORGULA
        # ============================================================
        ban_records = query_yasak_by_firm(
            db=db,
            firm_name=corporate.company_name,
            start_date=corporate.start_date,
            end_date=corporate.end_date,
            only_active=False  # Hem aktif hem pasif yasakları al
        )
        
        # İstatistikleri hesapla
        total_bans = len(ban_records)
        active_bans = sum(1 for r in ban_records if r.is_active)
        
        # ============================================================
        # 2. NİHAİ RAPOR JSON'UNU OLUŞTUR
        # ============================================================
        final_report = build_final_report(
            corporate_data=corporate,
            ban_records=ban_records,
            evidence_config=config
        )
        
        # ============================================================
        # 3. RESPONSE OLUŞTUR
        # ============================================================
        response = ReportResponse(
            success=True,
            message=f"Rapor başarıyla oluşturuldu: {total_bans} yasak kaydı bulundu ({active_bans} aktif)",
            ban_records=[
                BanRecord.model_validate(record) 
                for record in ban_records
            ],
            total_bans=total_bans,
            active_bans=active_bans,
            query_info={
                "company_name": corporate.company_name,
                "trade_registry_no": corporate.trade_registry_no,
                "date_range": f"{corporate.start_date} - {corporate.end_date}",
                "search_normalized": normalize_tr(corporate.company_name),
                "include_partners": config.include_partners
            },
            generated_at=datetime.utcnow()
        )
        
        # Nihai rapor JSON'unu response'a ekle
        response.final_report = final_report
        
        return response
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Rapor üretimi başarısız: {str(e)}"
        )


@app.post("/check_ban")
async def check_ban(
    company_name: Optional[str] = None,
    tax_id: Optional[str] = None,
    registry_no: Optional[str] = None,
    only_active: bool = True,
    db: Session = Depends(get_rg_db_dependency)
):
    """
    Hızlı yasak kontrolü
    
    Args:
        company_name: Firma ünvanı
        tax_id: Vergi numarası
        registry_no: Ticaret sicil numarası
        only_active: Sadece aktif yasaklar mı?
    
    Returns:
        Dict: Yasak durumu ve kayıtlar
    """
    if not any([company_name, tax_id, registry_no]):
        raise HTTPException(
            status_code=400,
            detail="En az bir arama kriteri gerekli (company_name, tax_id, registry_no)"
        )
    
    try:
        records = []
        
        # Firma adına göre ara
        if company_name:
            records.extend(
                query_yasak_by_firm(db, company_name, only_active=only_active)
            )
        
        # Vergi numarasına göre ara
        if tax_id:
            records.extend(
                query_yasak_by_tax_id(db, tax_id, only_active=only_active)
            )
        
        # Sicil numarasına göre ara
        if registry_no:
            records.extend(
                query_yasak_by_registry_no(db, registry_no, only_active=only_active)
            )
        
        # Duplicate kayıtları temizle
        unique_records = {r.id: r for r in records}.values()
        
        return {
            "banned": len(unique_records) > 0,
            "total_bans": len(unique_records),
            "active_bans": sum(1 for r in unique_records if r.is_active),
            "records": [
                BanRecord.model_validate(r) 
                for r in unique_records
            ],
            "query": {
                "company_name": company_name,
                "tax_id": tax_id,
                "registry_no": registry_no,
                "only_active": only_active
            }
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Sorgu başarısız: {str(e)}"
        )


# ============================================================
# STARTUP/SHUTDOWN EVENTS
# ============================================================

@app.on_event("startup")
async def startup_event():
    """Servis başlatma eventi"""
    print("=" * 60)
    print("🚀 KKB Report Service Starting...")
    print(f"   Database: {RG_DATABASE_URL}")
    print(f"   Time: {datetime.utcnow()}")
    print("=" * 60)


@app.on_event("shutdown")
async def shutdown_event():
    """Servis kapatma eventi"""
    print("=" * 60)
    print("🛑 KKB Report Service Shutting Down...")
    print("=" * 60)


# ============================================================
# MAIN (Development Server)
# ============================================================

if __name__ == "__main__":
    import uvicorn
    
    # Development server
    uvicorn.run(
        "report_service:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
