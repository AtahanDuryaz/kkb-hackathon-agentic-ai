# data_sources/__init__.py
"""
VERİ KAYNAKLARI PAKETI
Şirket raporları için modüler veri çekme fonksiyonları
"""

from .corporate import get_corporate_data
from .dashboard import get_dashboard_data
from .evidence import get_evidence_data, KEYWORD_POOL
from .sentiment import get_sentiment_data

__all__ = [
    'get_corporate_data',
    'get_dashboard_data',
    'get_evidence_data',
    'get_sentiment_data',
    'KEYWORD_POOL',
]
