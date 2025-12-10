"""
Konfigürasyon Modülü
.env dosyasından ayarları okur ve uygulama genelinde kullanılabilir hale getirir
"""

import os
from typing import Optional
from dotenv import load_dotenv

# .env dosyasını yükle
load_dotenv()


class Settings:
    """
    Uygulama ayarları
    Environment variables'dan değerleri okur
    """
    
    # ============================================================
    # VERITABANI
    # ============================================================
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL", 
        "sqlite:///./yasaklar.db"
    )
    
    # ============================================================
    # SCRAPER
    # ============================================================
    RATE_LIMIT: float = float(os.getenv("RATE_LIMIT", "1.5"))
    USE_GPU: bool = os.getenv("USE_GPU", "True").lower() in ("true", "1", "yes")
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO").upper()
    
    # ============================================================
    # OCR
    # ============================================================
    OCR_LANGUAGE: str = os.getenv("OCR_LANGUAGE", "tr")
    OCR_CONFIDENCE_THRESHOLD: float = float(
        os.getenv("OCR_CONFIDENCE_THRESHOLD", "0.5")
    )
    
    # ============================================================
    # PDF İŞLEME
    # ============================================================
    PDF_RESOLUTION_SCALE: float = float(
        os.getenv("PDF_RESOLUTION_SCALE", "2.5")
    )
    DOWNLOAD_TIMEOUT: int = int(os.getenv("DOWNLOAD_TIMEOUT", "60"))
    PROCESSING_TIMEOUT: int = int(os.getenv("PROCESSING_TIMEOUT", "300"))
    
    # ============================================================
    # RESMİ GAZETE
    # ============================================================
    RG_BASE_URL: str = "https://www.resmigazete.gov.tr/eskiler"
    
    def __repr__(self):
        return (
            f"Settings(\n"
            f"  DATABASE_URL={self.DATABASE_URL},\n"
            f"  RATE_LIMIT={self.RATE_LIMIT},\n"
            f"  USE_GPU={self.USE_GPU},\n"
            f"  LOG_LEVEL={self.LOG_LEVEL}\n"
            f")"
        )
    
    def validate(self) -> bool:
        """
        Ayarları doğrula
        
        Returns:
            bool: Ayarlar geçerli mi?
        """
        errors = []
        
        if self.RATE_LIMIT < 0:
            errors.append("RATE_LIMIT negatif olamaz")
        
        if self.PDF_RESOLUTION_SCALE < 1.0 or self.PDF_RESOLUTION_SCALE > 5.0:
            errors.append("PDF_RESOLUTION_SCALE 1.0 ile 5.0 arasında olmalı")
        
        if self.DOWNLOAD_TIMEOUT < 10:
            errors.append("DOWNLOAD_TIMEOUT en az 10 saniye olmalı")
        
        if errors:
            print("❌ Konfigürasyon hataları:")
            for error in errors:
                print(f"   - {error}")
            return False
        
        return True


# Global settings instance
settings = Settings()


# Startup validation
if __name__ == "__main__":
    print("🔧 Konfigürasyon Bilgileri:")
    print(settings)
    print()
    
    if settings.validate():
        print("✅ Konfigürasyon geçerli!")
    else:
        print("❌ Konfigürasyon hatası!")
