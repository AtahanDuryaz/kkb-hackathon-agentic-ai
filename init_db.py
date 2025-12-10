"""
Veritabanı tablolarını oluştur
SQLAlchemy modellerinden tabloları oluşturur
"""

import sys
from pathlib import Path

# Proje root'unu sys.path'e ekle
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from rg_scraper.db import engine
from rg_scraper.models import Base

def init_database():
    """
    Veritabanı tablolarını oluştur
    """
    print("🔧 Veritabanı tabloları oluşturuluyor...")
    
    # Tüm tabloları oluştur
    Base.metadata.create_all(bind=engine)
    
    print("✅ Veritabanı tabloları başarıyla oluşturuldu!")
    print("\nOluşturulan tablolar:")
    for table in Base.metadata.sorted_tables:
        print(f"  - {table.name}")

if __name__ == "__main__":
    init_database()
