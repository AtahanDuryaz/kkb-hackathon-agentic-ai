# data_sources/dashboard.py
"""
DASHBOARD VERİLERİ
Rapor özetleri, risk seviyeleri ve timeline bilgileri
"""


def get_dashboard_data():
    """
    Dashboard'da gösterilecek özet verileri döndüren fonksiyon.
    Güven skoru, risk seviyesi, özet metni ve timeline içerir.
    
    Returns:
        dict: Dashboard özet verileri
    """
    return {
        "confidence_score": None,  # Güven Skoru (0-100)
        "risk_level": None,  # Risk Seviyesi (LOW, MEDIUM, HIGH)
        "is_banned": None,  # Yasaklı mı?
        "summary_text": None,  # Yönetici Özeti (Markdown formatında)
        "timeline": []  # Önemli Olaylar Timeline'ı
    }
