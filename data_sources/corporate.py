# data_sources/corporate.py
"""
KURUMSAL/ŞİRKET BİLGİLERİ
Şirket temel bilgileri, yasal bilgiler ve yönetim yapısı
"""


def get_corporate_data():
    """
    Şirket temel bilgilerini döndüren fonksiyon.
    Finansal ve yasal bilgileri içerir.
    
    Returns:
        dict: Şirket temel bilgileri
    """
    return {
        "tax_id": None,  # Vergi Kimlik Numarası
        "trade_registry_no": None,  # Ticaret Sicili Numarası
        "current_capital": None,  # Şirket Sermayesi
        "address": None,  # Adres Bilgisi
        "managers": [],  # Yönetim Kurulu Üyeleri
        "shareholders": []  # Ortaklar ve Hisse Dağılımı
    }
