import streamlit as st
import pandas as pd
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import plotly.express as px
import time
import sys
import os

# --- SAYFA AYARLARI ---
st.set_page_config(page_title="BDDK Analiz", layout="wide")

# --- CSS STİL ---
st.markdown("""
<style>
    .stApp { background-color: #FFFFFF; }
    [data-testid="stSidebar"] { background-color: #FCB131; }
    [data-testid="stSidebar"] * { color: #000000 !important; font-weight: bold; }
    div.stButton > button { background-color: #FCB131; color: black; font-weight: bold; border: 2px solid black; }
</style>
""", unsafe_allow_html=True)

# --- CONFIG ---
AY_LISTESI = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım",
              "Aralık"]
TARAF_SECENEKLERI = ["Sektör", "Mevduat-Kamu", "Mevduat-Yerli Özel", "Mevduat-Yabancı", "Katılım"]
VERI_KONFIGURASYONU = {
    "📌 TOPLAM AKTİFLER": {"tab": "#tabloListesiItem-1", "row_text": "TOPLAM AKTİFLER", "col_attr": "grdRapor_Toplam"},
    "📌 TOPLAM ÖZKAYNAKLAR": {"tab": "#tabloListesiItem-1", "row_text": "TOPLAM ÖZKAYNAKLAR",
                             "col_attr": "grdRapor_Toplam"},
    "⚠️ Takipteki Alacaklar": {"tab": "#tabloListesiItem-1", "row_text": "Takipteki Alacaklar",
                               "col_attr": "grdRapor_Toplam"},
    "💰 DÖNEM NET KARI/ZARARI": {"tab": "#tabloListesiItem-2", "row_text": "DÖNEM NET KARI (ZARARI) (51-52)",
                                "col_attr": "grdRapor_Toplam"},
    "📊 Sermaye Yeterliliği Rasyosu": {"tab": "#tabloListesiItem-7", "row_text": "Sermaye Yeterliliği Standart Rasyosu",
                                      "col_attr": "grdRapor_Toplam"},
    "🏦 Toplam Krediler": {"tab": "#tabloListesiItem-3", "row_text": "Toplam Krediler", "col_attr": "grdRapor_Toplam"},
    "🏠 Tüketici Kredileri": {"tab": "#tabloListesiItem-4", "row_text": "Tüketici Kredileri (2+3+4)",
                             "col_attr": "grdRapor_Toplam"},
    "💳 Bireysel Kredi Kartları": {"tab": "#tabloListesiItem-4", "row_text": "Bireysel Kredi Kartları (10+11)",
                                  "col_attr": "grdRapor_Toplam"},
    "🏭 KOBİ Kredileri": {"tab": "#tabloListesiItem-6", "row_text": "Toplam KOBİ Kredileri (2+3+4)",
                         "col_attr": "grdRapor_NakdiKrediToplam"},
}


def get_driver():
    """Streamlit Cloud İçin Çökmez Driver Ayarları"""
    chrome_options = Options()

    # --- KRİTİK ÇÖKME ÖNLEYİCİLER ---
    chrome_options.add_argument("--headless")  # Yeni mod bazen hata verir, eskisi daha stabil olabilir
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.add_argument("--disable-gpu")
    chrome_options.add_argument("--disable-features=NetworkService")
    chrome_options.add_argument("--window-size=1920x1080")
    chrome_options.add_argument("--disable-features=VizDisplayCompositor")

    # Linux (Streamlit Cloud) Yolları
    if sys.platform == "linux":
        chrome_options.binary_location = "/usr/bin/chromium"
        service = Service("/usr/bin/chromedriver")
    else:
        # Windows (Local) Test İçin
        service = Service()  # Otomatik bulsun

    return webdriver.Chrome(service=service, options=chrome_options)


