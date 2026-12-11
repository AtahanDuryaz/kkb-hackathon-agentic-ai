# data_sources/sentiment.py
"""
SENTIMENT ANALİZİ
Haberler ve kaynaklar hakkında duygu analizi (pozitif, negatif, nötr)
"""


def get_sentiment_data():
    """
    Toplanmış haberler için sentiment analizi sonuçlarını döndüren fonksiyon.
    Haberlerin pozitif, negatif veya nötr olması analiz edilir.
    
    Returns:
        dict: Sentiment analizi sonuçları
    """
    return {
        # GENEL SENTIMENT SKORU
        "overall_sentiment_score": None,  # -10 (çok negatif) ... 0 (nötr) ... +10 (çok pozitif)
        
        # SENTIMENT DAĞILIMI
        "sentiment_breakdown": {
            "positive": 0,      # Pozitif haber sayısı
            "neutral": 0,       # Nötr haber sayısı
            "negative": 0       # Negatif haber sayısı
        },
        
        # TOPLAM TARAMA SAYISI
        "total_news_analyzed": 0,
        
        # ZAMAN DİLİMİ İTİBARİYLE SENTIMENT TRENDİ
        "sentiment_trend": [
            # Her dönem: {
            #   "period": str,  # "2023-Q1", "2023-Q2" vb.
            #   "score": float,
            #   "count": int
            # }
        ],
        
        # DETAYLı HABER LİSTESİ (SENTIMENT İLE BİRLİKTE)
        "analyzed_news_list": [
            # Her haber: {
            #   "title": str,
            #   "source": str,
            #   "date": str,
            #   "sentiment": str,  # "positive", "neutral", "negative"
            #   "sentiment_score": float,  # 0-100
            #   "url": str,
            #   "content_summary": str
            # }
        ]
    }
