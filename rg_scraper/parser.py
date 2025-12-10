"""
PDF Parser Modülü
Resmi Gazete PDF'lerini indirme, işleme ve OCR ile veri çıkarma

Özellikler:
- TLS/SSL uyumlu PDF indirme
- State machine ile sayfa tespiti
- EasyOCR ile Türkçe metin tanıma
- Computer vision ile tablo parsing
- Database model'lerine otomatik dönüşüm
"""

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.ssl_ import create_urllib3_context
import fitz  # PyMuPDF
import cv2
import numpy as np
import easyocr
from typing import Generator, Tuple, Optional, Dict, Any
from datetime import date, datetime
import time
import re
import logging

from .config import settings
from .utils import normalize_tr, clean_ocr, calculate_date_range, extract_number
from .models import YasakKaydi, Ortak

# Logging
logger = logging.getLogger(__name__)

# TLS/SSL Ciphers for Resmi Gazete compatibility
CIPHERS = "ECDHE+AESGCM:ECDHE+CHACHA20:ECDHE+AES256:!aNULL:!eNULL:!EXPORT:!DES:!MD5:!PSK:!RC4"

# Global OCR reader (singleton pattern)
_ocr_reader = None


# ============================================================
# NETWORK & TLS
# ============================================================

class TLSAdapter(HTTPAdapter):
    """
    Custom TLS Adapter for Resmi Gazete SSL compatibility
    
    Resmi Gazete sunucusu eski TLS ciphers kullanıyor,
    bu adapter uyumluluğu sağlar.
    """
    
    def init_poolmanager(self, *args, **kwargs):
        ctx = create_urllib3_context(ciphers=CIPHERS)
        kwargs["ssl_context"] = ctx
        return super().init_poolmanager(*args, **kwargs)


def get_pdf_url(date_str: str) -> str:
    """
    Resmi Gazete PDF URL'sini oluştur
    
    Args:
        date_str: YYYYMMDD formatında tarih (örn: "20251209")
        
    Returns:
        PDF URL
        
    Example:
        >>> get_pdf_url("20251209")
        'https://www.resmigazete.gov.tr/eskiler/2025/12/20251209.pdf'
    """
    if len(date_str) != 8:
        raise ValueError(f"Date string must be YYYYMMDD format, got: {date_str}")
    
    year = date_str[:4]
    month = date_str[4:6]
    return f"https://www.resmigazete.gov.tr/eskiler/{year}/{month}/{date_str}.pdf"


def download_pdf_to_memory(
    url: str,
    rate_limit: Optional[float] = None,
    timeout: int = 60
) -> Optional[bytes]:
    """
    PDF'yi hafızaya indir (TLS uyumlu)
    
    Args:
        url: PDF URL
        rate_limit: İstekler arası bekleme süresi (saniye)
        timeout: Timeout süresi (saniye)
        
    Returns:
        PDF bytes veya hata durumunda None
        
    Raises:
        requests.HTTPError: 4xx/5xx hatalarında
    """
    logger.info(f"⬇️  Downloading: {url}")
    
    # Rate limiting
    if rate_limit is None:
        rate_limit = settings.RATE_LIMIT
    
    if rate_limit > 0:
        time.sleep(rate_limit)
    
    # Session setup
    session = requests.Session()
    session.mount("https://", TLSAdapter())
    session.headers.update({"User-Agent": "Mozilla/5.0"})
    
    try:
        response = session.get(url, timeout=timeout, stream=True)
        response.raise_for_status()  # 4xx/5xx hatalarını fırlat
        logger.info(f"✅ Downloaded successfully ({len(response.content)} bytes)")
        return response.content
        
    except requests.HTTPError as e:
        logger.error(f"❌ HTTP Error {e.response.status_code}: {e}")
        raise
        
    except requests.RequestException as e:
        logger.error(f"❌ Request Error: {e}")
        return None


# ============================================================
# OCR INITIALIZATION
# ============================================================

