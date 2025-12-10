"""
Utility Fonksiyonlar ModÃ¼lÃ¼
Metin normalizasyonu, temizleme ve yardÄ±mcÄ± fonksiyonlar
"""

import re
from typing import Optional, Tuple, List
from datetime import date, datetime, timedelta
from dateutil.relativedelta import relativedelta


def normalize_tr(text: str) -> str:
    """
    TÃ¼rkÃ§e karakterleri normalize eder ve bÃ¼yÃ¼k harfe Ã§evirir
    
    AmaÃ§:
    - TÃ¼rkÃ§e karakterleri (Ä°, Ä±, ÅŸ, ÄŸ, Ã¼, Ã¶, Ã§) Latin harflerine dÃ¶nÃ¼ÅŸtÃ¼rÃ¼r
    - Metni bÃ¼yÃ¼k harfe Ã§evirir
    - String matching ve arama iÅŸlemlerini kolaylaÅŸtÄ±rÄ±r
    
    Args:
        text: Normalize edilecek metin
        
    Returns:
        Normalize edilmiÅŸ metin (bÃ¼yÃ¼k harf, Latin karakterler)
        
    Examples:
        >>> normalize_tr("Ä°stanbul Åirketi")
        'ISTANBUL SIRKETI'
        
        >>> normalize_tr("Ã‡eÅŸitli Ä°lanlar")
        'CESITLI ILANLAR'
        
        >>> normalize_tr("Yasaklama KararÄ±")
        'YASAKLAMA KARARI'
    """
    if not text:
        return ""
    
    # TÃ¼rkÃ§e -> Latin karakter mapping
    char_map = {
        'Ä°': 'I',
        'Ä±': 'i',
        'Å': 'S',
        'ÅŸ': 's',
        'Ä': 'G',
        'ÄŸ': 'g',
        'Ãœ': 'U',
        'Ã¼': 'u',
        'Ã–': 'O',
        'Ã¶': 'o',
        'Ã‡': 'C',
        'Ã§': 'c',
        'Ã‚': 'A',
        'Ã¢': 'a',
        'Ã': 'I',
        'Ã®': 'i',
        'Ã›': 'U',
        'Ã»': 'u'
    }
    
    # Ã–nce bÃ¼yÃ¼k harfe Ã§evir
    text = text.upper()
    
    # Sonra TÃ¼rkÃ§e karakterleri deÄŸiÅŸtir
    for tr_char, latin_char in char_map.items():
        text = text.replace(tr_char, latin_char)
    
    return text


def clean_ocr(text: str) -> str:
    """
    OCR Ã§Ä±ktÄ±sÄ±nÄ± temizler
    
    YapÄ±lan iÅŸlemler:
    - SatÄ±r sonlarÄ±nÄ± boÅŸluklara Ã§evirir
    - BaÅŸta ve sondaki gereksiz karakterleri kaldÄ±rÄ±r
    - Ã‡oklu boÅŸluklarÄ± tek boÅŸluÄŸa indirir
    - Ã–zel karakterleri temizler
    
    Args:
        text: Temizlenecek OCR metni
        
    Returns:
        TemizlenmiÅŸ metin
        
    Examples:
        >>> clean_ocr("  | Åirket AdÄ±:\\nABC A.Å.  ")
        'Åirket AdÄ±: ABC A.Å.'
        
        >>> clean_ocr("::Vergi No\\n123456789--")
        'Vergi No 123456789'
    """
    if not text:
        return ""
    
    # SatÄ±r sonlarÄ±nÄ± boÅŸluklara Ã§evir
    text = text.replace("\n", " ")
    text = text.replace("\r", " ")
    text = text.replace("\t", " ")
    
    # BaÅŸta ve sondaki gereksiz karakterleri temizle
    # | : ; - . karakterleri tablo kenarlarÄ±ndan gelebilir
    text = re.sub(r'^[|:;\-\.\s]+', '', text)
    text = re.sub(r'[|:;\-\.\s]+$', '', text)
    
    # Ã‡oklu boÅŸluklarÄ± tek boÅŸluÄŸa indir
    text = re.sub(r'\s+', ' ', text)
    
    # BaÅŸta ve sonda kalan boÅŸluklarÄ± temizle
    text = text.strip()
    
    return text


