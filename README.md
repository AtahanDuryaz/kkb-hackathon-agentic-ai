# KKB Agentic AI — Firma Risk Analizi

KKB Hackathon · 385 takım arasından 17.

Bir firma unvanı ve tarih verildiğinde, açık kaynaklardan veri toplayıp yapay zekâ destekli bir risk raporu üreten sistem.

## Problem

Bir firmayla ticari ilişkiye girmeden önce o firmanın yasaklılık, konkordato ve itibar durumunu kontrol etmek gerekiyor. Bu bilgi dağınık: Resmî Gazete yasaklılar listesinde, ilan.gov.tr duyurularında, TOBB sicil kaydında ve haberlerde. Hepsi ayrı formatta, bir kısmı taranmış PDF.

## Nasıl çalışıyor

Dört aşamalı bir hat var.

**1 — Veri toplama.** Dört canlı kaynak taranıyor: Resmî Gazete yasaklılar listesi, ilan.gov.tr konkordato ve iflas duyuruları, iki yıllık haber taraması ve TOBB sicil kaydı.

**2 — OCR hattı.** Taranmış PDF'ler için hibrit bir yol izleniyor: önce PDF'in kendi metin katmanı deneniyor, başarısız olursa EasyOCR ve OpenCV devreye giriyor. OCR gürültüsüne dayanmak için RapidFuzz ile yaklaşık %85 eşikli bulanık eşleştirme yapılıyor.

**3 — Rapor üretimi.** Çok ajanlı bir akış, toplanan kanıtları değerlendirip gerekçeli bir risk raporu yazıyor.

**4 — Arayüz.** Streamlit tabanlı panel sonucu sunuyor.

## Arayüz ve entegrasyon

Hat uçtan uca 30-60 saniye sürüyor, bu yüzden arayüzün asıl işi kullanıcıyı bekletirken bilgilendirmek.

Giriş panelinde firma unvanı ve tarih alınıyor; analiz başladığında alanlar devre dışı bırakılıyor, çift tetikleme engelleniyor. İşlem boyunca canlı durum akışı gösteriliyor: kaynaklar taranıyor, PDF verileri işleniyor, rapor yazılıyor.

Sonuç panosunda üç metrik var: güven skoru (renk kodlu), incelenen kaynak sayısı ve yasaklılık durumu. Altında Markdown rapor render ediliyor, kullanılan kaynaklar açılır menülerde kanıt metinleriyle birlikte duruyor.

Arayüz ile arka uç arasındaki sözleşme tek bir fonksiyon: `run_analysis(company, date)` çağrılıyor ve sabit şemalı bir JSON dönüyor — rapor metni, metrikler ve kanıt listesi.

## Teknolojiler

Python 3.10+ · Streamlit · CrewAI · EasyOCR · OpenCV · RapidFuzz · Pydantic · SQLite

## Repo içeriği

`app.py` — arayüz ve entegrasyon katmanı
`tool_banned_check.py` — PDF işleme ve OCR ile yasaklılık kontrolü
`data_sources/` — kaynak tanımları
`yasak_*.json` — tarih damgalı yasaklılık anlık görüntüleri
`docs/` — ürün gereksinim dokümanları

## Not

48 saatlik bir hackathon koşusunda yazıldı. Üretim kalitesinde bir kod tabanı değil, çalışan bir prototip.