def get_ocr_reader(use_gpu: Optional[bool] = None) -> easyocr.Reader:
    """
    EasyOCR reader'ı başlat (singleton pattern)
    
    OCR reader başlatmak yavaş olduğu için,
    sadece bir kez başlatılıp cache'lenir.
    
    Args:
        use_gpu: GPU kullan (None ise config'den alınır)
        
    Returns:
        EasyOCR Reader instance
    """
    global _ocr_reader
    
    if _ocr_reader is None:
        if use_gpu is None:
            use_gpu = settings.USE_GPU
        
        logger.info(f"🧠 Initializing OCR (GPU: {use_gpu})...")
        _ocr_reader = easyocr.Reader(['tr'], gpu=use_gpu)
        logger.info("✅ OCR ready")
    
    return _ocr_reader


# ============================================================
# COMPUTER VISION HELPERS
# ============================================================

def get_sorted_rows(img: np.ndarray) -> list:
    """
    Görüntüden tablo hücrelerini tespit et ve satırlara ayır
    
    Morphological operations kullanarak grid çizgilerini bulur
    ve hücreleri satır satır sıralar.
    
    Args:
        img: OpenCV image (BGR)
        
    Returns:
        List of rows, her row list of (x, y, w, h) tuples
    """
    # Gri tonlamaya çevir
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    
    # Binary threshold (Otsu)
    _, thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    
    # Morphological kernels
    h_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (50, 1))  # Horizontal lines
    v_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (1, 50))  # Vertical lines
    
    # Grid mask (horizontal + vertical)
    h_lines = cv2.morphologyEx(thresh, cv2.MORPH_OPEN, h_kernel, iterations=2)
    v_lines = cv2.morphologyEx(thresh, cv2.MORPH_OPEN, v_kernel, iterations=2)
    grid_mask = cv2.add(h_lines, v_lines)
    
    # Contours bul
    contours, _ = cv2.findContours(grid_mask, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)
    
    # Hücreleri bul
    cells = []
    for cnt in contours:
        x, y, w, h = cv2.boundingRect(cnt)
        # Filtrele: Çok küçük veya çok büyük olmayanlar
        if w > 30 and h > 20 and w < img.shape[1] - 50:
            cells.append((x, y, w, h))
    
    if not cells:
        return []
    
    # Y koordinatına göre sırala (yukarıdan aşağıya)
    cells.sort(key=lambda b: b[1])
    
    # Satırlara ayır (aynı Y seviyesinde olanlar aynı satır)
    rows = []
    current_row = [cells[0]]
    
    for i in range(1, len(cells)):
        # Y koordinatları yakınsa aynı satır
        if abs(cells[i][1] - current_row[-1][1]) < 20:
            current_row.append(cells[i])
        else:
            # Yeni satır başladı, önceki satırı kaydet
            current_row.sort(key=lambda b: b[0])  # X'e göre sırala (soldan sağa)
            rows.append(current_row)
            current_row = [cells[i]]
    
    # Son satırı kaydet
    current_row.sort(key=lambda b: b[0])
    rows.append(current_row)
    
    return rows


# ============================================================
# PDF PARSING (State Machine)
# ============================================================

def pdf_bytes_to_records(
    pdf_bytes: bytes,
    url: str,
    rg_date: date,
    use_gpu: Optional[bool] = None
) -> Generator[YasakKaydi, None, None]:
    """
    PDF'den yasaklama kayıtlarını çıkar (ana fonksiyon)
    
    State Machine Logic:
    1. "ÇEŞİTLİ İLÂNLAR" başlığını bekle
    2. "YASAKLAMA KARARI" veya "YASAKLANAN" içeren sayfaları işle
    3. Her sayfadan YasakKaydi modeli oluştur
    
    Args:
        pdf_bytes: PDF dosyası bytes
        url: PDF URL (kaynak tracking için)
        rg_date: Resmi Gazete yayın tarihi
        use_gpu: OCR için GPU kullan
        
    Yields:
        YasakKaydi model instances
    """
    # PDF aç
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    in_ads_section = False
    
    # OCR hazırla
    reader = get_ocr_reader(use_gpu)
    
    logger.info("🔍 Scanning PDF structure...")
    
    for page_num, page in enumerate(doc):
        # Sayfa metnini al
        text_raw = page.get_text("text")
        text_norm = normalize_tr(text_raw)
        
        # STATE 1: "ÇEŞİTLİ İLÂNLAR" başlığını bul
        if "CESITLI ILANLAR" in text_norm:
            in_ads_section = True
            logger.info(f"   -> 'ÇEŞİTLİ İLÂNLAR' found on Page {page_num + 1}")
        
        # Henüz ilgili bölüme gelmedik
        if not in_ads_section:
            continue
        
        # STATE 2: Yasaklama kararı sayfası mı kontrol et
        has_keyword = "YASAKLAMA KARARI" in text_norm or "YASAKLANAN" in text_norm
        
        if has_keyword:
            logger.info(f"   -> Processing Page {page_num + 1}...")
            
            # Sayfayı OpenCV image'e çevir
            pix = page.get_pixmap(matrix=fitz.Matrix(
                settings.PDF_RESOLUTION_SCALE,
                settings.PDF_RESOLUTION_SCALE
            ))
            img_array = np.frombuffer(pix.samples, dtype=np.uint8)
            img_array = img_array.reshape(pix.h, pix.w, pix.n)
            
            # Color conversion
            if pix.n == 3:
                img_cv = cv2.cvtColor(img_array, cv2.COLOR_RGB2BGR)
            elif pix.n == 4:
                img_cv = cv2.cvtColor(img_array, cv2.COLOR_RGBA2BGR)
            else:
                img_cv = img_array
            
            # OCR ile veri çıkar
            try:
                record = process_single_page(
                    img_cv,
                    page_num + 1,
                    reader,
                    url,
                    rg_date
                )
                
                if record:
                    yield record
                    
            except Exception as e:
                logger.error(f"⚠️  Error processing Page {page_num + 1}: {e}")
                continue


