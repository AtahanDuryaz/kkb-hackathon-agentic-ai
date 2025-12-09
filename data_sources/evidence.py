# data_sources/evidence.py
"""
KANIT/KAYNAK VERİLERİ
Haberler ve resmi dokümantasyon kaynakları
Agent tarafından anahtar kelimeler ile aranıp toplanır
"""

# ============================================================================
# ANAHTAR KELİME HAVUZU
# ============================================================================
KEYWORD_POOL = {
    "finansal_riskler": [
        "para cezası",
        "iflas",
        "borç",
        "kredi kesme",
        "likidite sorunu",
        "kur riski"
    ],
    "yasal_sorunlar": [
        "dava",
        "mahkeme",
        "ihlaç",
        "ceza",
        "yasaklama",
        "lisans iptal"
    ],
    "operasyonel": [
        "grev",
        "işçi hareketi",
        "iş kazası",
        "üretim kesintisi",
        "gümrük problemi",
        "lojistik sorunu"
    ],
    "yönetim_degisikligi": [
        "CEO değişimi",
        "yönetim kurulu",
        "ortaklık değişimi",
        "hisse devri",
        "başkan istifası"
    ],
    "pazarlama_imaj": [
        "skandal",
        "kriz",
        "ürün geri çağırma",
        "kirlilik",
        "çevre problemi",
        "müşteri şikayeti"
    ],
    "pozitif_gelismeler": [
        "yeni projesi",
        "genişleme",
        "satın alma",
        "ortaklık anlaşması",
        "sermaye artırımı",
        "başarı",
        "rekor"
    ]
}


def get_evidence_data():
    """
    Şirket hakkında toplanmış haber ve kaynak verilerini döndüren fonksiyon.
    Agent tarafından anahtar kelimeler ve zaman aralığı kullanılarak aranır.
    
    Returns:
        dict: Haber kaynakları ve tarama sonuçları
    """
    return {
        # HABER KAYNAKLARI (Agent bunlara gidip arama yapacak)
        "news_sources": [
            {
                "name": "Resmi Gazete",
                "source_key": "official_gazette",
                "base_url": "https://www.resmigazete.gov.tr",
                "search_endpoint": "/search",
                "priority": 1  # En yüksek öncelik
            },
            {
                "name": "CNN Türk",
                "source_key": "cnn_turk",
                "base_url": "https://www.cnnturk.com",
                "search_endpoint": "/search",
                "priority": 2
            },
            {
                "name": "CNBC Türk",
                "source_key": "cnbc_turk",
                "base_url": "https://www.cnbcturk.com",
                "search_endpoint": "/search",
                "priority": 2
            },
            {
                "name": "Bloomberg",
                "source_key": "bloomberg",
                "base_url": "https://www.bloomberg.com",
                "search_endpoint": "/search",
                "priority": 2
            },
            {
                "name": "Finansal Gazete",
                "source_key": "finansal_gazete",
                "base_url": "https://www.finansalgazete.com",
                "search_endpoint": "/search",
                "priority": 3
            }
        ],
        
        # AGENT TARAMA PARAMETRELERİ
        "agent_search_config": {
            "keywords": [],  # Agent tarafından aranacak anahtar kelimeler
            "start_year": None,  # Başlangıç yılı (örn: 2017)
            "end_year": None,  # Bitiş yılı (günümüz)
            "max_results_per_source": 20,  # Kaynak başına max sonuç
            "timeout": 30,  # API timeout (saniye)
            "retry_count": 3  # Başarısız istekleri yeniden dene
        },
        
        # AGENT TARAMA SONUÇLARI (HABERLERİN HAM LISTI)
        "agent_search_results": [
            # Her haber: {
            #   "title": str,
            #   "source": str,
            #   "source_key": str,
            #   "url": str,
            #   "date": str,
            #   "content_summary": str
            # }
        ],
        
        # DOKÜMANTASYON DOSYALARI
        "files": [
            # Her dosya: {
            #   "name": str,
            #   "path": str,
            #   "type": str,  # pdf, doc, image vb.
            #   "extracted_text": str
            # }
        ],
        
        # HAM METİN (OCR'dan gelen)
        "extracted_raw_text": None
    }