def extract_number(text: str) -> Optional[str]:
    """
    Metinden sayÄ± Ã§Ä±karÄ±r (vergi no, tc no, telefon vb.)
    
    Args:
        text: SayÄ± iÃ§eren metin
        
    Returns:
        Ã‡Ä±karÄ±lan sayÄ± string olarak veya None
        
    Examples:
        >>> extract_number("Vergi No: 1234567890")
        '1234567890'
        
        >>> extract_number("T.C. No: 12345678901")
        '12345678901'
    """
    if not text:
        return None
    
    # Sadece rakamlarÄ± al
    numbers = re.findall(r'\d+', text)
    
    if not numbers:
        return None
    
    # En uzun sayÄ± dizisini dÃ¶ndÃ¼r (genellikle doÄŸru olanÄ±dÄ±r)
    return max(numbers, key=len)


def clean_company_name(name: str) -> str:
    """
    Åirket adÄ±nÄ± temizler ve standardize eder
    
    Args:
        name: Åirket adÄ±
        
    Returns:
        TemizlenmiÅŸ ÅŸirket adÄ±
        
    Examples:
        >>> clean_company_name("  ABC TEKNOLOJÄ° A.Å.  ")
        'ABC TEKNOLOJÄ° A.Å.'
    """
    if not name:
        return ""
    
    # Temel temizlik
    name = clean_ocr(name)
    
    # Gereksiz karakterleri kaldÄ±r
    name = re.sub(r'[|:;]', '', name)
    
    # Ã‡oklu boÅŸluklarÄ± dÃ¼zelt
    name = re.sub(r'\s+', ' ', name)
    
    return name.strip()


def is_valid_tax_number(tax_no: str) -> bool:
    """
    Vergi numarasÄ± geÃ§erliliÄŸini kontrol eder
    
    Args:
        tax_no: Vergi numarasÄ±
        
    Returns:
        bool: GeÃ§erli mi?
        
    Examples:
        >>> is_valid_tax_number("1234567890")
        True
        
        >>> is_valid_tax_number("123")
        False
    """
    if not tax_no:
        return False
    
    # Sadece rakamlarÄ± al
    digits = re.sub(r'\D', '', tax_no)
    
    # TÃ¼rkiye'de vergi numarasÄ± 10 haneli
    return len(digits) == 10


def is_valid_tc_number(tc_no: str) -> bool:
    """
    T.C. kimlik numarasÄ± geÃ§erliliÄŸini kontrol eder
    
    Args:
        tc_no: T.C. kimlik numarasÄ±
        
    Returns:
        bool: GeÃ§erli mi?
        
    Examples:
        >>> is_valid_tc_number("12345678901")
        True
        
        >>> is_valid_tc_number("123")
        False
    """
    if not tc_no:
        return False
    
    # Sadece rakamlarÄ± al
    digits = re.sub(r'\D', '', tc_no)
    
    # T.C. kimlik numarasÄ± 11 haneli
    return len(digits) == 11


def format_date(date_str: str) -> Optional[str]:
    """
    Tarih string'ini YYYY-MM-DD formatÄ±na Ã§evirir
    
    Args:
        date_str: Tarih string (YYYYMMDD formatÄ±nda)
        
    Returns:
        YYYY-MM-DD formatÄ±nda tarih veya None
        
    Examples:
        >>> format_date("20251129")
        '2025-11-29'
    """
    if not date_str or len(date_str) != 8:
        return None
    
    try:
        year = date_str[:4]
        month = date_str[4:6]
        day = date_str[6:8]
        return f"{year}-{month}-{day}"
    except:
        return None


# ============================================================
# TARÄ°H HESAPLAMA FONKSÄ°YONLARI
# ============================================================