def process_single_page(
    img: np.ndarray,
    page_num: int,
    reader: easyocr.Reader,
    pdf_url: str,
    rg_date: date
) -> Optional[YasakKaydi]:
    """
    Tek bir sayfayı OCR ile işle ve YasakKaydi modeli oluştur
    
    Args:
        img: OpenCV image
        page_num: Sayfa numarası
        reader: EasyOCR Reader
        pdf_url: PDF URL
        rg_date: Resmi Gazete tarihi
        
    Returns:
        YasakKaydi instance veya None
    """
    # Tablo satırlarını tespit et
    rows = get_sorted_rows(img)
    if not rows:
        logger.warning(f"   No table rows found on page {page_num}")
        return None
    
    # Veri toplama yapısı
    data = {
        "Page": page_num,
        "Global_Info": {
            "Yasak_Kayit_No": None,
            "IKN": None,
            "Bakanlik": None,
            "Yasak_Suresi": None
        },
        "Idare": {
            "Unvan": None,
            "Adres": None
        },
        "Yasakli_Firma": {
            "Unvan": None,
            "Vergi_No": None,
            "TC_No": None,
            "Adres": None
        },
        "Ortaklar": []
    }
    
    current_section = "HEAD"  # Başlık bölümünden başla
    
    # Her satırı işle
    for row_cells in rows:
        row_texts = []
        
        # Her hücreyi OCR ile oku
        for (x, y, w, h) in row_cells:
            # ROI (Region of Interest) çıkar
            roi = img[y+2:y+h-2, x+2:x+w-2]
            
            # Padding ekle (OCR accuracy için)
            roi = cv2.copyMakeBorder(
                roi, 10, 10, 10, 10,
                cv2.BORDER_CONSTANT,
                value=[255, 255, 255]
            )
            
            # OCR
            result = reader.readtext(roi, detail=0)
            txt = clean_ocr(" ".join(result))
            
            if len(txt) > 1:
                row_texts.append(txt)
        
        if not row_texts:
            continue
        
        # Satırın tamamını birleştir
        full_row = " ".join(row_texts).upper()
        
        # Bölüm geçişlerini tespit et
        if "3.İHALEYİ" in full_row or "3.IHALEYI" in full_row:
            current_section = "IDARE"
            continue
        if "4.İHALELERE" in full_row:
            current_section = "YASAKLI"
            continue
        if "5.ORTAK" in full_row:
            current_section = "ORTAK"
            continue
        
        # Key-value parsing
        key, val = "", ""
        if len(row_texts) >= 2:
            key, val = row_texts[0], row_texts[1]
        elif len(row_texts) == 1 and ":" in row_texts[0]:
            parts = row_texts[0].split(":", 1)
            key, val = parts[0], parts[1]
        
        if not val:
            continue
        
        key_low = key.lower()
        val_clean = clean_ocr(val)
        
        # Veriyi ilgili alanlara yerleştir
        if "kayıt no" in key_low and "ihale" not in key_low:
            data["Global_Info"]["Yasak_Kayit_No"] = val_clean
        elif "ikn" in key_low:
            data["Global_Info"]["IKN"] = val_clean
        elif "bakanlık" in key_low or "bakanlik" in key_low:
            data["Global_Info"]["Bakanlik"] = val_clean
        elif "süre" in key_low or "sure" in key_low:
            data["Global_Info"]["Yasak_Suresi"] = val_clean
        
        elif current_section == "IDARE":
            if "adı" in key_low or "adi" in key_low:
                data["Idare"]["Unvan"] = val_clean
            elif "adresi" in key_low:
                data["Idare"]["Adres"] = val_clean
        
        elif current_section == "YASAKLI":
            if "adı" in key_low or "adi" in key_low:
                if data["Yasakli_Firma"]["Unvan"]:
                    data["Yasakli_Firma"]["Unvan"] += " | " + val_clean
                else:
                    data["Yasakli_Firma"]["Unvan"] = val_clean
            elif "vergi" in key_low:
                data["Yasakli_Firma"]["Vergi_No"] = val_clean
            elif "t.c" in key_low:
                data["Yasakli_Firma"]["TC_No"] = val_clean
            elif "adresi" in key_low:
                data["Yasakli_Firma"]["Adres"] = val_clean
        
        elif current_section == "ORTAK":
            if "adı" in key_low or "adi" in key_low:
                data["Ortaklar"].append({"Unvan": val_clean, "ID": None})
            elif ("vergi" in key_low or "t.c" in key_low):
                if data["Ortaklar"]:
                    data["Ortaklar"][-1]["ID"] = val_clean
    
    # YasakKaydi modeline dönüştür
    try:
        record = _convert_to_model(data, pdf_url, rg_date)
        return record
    except Exception as e:
        logger.error(f"   Error converting to model: {e}")
        return None


