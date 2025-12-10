"""
Fuzzy Matching Module
RapidFuzz kullanarak firma ismi benzerlik araması
"""

from typing import List, Tuple
from rapidfuzz import fuzz

from .models import YasakKaydi
from .utils import normalize_tr


def find_fuzzy_match(
    db,
    firm_name: str,
    limit: int = 5,
    threshold: int = 60
) -> List[Tuple]:
    """
    Veritabanında fuzzy string matching ile firma ara
    
    Giriş firma adını normalize eder ve DB'deki tüm kayıtların
    normalized_unvan alanıyla RapidFuzz token_set_ratio kullanarak
    karşılaştırır. En yüksek skorlu eşleşmeleri döndürür.
    
    Args:
        db: SQLAlchemy session
        firm_name: Aranacak firma adı (orijinal form, normalize edilecek)
        limit: Döndürülecek maksimum sonuç sayısı (default: 5)
        threshold: Minimum benzerlik skoru (0-100, default: 60)
    
    Returns:
        List[Tuple[YasakKaydi, int]]: (Kayıt, benzerlik skoru) çiftleri
        Skorlara göre azalan sırada
    
    Example:
        >>> with get_db() as db:
        ...     matches = find_fuzzy_match(db, "ACME İnşaat Ltd", limit=3)
        ...     for record, score in matches:
        ...         print(f"{score}% - {record.yasakli_firma_unvan}")
        95% - ACME İNŞAAT LTD. ŞTİ.
        87% - ACME İNŞ. TİC. LTD. ŞTİ.
        72% - ACME YAPI İNŞAAT LTD.
    """
    # Giriş firma adını normalize et
    normalized_search = normalize_tr(firm_name).strip()
    
    if not normalized_search:
        return []
    
    # Tüm aktif kayıtları çek
    all_records = db.query(YasakKaydi).filter(
        YasakKaydi.is_active == True,
        YasakKaydi.normalized_unvan.isnot(None)
    ).all()
    
    if not all_records:
        return []
    
    # Her kayıt için benzerlik skoru hesapla
    matches = []
    for record in all_records:
        # token_set_ratio: Kelime setlerini karşılaştırır, sıra önemsiz
        # "ABC LTD ŞTİ" ve "ŞTİ ABC LTD" için yüksek skor verir
        score = fuzz.token_set_ratio(
            normalized_search,
            record.normalized_unvan
        )
        
        # Threshold'dan yüksek skorları ekle
        if score >= threshold:
            matches.append((record, score))
    
    # Skorlara göre azalan sırada sırala ve limit kadar al
    matches.sort(key=lambda x: x[1], reverse=True)
    
    return matches[:limit]
