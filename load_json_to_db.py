"""
JSON dosyalarındaki yasak kayıtlarını veritabanına yükle
"""

import sys
import json
from pathlib import Path
from datetime import datetime, date

# Proje root'unu sys.path'e ekle
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from rg_scraper.db import get_db, upsert_yasak_kaydi
from rg_scraper.models import YasakKaydi, Ortak

# Monkey patch normalize_tr fonksiyonunu düzelt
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

import rg_scraper.utils as utils_module
utils_module.normalize_tr = normalize_tr_fixed
normalize_tr = normalize_tr_fixed

def parse_date(date_str):
    """Tarih string'ini date objesine çevir"""
    if not date_str:
        return None
    try:
        return datetime.strptime(date_str, "%Y-%m-%d").date()
    except:
        return None

def load_json_to_db(json_file_path: str, rg_date: str = "2024-11-28"):
    """
    JSON dosyasındaki kayıtları veritabanına yükle
    
    Args:
        json_file_path: JSON dosya yolu
        rg_date: Resmi Gazete tarihi (YYYY-MM-DD)
    """
    print(f"\n📂 Dosya yükleniyor: {json_file_path}")
    
    # JSON dosyasını oku
    with open(json_file_path, 'r', encoding='utf-8') as f:
        records = json.load(f)
    
    print(f"   Toplam {len(records)} kayıt bulundu")
    
    # RG tarihini parse et
    rg_tarihi = parse_date(rg_date)
    
    # Veritabanına ekle
    success_count = 0
    skip_count = 0
    
    with get_db() as db:
        for idx, record in enumerate(records, 1):
            try:
                # Gerekli alanları kontrol et
                firma_unvan = record.get("Yasakli_Firma", {}).get("Unvan")
                if not firma_unvan:
                    skip_count += 1
                    continue
                
                # Yasak süresi parse et
                yasak_suresi = record.get("Global_Info", {}).get("Yasak_Suresi")
                if yasak_suresi:
                    yasak_suresi = yasak_suresi.replace("/", "").strip()
                
                # YasakKaydi objesi oluştur
                yasak = YasakKaydi(
                    pdf_url=f"https://www.resmigazete.gov.tr/eskiler/{rg_date.replace('-', '/')}/rg_{rg_date}.pdf",
                    page_no=record.get("Page", 0),
                    yasak_kayit_no=record.get("Global_Info", {}).get("Yasak_Kayit_No"),
                    ikn=record.get("Global_Info", {}).get("IKN"),
                    bakanlik=record.get("Global_Info", {}).get("Bakanlik"),
                    yasak_suresi=yasak_suresi,
                    rg_tarihi=rg_tarihi,
                    idare_unvan=record.get("Idare", {}).get("Unvan"),
                    idare_adres=record.get("Idare", {}).get("Adres"),
                    yasakli_firma_unvan=firma_unvan,
                    normalized_unvan=normalize_tr(firma_unvan),  # Normalize ekle!
                    vergi_no=record.get("Yasakli_Firma", {}).get("Vergi_No"),
                    tc_no=record.get("Yasakli_Firma", {}).get("TC_No"),
                    firma_adres=record.get("Yasakli_Firma", {}).get("Adres"),
                    is_active=True
                )
                
                # Ortakları ekle
                ortaklar = record.get("Ortaklar", [])
                if ortaklar:
                    yasak.ortaklar = [
                        Ortak(
                            unvan=ortak.get("Unvan"),
                            kimlik_no=ortak.get("ID")
                        )
                        for ortak in ortaklar
                    ]
                
                # Veritabanına ekle
                upsert_yasak_kaydi(db, yasak, commit=False)
                success_count += 1
                
                if idx % 10 == 0:
                    print(f"   İşlenen: {idx}/{len(records)}")
                
            except Exception as e:
                print(f"   ❌ Hata (kayıt {idx}): {e}")
                skip_count += 1
                continue
        
        # Toplu commit
        db.commit()
    
    print(f"\n✅ Tamamlandı!")
    print(f"   Başarılı: {success_count}")
    print(f"   Atlanan: {skip_count}")
    print(f"   Toplam: {len(records)}")
    
    return success_count

def main():
    """Ana fonksiyon"""
    print("=" * 70)
    print("JSON YASAK KAYITLARI YÜKLEME")
    print("=" * 70)
    
    # JSON dosyalarını yükle
    total_loaded = 0
    
    # yasak_20251128.json
    json1 = Path(__file__).parent / "yasak_20251128.json"
    if json1.exists():
        count1 = load_json_to_db(str(json1), "2024-11-28")
        total_loaded += count1
    else:
        print(f"⚠️  Dosya bulunamadı: {json1}")
    
    # yasak_20251129.json
    json2 = Path(__file__).parent / "yasak_20251129.json"
    if json2.exists():
        count2 = load_json_to_db(str(json2), "2024-11-29")
        total_loaded += count2
    else:
        print(f"⚠️  Dosya bulunamadı: {json2}")
    
    print("\n" + "=" * 70)
    print(f"✅ TOPLAM {total_loaded} YASAK KAYDI YÜKLENDİ!")
    print("=" * 70)
    
    # Veritabanı istatistikleri
    with get_db() as db:
        from rg_scraper.models import YasakKaydi
        total_records = db.query(YasakKaydi).count()
        active_records = db.query(YasakKaydi).filter(YasakKaydi.is_active == True).count()
        
        print(f"\n📊 Veritabanı İstatistikleri:")
        print(f"   Toplam Kayıt: {total_records}")
        print(f"   Aktif Yasak: {active_records}")

if __name__ == "__main__":
    main()
