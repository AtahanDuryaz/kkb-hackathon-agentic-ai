"""
Resmi Gazete Scraper - Yasaklama Kararları Veri Çekme ve İşleme
"""

__version__ = "1.0.0"
__author__ = "RG Scraper Team"

from .config import settings
from .utils import normalize_tr, clean_ocr
from .models import YasakKaydi, Ortak
from .db import (
    get_db, 
    create_tables, 
    init_db,
    save_yasak_kaydi,
    search_by_unvan,
    search_by_vergi_no,
    get_active_bans
)

__all__ = [
    # Config
    "settings",
    # Utils
    "normalize_tr", 
    "clean_ocr",
    # Models
    "YasakKaydi",
    "Ortak",
    # Database
    "get_db",
    "create_tables",
    "init_db",
    "save_yasak_kaydi",
    "search_by_unvan",
    "search_by_vergi_no",
    "get_active_bans"
]