def _convert_to_model(data: Dict[str, Any], pdf_url: str, rg_date: date) -> Optional[YasakKaydi]:
    """
    OCR çıktısını YasakKaydi modeline dönüştür
    
    Args:
        data: OCR parsed data
        pdf_url: PDF URL
        rg_date: Resmi Gazete tarihi
        
    Returns:
        YasakKaydi instance veya None
    """
    # Firma ünvanı yoksa kayıt oluşturma
    firma_unvan = data["Yasakli_Firma"]["Unvan"]
    if not firma_unvan:
        return None
    
    # Tarih hesaplama
    yasak_suresi = data["Global_Info"]["Yasak_Suresi"]
    baslangic, bitis = calculate_date_range(yasak_suresi, rg_date)
    
    # YasakKaydi oluştur
    record = YasakKaydi(
        pdf_url=pdf_url,
        page_no=data["Page"],
        yasak_kayit_no=data["Global_Info"]["Yasak_Kayit_No"],
        ikn=data["Global_Info"]["IKN"],
        bakanlik=data["Global_Info"]["Bakanlik"],
        yasak_suresi=yasak_suresi,
        yasak_baslangic_tarihi=baslangic,
        yasak_bitis_tarihi=bitis,
        rg_tarihi=rg_date,
        idare_unvan=data["Idare"]["Unvan"],
        idare_adres=data["Idare"]["Adres"],
        yasakli_firma_unvan=firma_unvan,
        normalized_unvan=normalize_tr(firma_unvan),
        vergi_no=data["Yasakli_Firma"]["Vergi_No"],
        tc_no=data["Yasakli_Firma"]["TC_No"],
        firma_adres=data["Yasakli_Firma"]["Adres"],
        is_active=True  # Yeni kayıtlar aktif
    )
    
    # Ortakları ekle (relationship)
    for ortak_data in data["Ortaklar"]:
        if ortak_data["Unvan"]:
            ortak = Ortak(
                unvan=ortak_data["Unvan"],
                normalized_unvan=normalize_tr(ortak_data["Unvan"]),
                kimlik_no=ortak_data["ID"],
                kimlik_tipi="TC" if ortak_data["ID"] and len(ortak_data["ID"]) == 11 else "VERGI"
            )
            record.ortaklar.append(ortak)
    
    return record