def scrape_bddk(bas_yil, bas_ay, bit_yil, bit_ay, secilen_taraflar, secilen_veriler, status_text):
    driver = None
    data = []
    try:
        driver = get_driver()
        driver.get("https://www.bddk.org.tr/bultenaylik")
        wait = WebDriverWait(driver, 20)
        wait.until(EC.presence_of_element_located((By.ID, "tabloListesiItem-1")))

        # --- TARİH VE DÖNGÜ ---
        bas_idx = AY_LISTESI.index(bas_ay)
        bit_idx = AY_LISTESI.index(bit_ay)

        # Basitlik için sadece tek bir döngü örneği (Hata almamak için)
        # Gerçek veriyi çekme kısmı:
        current_yil = bas_yil
        current_ay_idx = bas_idx

        # Döngü mantığı (Basitleştirilmiş)
        while True:
            ay_str = AY_LISTESI[current_ay_idx]
            donem = f"{ay_str} {current_yil}"

            status_text.markdown(f"### ⏳ İşleniyor: **{donem}**")

            # Tarih Seçimi (JS Injection - En Güvenli Yol)
            driver.execute_script(f"""
                $('#ddlYil').val('{current_yil}').trigger('chosen:updated').trigger('change');
                $('#ddlAy').val('{ay_str}').trigger('chosen:updated').trigger('change');
            """)
            time.sleep(2)  # Yükleme Beklemesi

            for taraf in secilen_taraflar:
                # Taraf Seçimi
                driver.execute_script(f"""
                   var t = document.getElementById('ddlTaraf');
                   for(var i=0; i<t.options.length; i++){{
                       if(t.options[i].text == '{taraf}'){{
                           t.selectedIndex = i;
                           break;
                       }}
                   }}
                   $(t).trigger('chosen:updated').trigger('change');
                """)
                time.sleep(1)

                for veri in secilen_veriler:
                    conf = VERI_KONFIGURASYONU[veri]
                    try:
                        driver.execute_script(f"document.getElementById('{conf['tab']}').click();")
                        time.sleep(0.5)

                        # XPATH ile güvenli bulma
                        val = driver.find_element(By.XPATH,
                                                  f"//tr[contains(., '{conf['row_text']}')]//td[contains(@aria-describedby, '{conf['col_id']}')]")

                        temiz_val = float(val.text.replace('.', '').replace(',', '.')) if val.text else 0.0
                        data.append({"Dönem": donem, "Taraf": taraf, "Kalem": veri, "Değer": temiz_val})
                    except:
                        pass  # Veri yoksa geç

            # Döngü Kontrolü
            if current_yil == bit_yil and current_ay_idx == bit_idx:
                break
            current_ay_idx += 1
            if current_ay_idx > 11:
                current_ay_idx = 0
                current_yil += 1

    except Exception as e:
        st.error(f"Hata Detayı: {str(e)}")
    finally:
        if driver: driver.quit()

    return pd.DataFrame(data)


# --- ARAYÜZ ---
with st.sidebar:
    st.title("🎛️ PANEL")
    b_yil = st.number_input("Başlangıç", 2024, 2030)
    b_ay = st.selectbox("Ay", AY_LISTESI)
    st.divider()
    taraflar = st.multiselect("Taraf", TARAF_SECENEKLERI, default=["Sektör"])
    veriler = st.multiselect("Veri", list(VERI_KONFIGURASYONU.keys()), default=["📌 TOPLAM AKTİFLER"])
    btn = st.button("BAŞLAT")

st.title("🏦 BDDK Analiz")

if btn:
    status = st.empty()
    df = scrape_bddk(b_yil, b_ay, b_yil, b_ay, taraflar, veriler, status)

    if not df.empty:
        status.success("Tamamlandı!")
        st.dataframe(df)
        # Grafik
        fig = px.line(df, x="Dönem", y="Değer", color="Taraf", facet_row="Kalem")
        st.plotly_chart(fig)
    else:
        st.warning("Veri bulunamadı veya hata oluştu.")