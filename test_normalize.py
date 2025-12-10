"""Test normalize_tr fonksiyonu"""
from rg_scraper.utils import normalize_tr

test_str = "MKA GLOBAL TURİZM TAŞIMACILIK PETROL İNŞAAT SANAYİ VE TİCARET LİMİTED ŞİRKETİ"
result = normalize_tr(test_str)

print(f"Original : {test_str}")
print(f"Normalized: {result}")
print(f"Length: {len(result)}")