def get_date_range(start_date_str: str, end_date_str: str) -> List[str]:
    """
    BaÅŸlangÄ±Ã§ ve bitiÅŸ tarihleri arasÄ±ndaki tÃ¼m tarihleri dÃ¶ndÃ¼r
    
    Args:
        start_date_str: BaÅŸlangÄ±Ã§ tarihi (YYYYMMDD)
        end_date_str: BitiÅŸ tarihi (YYYYMMDD)
        
    Returns:
        YYYYMMDD formatÄ±nda tarih listesi
        
    Examples:
        >>> get_date_range("20251201", "20251203")
        ['20251201', '20251202', '20251203']
    """
    if len(start_date_str) != 8 or len(end_date_str) != 8:
        raise ValueError("Dates must be in YYYYMMDD format")
    
    # String'i date'e Ã§evir
    start = datetime.strptime(start_date_str, "%Y%m%d").date()
    end = datetime.strptime(end_date_str, "%Y%m%d").date()
    
    if start > end:
        raise ValueError("Start date must be before or equal to end date")
    
    # TÃ¼m tarihleri oluÅŸtur
    dates = []
    current = start
    
    while current <= end:
        dates.append(current.strftime("%Y%m%d"))
        current += timedelta(days=1)
    
    return dates


def calculate_date_range(
    yasak_suresi: Optional[str],
    yayin_tarihi: date
) -> Tuple[Optional[date], Optional[date]]:
    """
    Yasaklama sÃ¼resinden baÅŸlangÄ±Ã§ ve bitiÅŸ tarihlerini hesapla
    
    OCR Ã§Ä±ktÄ±sÄ±ndan gelen "1 YÄ±l", "6 Ay", "2 YIL" gibi metinlerden
    yasaklamanÄ±n baÅŸlangÄ±Ã§ ve bitiÅŸ tarihlerini hesaplar.
    
    Args:
        yasak_suresi: Yasaklama sÃ¼resi metni (Ã¶rn: "2 YÄ±l", "6 Ay")
        yayin_tarihi: Resmi Gazete yayÄ±n tarihi (baÅŸlangÄ±Ã§ olarak kabul edilir)
        
    Returns:
        (baslangic_tarihi, bitis_tarihi) tuple veya (None, None)
        
    Examples:
        >>> calculate_date_range("2 YÄ±l", date(2025, 1, 1))
        (date(2025, 1, 1), date(2027, 1, 1))
        
        >>> calculate_date_range("6 Ay", date(2025, 6, 15))
        (date(2025, 6, 15), date(2025, 12, 15))
        
        >>> calculate_date_range("1 yil", date(2024, 3, 10))
        (date(2024, 3, 10), date(2025, 3, 10))
    """
    if not yasak_suresi:
        # SÃ¼re bilgisi yoksa None dÃ¶ndÃ¼r
        return (None, None)
    
    # Normalize et
    yasak_suresi_normalized = normalize_tr(yasak_suresi).lower()
    
    # BaÅŸlangÄ±Ã§ tarihi = YayÄ±n tarihi
    baslangic = yayin_tarihi
    bitis = None
    
    # SayÄ±yÄ± bul
    numbers = re.findall(r'\d+', yasak_suresi_normalized)
    if not numbers:
        # SayÄ± bulunamadÄ±, varsayÄ±lan olarak None
        return (baslangic, None)
    
    duration = int(numbers[0])
    
    # YÄ±l mÄ±, ay mÄ±?
    if 'yil' in yasak_suresi_normalized or 'year' in yasak_suresi_normalized:
        # YÄ±l cinsinden
        bitis = baslangic + relativedelta(years=duration)
        
    elif 'ay' in yasak_suresi_normalized or 'month' in yasak_suresi_normalized:
        # Ay cinsinden
        bitis = baslangic + relativedelta(months=duration)
        
    elif 'gun' in yasak_suresi_normalized or 'day' in yasak_suresi_normalized:
        # GÃ¼n cinsinden
        bitis = baslangic + timedelta(days=duration)
        
    else:
        # Birim belirtilmemiÅŸ, varsayÄ±lan olarak yÄ±l kabul et
        bitis = baslangic + relativedelta(years=duration)
    
    return (baslangic, bitis)


