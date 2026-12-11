# app.py
import streamlit as st
import requests
from datetime import date
from data_sources import (
    get_corporate_data, 
    get_dashboard_data, 
    get_evidence_data, 
    get_sentiment_data
)

# 4. BACKEND MİKROSERVİS ADRESİ
# FastAPI servisi nerede çalışıyorsa (IP ve Port) buraya yazılmalıdır.
API_URL = "http://127.0.0.1:8000/generate_report"

st.set_page_config(
    page_title="Modüler Şirket Raporu", 
    layout="wide",
    menu_items={'About': 'Bu arayüz Streamlit ve FastAPI ile oluşturulmuştur.'}
)

st.title("📄 Modüler Şirket Raporu Oluşturucu")
st.markdown("Gerekli parametreleri girerek raporu oluşturun. İstek, ayrı bir **Python (FastAPI) mikroservisine** gönderilecektir.")

# 5. KULLANICIDAN ALINACAK PARAMETRELERİN TANIMLANDIĞI YER
# Streamlit bileşenlerini kullanarak kullanıcı girdilerini alıyoruz.

with st.form("report_form"):
    st.subheader("Rapor Parametreleri")
    
    # ========================================================================
    # BÖLÜM 1: TEMEL PARAMETRELER
    # ========================================================================
    st.markdown("### 1️⃣ Temel Parametreler")
    
    # Parametre 1: Şirket ID'si (company_id)
    company_id = st.text_input(
        "Şirket ID'si",
        placeholder="Örn: KKB_001",
        help="Raporun hangi şirket için oluşturulacağını belirtir."
    )

    col1, col2 = st.columns(2)
    
    # Parametre 2 & 3: Başlangıç ve Bitiş Tarihleri (start_date, end_date)
    with col1:
        start_date = st.date_input("Başlangıç Tarihi", value=date(2024, 1, 1))
    
    with col2:
        end_date = st.date_input("Bitiş Tarihi", value=date.today())
    
    # ========================================================================
    # BÖLÜM 2: KURUMSAL BİLGİLER (corporate_data)
    # ========================================================================
    st.markdown("### 2️⃣ Kurumsal Bilgiler")
    st.markdown("*Şirket hakkında temel bilgileri giriniz:*")
    
    col_corp1, col_corp2 = st.columns(2)
    
    with col_corp1:
        tax_id = st.text_input(
            "Vergi Kimlik Numarası",
            placeholder="Örn: 1234567890",
            help="Şirketin vergi kimlik numarası"
        )
        
        current_capital = st.text_input(
            "Şirket Sermayesi",
            placeholder="Örn: 1.000.000 TL",
            help="Mevcut şirket sermayesi"
        )
    
    with col_corp2:
        trade_registry_no = st.text_input(
            "Ticaret Sicili Numarası",
            placeholder="Örn: 987654",
            help="Ticaret sicil kayıt numarası"
        )
        
        address = st.text_area(
            "Şirket Adresi",
            placeholder="Örn: Maslak Mah. Büyükdere Cad. No:1 Sarıyer/İstanbul",
            height=70,
            help="Şirketin tam adresi"
        )
    
    # ========================================================================
    # BÖLÜM 3: HABER TARAMA PARAMETRELERİ
    # ========================================================================
    st.markdown("### 3️⃣ Haber Tarama Parametreleri")
    
    col_news1, col_news2 = st.columns(2)
    
    with col_news1:
        news_start_year = st.number_input(
            "Haber Tarama Başlangıç Yılı",
            min_value=2000,
            max_value=2025,
            value=2017,
            help="Hangi yıldan itibaren haber taranacak?"
        )
    
    with col_news2:
        news_end_year = st.number_input(
            "Haber Tarama Bitiş Yılı",
            min_value=2000,
            max_value=2025,
            value=2025,
            help="Hangi yıla kadar haber taranacak?"
        )

    submitted = st.form_submit_button("🚀 Raporu Oluştur")

if submitted:
    if not company_id:
        st.error("Lütfen bir Şirket ID'si girin.")
    else:
        # Kurumsal veri yapısını oluştur (yöneticiler ve ortaklar agent tarafından bulunacak)
        corporate_data = {
            "tax_id": tax_id if tax_id else None,
            "trade_registry_no": trade_registry_no if trade_registry_no else None,
            "current_capital": current_capital if current_capital else None,
            "address": address if address else None,
            "managers": [],  # Agent tarafından bulunacak
            "shareholders": []  # Agent tarafından bulunacak
        }
        
        # Haber tarama parametreleri (Anahtar kelimeler evidence.py'de tanımlı)
        evidence_config = {
            "start_year": int(news_start_year),
            "end_year": int(news_end_year)
        }
        
        # FastAPI'ye göndermek için JSON yapısını oluşturma
        payload = {
            "company_id": company_id,
            "start_date": str(start_date),
            "end_date": str(end_date),
            "corporate_data": corporate_data,
            "evidence_config": evidence_config
        }
        
        st.info(f"İstek gönderiliyor: {API_URL}")

        try:
            # 7. MİKROSERVİS (BACKEND) ÇAĞRISI
            response = requests.post(API_URL, json=payload, timeout=120) # 120 saniye timeout
            
            if response.status_code == 200:
                report_data = response.json()
                st.balloons()
                st.success("✅ Rapor başarıyla oluşturuldu! (Veri Backend'den Geldi)")
                
                # Rapor sonuçlarını görselleştirme
                st.subheader(f"Rapor Sonuçları: {report_data.get('company_name', 'Bilinmiyor')}")
                st.markdown(f"**Tip:** `{report_data.get('report_type_generated')}` | **Periyot:** `{report_data.get('report_period')}`")
                st.markdown(f"***Özet:*** *{report_data.get('summary')}*")
                
                # Metrikleri gösterme
                metrics = report_data.get('metrics', {})
                if metrics:
                    st.markdown("---")
                    col_m1, col_m2, col_m3 = st.columns(3)
                    # Sayı formatını TR usulüne göre (virgül yerine nokta, ondalık için virgül) düzenledik
                    col_m1.metric("Ciro (Revenue)", f"{metrics.get('revenue', 0):,.2f} TL".replace(",", "X").replace(".", ",").replace("X", "."))
                    col_m2.metric("Net Kâr (Net Profit)", f"{metrics.get('net_profit', 0):,.2f} TL".replace(",", "X").replace(".", ",").replace("X", "."))
                    col_m3.metric("Çalışan Sayısı", f"{metrics.get('employee_count', 0)}")
                
                st.markdown("---")
                with st.expander("Backend'den Gelen Ham JSON Verisini Göster"):
                    st.json(report_data)
                
            else:
                st.error(f"❌ Backend servisten hata alındı! Durum Kodu: {response.status_code}")
                st.code(response.text)

        except requests.exceptions.ConnectionError:
            st.error(f"❌ **Bağlantı Hatası!** Backend servisine ({API_URL}) bağlanılamadı. Lütfen `report_service.py`'nin çalışır durumda olduğundan emin olun.")
        except Exception as e:
            st.error(f"❌ Beklenmedik bir hata oluştu: {e}")

# ÇALIŞTIRMA KOMUTU (Terminalde):
# streamlit run app.py