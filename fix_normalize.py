# -*- coding: utf-8 -*-
"""
Düzeltilmiş normalize_tr fonksiyonu
"""

def normalize_tr_fixed(text: str) -> str:
    """Türkçe karakterleri Latin'e çevir"""
    if not text:
        return ""
    
    # Türkçe karakterleri değiştir
    replacements = [
        ('İ', 'I'), ('ı', 'i'),
        ('Ş', 'S'), ('ş', 's'),
        ('Ğ', 'G'), ('ğ', 'g'),
        ('Ü', 'U'), ('ü', 'u'),
        ('Ö', 'O'), ('ö', 'o'),
        ('Ç', 'C'), ('ç', 'c')
    ]
    
    for tr_char, latin_char in replacements:
        text = text.replace(tr_char, latin_char)
    
    return text.upper()


# Test
if __name__ == "__main__":
    test_str = "MKA GLOBAL TURİZM TAŞIMACILIK PETROL İNŞAAT SANAYİ VE TİCARET LİMİTED ŞİRKETİ"
    result = normalize_tr_fixed(test_str)
    
    print(f"Original : {test_str}")
    print(f"Normalized: {result}")
    
    # Beklenen: MKA GLOBAL TURIZM TASIMACILIK PETROL INSAAT SANAYI VE TICARET LIMITED SIRKETI