def parse_rg_date(date_str: str) -> Optional[date]:
    """
    Resmi Gazete tarih string'ini date objesine Ã§evir
    
    Args:
        date_str: Tarih string (YYYYMMDD veya YYYY-MM-DD)
        
    Returns:
        date objesi veya None
        
    Examples:
        >>> parse_rg_date("20251209")
        date(2025, 12, 9)
        
        >>> parse_rg_date("2025-12-09")
        date(2025, 12, 9)
    """
    if not date_str:
        return None
    
    # Ã‡izgileri kaldÄ±r
    date_str = date_str.replace("-", "").replace("/", "")
    
    if len(date_str) != 8:
        return None
    
    try:
        return datetime.strptime(date_str, "%Y%m%d").date()
    except ValueError:
        return None
    """
    TÃ¼rkÃ§e karakterleri normalize eder ve bÃ¼yÃ¼k harfe Ã§evirir
    
    AmaÃ§:
    - TÃ¼rkÃ§e karakterleri (Ä°, Ä±, ÅŸ, ÄŸ, Ã¼, Ã¶, Ã§) Latin harflerine dÃ¶nÃ¼ÅŸtÃ¼rÃ¼r
    - Metni bÃ¼yÃ¼k harfe Ã§evirir
    - String matching ve arama iÅŸlemlerini kolaylaÅŸtÄ±rÄ±r
    
    Args:
        text: Normalize edilecek metin
        
    Returns:
        Normalize edilmiÅŸ metin (bÃ¼yÃ¼k harf, Latin karakterler)
        
    Examples:
        >>> normalize_tr("Ä°stanbul Åirketi")
        'ISTANBUL SIRKETI'
        
        >>> normalize_tr("Ã‡eÅŸitli Ä°lanlar")
        'CESITLI ILANLAR'
        
        >>> normalize_tr("Yasaklama KararÄ±")
        'YASAKLAMA KARARI'
    """
    if not text:
        return ""
    
    # TÃ¼rkÃ§e -> Latin karakter mapping
    char_map = {
        'Ä°': 'I',
        'Ä±': 'i',
        'Å': 'S',
        'ÅŸ': 's',
        'Ä': 'G',
        'ÄŸ': 'g',
        'Ãœ': 'U',
        'Ã¼': 'u',
        'Ã–': 'O',
        'Ã¶': 'o',
        'Ã‡': 'C',
        'Ã§': 'c',
        'Ã‚': 'A',
        'Ã¢': 'a',
        'Ã': 'I',
        'Ã®': 'i',
        'Ã›': 'U',
        'Ã»': 'u'
    }
    
    # Ã–nce bÃ¼yÃ¼k harfe Ã§evir
    text = text.upper()
    
    # Sonra TÃ¼rkÃ§e karakterleri deÄŸiÅŸtir
    for tr_char, latin_char in char_map.items():
        text = text.replace(tr_char, latin_char)
    
    return text


def clean_ocr(text: str) -> str:
    """
    OCR Ã§Ä±ktÄ±sÄ±nÄ± temizler
    
    YapÄ±lan iÅŸlemler:
    - SatÄ±r sonlarÄ±nÄ± boÅŸluklara Ã§evirir
    - BaÅŸta ve sondaki gereksiz karakterleri kaldÄ±rÄ±r
    - Ã‡oklu boÅŸluklarÄ± tek boÅŸluÄŸa indirir
    - Ã–zel karakterleri temizler
    
    Args:
        text: Temizlenecek OCR metni
        
    Returns:
        TemizlenmiÅŸ metin
        
    Examples:
        >>> clean_ocr("  | Åirket AdÄ±:\\nABC A.Å.  ")
        'Åirket AdÄ±: ABC A.Å.'
        
        >>> clean_ocr("::Vergi No\\n123456789--")
        'Vergi No 123456789'
    """
    if not text:
        return ""
    
    # SatÄ±r sonlarÄ±nÄ± boÅŸluklara Ã§evir
    text = text.replace("\n", " ")
    text = text.replace("\r", " ")
    text = text.replace("\t", " ")
    
    # BaÅŸta ve sondaki gereksiz karakterleri temizle
    # | : ; - . karakterleri tablo kenarlarÄ±ndan gelebilir
    text = re.sub(r'^[|:;\-\.\s]+', '', text)
    text = re.sub(r'[|:;\-\.\s]+$', '', text)
    
    # Ã‡oklu boÅŸluklarÄ± tek boÅŸluÄŸa indir
    text = re.sub(r'\s+', ' ', text)
    
    # BaÅŸta ve sonda kalan boÅŸluklarÄ± temizle
    text = text.strip()
    
    return text


