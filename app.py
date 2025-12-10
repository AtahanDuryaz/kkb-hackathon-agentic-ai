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
    
    # Şirket İsmi
    company_name = st.text_input(
        "Şirket İsmi",
        placeholder="Örn: ABC Teknoloji A.Ş.",
        help="Raporun hangi şirket için oluşturulacağını belirtir."
    )

    # Şirket Sicil Numarası
    trade_registry_no = st.text_input(
        "Şirket Sicil Numarası",
        placeholder="Örn: 987654",
        help="Ticaret sicil kayıt numarası"
    )

    col1, col2 = st.columns(2)
    
    # Başlangıç ve Bitiş Tarihleri
    with col1:
        start_date = st.date_input("Başlangıç Tarihi", value=date(2024, 1, 1))
    
    with col2:
        end_date = st.date_input("Bitiş Tarihi", value=date.today())

    submitted = st.form_submit_button("🚀 Raporu Oluştur")

if submitted:
    if not company_name:
        st.error("Lütfen bir Şirket İsmi girin.")
    elif not trade_registry_no:
        st.error("Lütfen Şirket Sicil Numarası girin.")
    else:
        # FastAPI'ye göndermek için JSON yapısını oluşturma (nested format)
        payload = {
            "corporate_data": {
                "company_name": company_name,
                "trade_registry_no": trade_registry_no,
                "start_date": str(start_date),
                "end_date": str(end_date)
            },
            "evidence_config": {
                "news_sources": [],
                "sentiment_analysis": True,
                "include_partners": True
            }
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