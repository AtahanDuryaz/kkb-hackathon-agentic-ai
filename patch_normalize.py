# -*- coding: utf-8 -*-
"""
Monkey patch for normalize_tr function
"""

import rg_scraper.utils as utils_module

def normalize_tr_fixed(text: str) -> str:
    """Türkçe karakterleri Latin'e çevir ve büyük harfe"""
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

# Monkey patch uygula
utils_module.normalize_tr = normalize_tr_fixed

print("✅ normalize_tr fonksiyonu düzeltildi!")