def extract_number(text: str) -> Optional[str]:
    """
    Metinden sayÄ± Ã§Ä±karÄ±r (vergi no, tc no, telefon vb.)
    
    Args:
        text: SayÄ± iÃ§eren metin
        
    Returns:
        Ã‡Ä±karÄ±lan sayÄ± string olarak veya None
        
    Examples:
        >>> extract_number("Vergi No: 1234567890")
        '1234567890'
        
        >>> extract_number("T.C. No: 12345678901")
        '12345678901'
    """
    if not text:
        return None
    
    # Sadece rakamlarÄ± al
    numbers = re.findall(r'\d+', text)
    
    if not numbers:
        return None
    
    # En uzun sayÄ± dizisini dÃ¶ndÃ¼r (genellikle doÄŸru olanÄ±dÄ±r)
    return max(numbers, key=len)


def clean_company_name(name: str) -> str:
    """
    Åirket adÄ±nÄ± temizler ve standardize eder
    
    Args:
        name: Åirket adÄ±
        
    Returns:
        TemizlenmiÅŸ ÅŸirket adÄ±
        
    Examples:
        >>> clean_company_name("  ABC TEKNOLOJÄ° A.Å.  ")
        'ABC TEKNOLOJÄ° A.Å.'
    """
    if not name:
        return ""
    
    # Temel temizlik
    name = clean_ocr(name)
    
    # Gereksiz karakterleri kaldÄ±r
    name = re.sub(r'[|:;]', '', name)
    
    # Ã‡oklu boÅŸluklarÄ± dÃ¼zelt
    name = re.sub(r'\s+', ' ', name)
    
    return name.strip()


def is_valid_tax_number(tax_no: str) -> bool:
    """
    Vergi numarasÄ± geÃ§erliliÄŸini kontrol eder
    
    Args:
        tax_no: Vergi numarasÄ±
        
    Returns:
        bool: GeÃ§erli mi?
        
    Examples:
        >>> is_valid_tax_number("1234567890")
        True
        
        >>> is_valid_tax_number("123")
        False
    """
    if not tax_no:
        return False
    
    # Sadece rakamlarÄ± al
    digits = re.sub(r'\D', '', tax_no)
    
    # TÃ¼rkiye'de vergi numarasÄ± 10 haneli
    return len(digits) == 10


def is_valid_tc_number(tc_no: str) -> bool:
    """
    T.C. kimlik numarasÄ± geÃ§erliliÄŸini kontrol eder
    
    Args:
        tc_no: T.C. kimlik numarasÄ±
        
    Returns:
        bool: GeÃ§erli mi?
        
    Examples:
        >>> is_valid_tc_number("12345678901")
        True
        
        >>> is_valid_tc_number("123")
        False
    """
    if not tc_no:
        return False
    
    # Sadece rakamlarÄ± al
    digits = re.sub(r'\D', '', tc_no)
    
    # T.C. kimlik numarasÄ± 11 haneli
    return len(digits) == 11


def format_date(date_str: str) -> Optional[str]:
    """
    Tarih string'ini YYYY-MM-DD formatÄ±na Ã§evirir
    
    Args:
        date_str: Tarih string (YYYYMMDD formatÄ±nda)
        
    Returns:
        YYYY-MM-DD formatÄ±nda tarih veya None
        
    Examples:
        >>> format_date("20251129")
        '2025-11-29'
    """
    if not date_str or len(date_str) != 8:
        return None
    
    try:
        year = date_str[:4]
        month = date_str[4:6]
        day = date_str[6:8]
        return f"{year}-{month}-{day}"
    except:
        return None

