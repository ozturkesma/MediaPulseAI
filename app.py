import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime
import locale

# Türkçe tarih ayarı
try:
    locale.setlocale(locale.LC_ALL, 'tr_TR.utf8')
except:
    try:
        locale.setlocale(locale.LC_ALL, 'Turkish_Turkey.1254')
    except:
        pass

# analysis.py'dan fonksiyonları çekme
from analysis import get_real_news, get_trend_simulation

# Sayfa ayarları
st.set_page_config(page_title="MediaPulse AI", page_icon="📰", layout="wide")

# CSS yükleme
with open("style.css", encoding="utf-8") as f:
    st.markdown(f'<style>{f.read()}</style>', unsafe_allow_html=True)

# --- SOL MENÜ (SIDEBAR) ---
with st.sidebar:
    st.markdown("<h2 style='margin-bottom:0;'>MediaPulse AI</h2>", unsafe_allow_html=True)
    st.markdown("<p style='opacity:0.8; font-size:0.9rem; margin-bottom: 30px;'>Medya ve Kamuoyu Duruş Analizi</p>", unsafe_allow_html=True)
    
    st.markdown("""
    <div class="sidebar-active-tab">
        <span style="margin-right: 10px;">📊</span> Gündem Analizi
    </div>
    """, unsafe_allow_html=True)
    
    st.markdown("### KAYNAKLAR (HABER SİTELERİ)")
    
    st.markdown("""
    <div style="display:flex; flex-direction:column; gap:12px; margin-bottom:20px;">
        <div style="display:flex; align-items:center; gap:10px; font-weight:500;">
            <div style="width:8px; height:8px; background:#60A5FA; border-radius:50%;"></div> NTV
        </div>
        <div style="display:flex; align-items:center; gap:10px; font-weight:500;">
            <div style="width:8px; height:8px; background:#60A5FA; border-radius:50%;"></div> Sözcü
        </div>
        <div style="display:flex; align-items:center; gap:10px; font-weight:500;">
            <div style="width:8px; height:8px; background:#60A5FA; border-radius:50%;"></div> HaberTürk
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("### KATEGORİLER")
    selected_category = st.radio("Kategori Seçiniz:", ["Ekonomi", "Siyaset", "Güncel", "Eğitim", "Teknoloji"], label_visibility="collapsed")
    
    st.markdown("<br>", unsafe_allow_html=True)
    analyze_btn = st.button("Gündemi Tara", width="stretch")
    st.markdown("<br><br><div style='display:flex; align-items:center; gap:5px;'><div style='width:8px; height:8px; background:#4ADE80; border-radius:50%;'></div><span style='font-size:0.8rem; opacity:0.8;'>Canlı Güncelleniyor</span></div>", unsafe_allow_html=True)

# --- ANA SAYFA BAŞLIK ---
current_date = datetime.now().strftime("%d %B %Y")
st.markdown(f"""<div style="display:flex; align-items:center; gap:10px; color:#64748B; font-weight:500; margin-bottom:15px;"><span>📅</span> {current_date}</div>""", unsafe_allow_html=True)
st.markdown(f"""<div style="margin-bottom: 20px;"><h1 style="margin:0; color:#1E293B; font-weight:700; font-size: 2rem;"><span style="font-size:1.5rem; vertical-align:middle;">🏷️</span> Kategori: {selected_category}</h1><p style="color:#64748B; margin-left: 40px; margin-top:5px;">{selected_category} kategorisindeki haberleri ve bu haberlere gelen gerçek tepkileri görüntülüyorsunuz</p></div>""", unsafe_allow_html=True)

# Filtreleme Alanı
st.markdown('<div class="card-container" style="padding: 15px 20px;">', unsafe_allow_html=True)
f1, f2, f3, f4 = st.columns([2, 2, 4, 2])
with f1: time_range = st.selectbox("Zaman", ["Son 24 Saat", "Bugün"], label_visibility="collapsed")
with f2: stance_filter = st.selectbox("Filtre", ["Tüm Duruşlar", "Eleştirel", "Destekleyici"], label_visibility="collapsed")
with f4: st.button("Filtreleri Uygula", width="stretch")
st.markdown('</div>', unsafe_allow_html=True)

# --- VERİ AKIŞI ---
if 'last_category' not in st.session_state:
    st.session_state['last_category'] = selected_category

if analyze_btn or 'df' not in st.session_state or st.session_state['last_category'] != selected_category:
    with st.spinner(f"📡 {selected_category} gündemi ve gerçek yorumlar taranıyor..."):
        st.session_state['df'] = get_real_news(selected_category)
        st.session_state['last_category'] = selected_category

df = st.session_state.get('df', pd.DataFrame())
filtered_df = df.copy()

# Zaman Filtresi
if not filtered_df.empty and "Zaman" in filtered_df.columns:
    def get_hour_int(zaman_str):
        try:
            if "saat" in str(zaman_str): return int(str(zaman_str).split()[0])
            return 0 
        except: return 0
            
    filtered_df['Saat_Degeri'] = filtered_df['Zaman'].apply(get_hour_int)
    if time_range == "Son 24 Saat":
        filtered_df = filtered_df[filtered_df['Saat_Degeri'] <= 24]
    elif time_range == "Bugün":
        filtered_df = filtered_df[filtered_df['Saat_Degeri'] <= 12]

# Duruş Filtresi
if stance_filter != "Tüm Duruşlar":
    if "Halkın Duruşu" in filtered_df.columns:
        filtered_df = filtered_df[filtered_df["Halkın Duruşu"] == stance_filter]

COLOR_MAP = {"Eleştirel": "#FF6D00", "Destekleyici": "#2962FF", "Bilinmiyor": "#94A3B8"}

# --- GÖRSELLEŞTİRME VE KPI ---
if not filtered_df.empty and "Halkın Duruşu" in filtered_df.columns:
    total_items = len(df)
    neg_count = len(df[df["Halkın Duruşu"] == "Eleştirel"])
    pos_count = len(df[df["Halkın Duruşu"] == "Destekleyici"])
    neg_ratio = int((neg_count / total_items) * 100) if total_items > 0 else 0
    pos_ratio = int((pos_count / total_items) * 100) if total_items > 0 else 0

    k1, k2, k3 = st.columns(3)
    with k1: st.markdown(f"""<div class="kpi-card-base kpi-white"><div class="kpi-label">Taranan Haber Sayısı</div><div class="kpi-value">{total_items}</div></div>""", unsafe_allow_html=True)
    with k2: st.markdown(f"""<div class="kpi-card-base kpi-orange"><div class="kpi-label">Genel Eleştiri Oranı</div><div class="kpi-value">%{neg_ratio}</div></div>""", unsafe_allow_html=True)
    with k3: st.markdown(f"""<div class="kpi-card-base kpi-blue"><div class="kpi-label">Genel Destek Oranı</div><div class="kpi-value">%{pos_ratio}</div></div>""", unsafe_allow_html=True)
    st.markdown("<br>", unsafe_allow_html=True)

    # ZAMAN ÇİZELGESİ VE PASTA GRAFİK (Yaş grafiği kaldırıldı, arayüz ferahlatıldı)
    b1, b2 = st.columns([7, 3])
    with b1:
        st.markdown('<div class="card-container">', unsafe_allow_html=True)
        st.markdown('<div class="card-title">Tepki Zaman Çizelgesi (24 Saat)</div>', unsafe_allow_html=True)
        trend_df = get_trend_simulation()
        fig_line = go.Figure()
        fig_line.add_trace(go.Scatter(x=trend_df['Saat'], y=trend_df['Destekleyici'], name='Destekleyici', line=dict(color='#2962FF', width=3), mode='lines+markers'))
        fig_line.add_trace(go.Scatter(x=trend_df['Saat'], y=trend_df['Eleştirel'], name='Eleştirel', line=dict(color='#FF6D00', width=3), mode='lines+markers'))
        fig_line.update_layout(height=250, margin=dict(t=10,b=10, l=0, r=0), paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", legend=dict(orientation="h", y=1.1))
        st.plotly_chart(fig_line, width="stretch")
        st.markdown('</div>', unsafe_allow_html=True)

    with b2:
        st.markdown('<div class="card-container">', unsafe_allow_html=True)
        st.markdown('<div class="card-title">Genel Duruş Dağılımı</div>', unsafe_allow_html=True)
        fig_pie = px.pie(filtered_df, names="Halkın Duruşu", color="Halkın Duruşu", hole=0.6, color_discrete_map=COLOR_MAP)
        fig_pie.update_layout(showlegend=True, legend=dict(orientation="h", y=-0.1), margin=dict(t=0, l=0, r=0, b=20), height=250)
        fig_pie.update_traces(textinfo='none')
        st.plotly_chart(fig_pie, width="stretch")
        st.markdown('</div>', unsafe_allow_html=True)

    
    # --- TABLO (BAŞLIK GÜNCELLENDİ) ---
    st.markdown('<div class="card-container">', unsafe_allow_html=True)
    st.markdown('<div style="display:flex; justify-content:space-between; margin-bottom:15px;"><span class="card-title" style="margin:0;">Haberler ve Kamuoyu Tepkileri</span><span style="color:#2563EB; cursor:pointer; font-size:0.9rem;">Tümünü Gör</span></div>', unsafe_allow_html=True)
    
    table_html = """
    <div style="max-height: 400px; overflow-y: auto; padding-right: 5px;">
        <table class="custom-table">
            <thead style="position: sticky; top: 0; background-color: #ffffff; z-index: 1; box-shadow: 0 2px 2px -1px rgba(0,0,0,0.1);">
                <tr>
                    <th>KAYNAK</th>
                    <th style="width: 35%;">HABER BAŞLIĞI</th>
                    <th style="width: 35%;">GERÇEK OKUYUCU YORUMU</th>
                    <th>DURUŞ</th>
                    <th>ZAMAN</th>
                    <th></th>
                </tr>
            </thead>
            <tbody>
    """
    
    for index, row in filtered_df.iterrows():
        stance = row.get('Halkın Duruşu', 'Bilinmiyor')
        if stance == "Eleştirel":
            badge_class = "badge-orange"
        elif stance == "Destekleyici":
            badge_class = "badge-blue"
        else:
            badge_class = "badge-gray"

        table_html += f"""<tr>
            <td style="color:#64748B; font-weight:600;">{row.get('Kaynak', '')}</td>
            <td style="font-weight:500; color:#334155; font-size:0.9rem;">{row.get('Haber Başlığı', '')}</td>
            <td style="color:#64748B; font-style:italic; font-size:0.9rem;">{row.get('Okuyucu Yorumu', '')}</td>
            <td><span class="badge {badge_class}">{stance}</span></td>
            <td style="color:#94A3B8; white-space:nowrap; font-size:0.85rem;"><span style="margin-right:5px;">⏰</span>{row.get('Zaman', '')}</td>
            <td style="text-align:right;"><a href="{row.get('Link', '#')}" target="_blank" class="link-icon">🔗</a></td>
        </tr>"""

    table_html += "</tbody></table></div>"
    st.markdown(table_html, unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)

else:
    st.info("👈 Lütfen menüden bir kategori seçin ve 'Gündemi Tara' butonuna basın.")