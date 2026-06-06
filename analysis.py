print(">>> BAŞLATILIYOR: Kütüphaneler yükleniyor...")
import feedparser
import pandas as pd
from transformers import pipeline
import streamlit as st
from datetime import datetime
import random
from time import mktime 
from googleapiclient.discovery import build
import os
from dotenv import load_dotenv

# .env dosyasından API anahtarını güvenli bir şekilde yüklüyoruz
load_dotenv()
YOUTUBE_API_KEY = os.getenv("YOUTUBE_API_KEY")

# YouTube API bağlantısı (Şifre dosyada yazmıyor, kasadan çekiliyor)
youtube = build('youtube', 'v3', developerKey=YOUTUBE_API_KEY)

@st.cache_resource
def load_model():
    print(">>> BERTurk Modeli hazırlanıyor...")
    model = pipeline("sentiment-analysis", model="savasy/bert-base-turkish-sentiment-cased")
    return model

classifier = load_model()

RSS_URLS = {
    "NTV": "https://www.ntv.com.tr/son-dakika.rss",
    "Sözcü": "https://www.sozcu.com.tr/rss/gundem.xml",
    "HaberTürk": "https://www.haberturk.com/rss/gundem.xml"
}

KEYWORDS = {
    "Ekonomi": ["dolar", "euro", "altın", "borsa", "enflasyon", "zam", "ekonomi", "faiz", "banka", "kredi", "lira", "bütçe", "piyasa", "döviz", "maaş"],
    "Siyaset": ["parti", "seçim", "meclis", "bakan", "başkan", "chp", "ak parti", "cumhurbaşkanı", "muhalefet", "siyaset", "tbmm", "vekil"],
    "Eğitim": ["okul", "sınav", "üniversite", "öğrenci", "meb", "yök", "lise", "burs", "atama", "öğretmen", "müfredat"],
    "Teknoloji": ["yapay zeka", "internet", "teknoloji", "siber", "uzay", "telefon", "bilgisayar", "yazılım", "sosyal medya"],
    "Güncel": [] 
}

def get_real_news(category_filter="Güncel"):
    temp_news = []
    limit_per_source = 6 
    
    for source, url in RSS_URLS.items():
        try:
            feed = feedparser.parse(url)
            for entry in feed.entries[:limit_per_source]:
                title = entry.title
                full_text_lower = title.lower()
                
                if category_filter != "Güncel":
                    is_relevant = any(word in full_text_lower for word in KEYWORDS[category_filter])
                    if not is_relevant:
                        continue 
                        
                temp_news.append({
                    "Kaynak": source,
                    "Başlık": title,
                    "Link": entry.link,
                    "Entry": entry
                })
        except Exception as e:
            continue
            
    if not temp_news:
        return pd.DataFrame()

    news_data = []
    
    for item in temp_news:
        title = item["Başlık"]
        source = item["Kaynak"]
        real_comment = "Geçerli bir yorum bulunamadı."
        
        try:
            search_response = youtube.search().list(
                q=f"{source} {title}",
                part='id',
                maxResults=1,
                type='video'
            ).execute()
            
            if search_response['items']:
                video_id = search_response['items'][0]['id']['videoId']
                
                # Filtreleme yapabilmek için en popüler 10 yorumu birden çekiyoruz
                comment_response = youtube.commentThreads().list(
                    part='snippet',
                    videoId=video_id,
                    maxResults=10,
                    order='relevance'
                ).execute()
                
                if comment_response['items']:
                    for comment_item in comment_response['items']:
                        comment_text = comment_item['snippet']['topLevelComment']['snippet']['textOriginal']
                        comment_lower = comment_text.lower()
                        
                        # 1. SPAM VE REKLAM KONTROLÜ
                        yasakli_kelimeler = [
                            "http", "www", "abone", "kanalımıza", "tıklayın", "link", 
                            ".com", "bit.ly", "beğenmeyi", "bildirimleri", "izlemek için", "belgesel"
                        ]
                        is_spam = any(kelime in comment_lower for kelime in yasakli_kelimeler)
                        
                        # 2. TROL VE EMOJİ KONTROLÜ
                        trol_isaretleri = ["😂", "🤣", "😅", "jsjs", "hahaha", "qwe", "kötü bir niyet", "🙌"]
                        is_troll = any(isaret in comment_lower for isaret in trol_isaretleri)
                        
                        # 3. UZUNLUK KONTROLÜ
                        is_too_short = len(comment_text) < 15 
                        
                        # Eğer yorum tüm filtre güvenlik testlerinden geçtiyse kabul et
                        if not is_spam and not is_troll and not is_too_short:
                            real_comment = comment_text
                            break # Temiz yorumu bulduk, döngüden çık
                else:
                    real_comment = "Bu habere henüz yorum yapılmamış."
            else:
                real_comment = "İlgili haber videosu bulunamadı."
        except Exception as e:
            real_comment = "Yorumlara ulaşılamadı."

        # Duygu Analizi (BERTurk) Kontrolü
        try:
            if real_comment not in ["Geçerli bir yorum bulunamadı.", "Bu habere henüz yorum yapılmamış.", "İlgili haber videosu bulunamadı.", "Yorumlara ulaşılamadı."]:
                prediction = classifier(real_comment[:512])[0]
                stance = "Eleştirel" if prediction['label'] == "negative" else "Destekleyici"
            else:
                stance = "Bilinmiyor"
        except:
            stance = "Bilinmiyor"
            
        # Zaman Hesaplama
        try:
            if hasattr(item["Entry"], 'published_parsed'):
                pub_date = datetime.fromtimestamp(mktime(item["Entry"].published_parsed))
                now = datetime.now()
                diff = now - pub_date
                hours = int(diff.total_seconds() // 3600)
                time_str = f"{hours} saat önce" if hours > 0 else "Az önce"
            else:
                time_str = "1 saat önce"
        except:
            time_str = "1 saat önce"

        news_data.append({
            "Kaynak": item["Kaynak"],
            "Haber Başlığı": title,
            "Okuyucu Yorumu": f'"{real_comment}"', 
            "Halkın Duruşu": stance, 
            "Zaman": time_str,
            "Link": item["Link"]
        })
        
    return pd.DataFrame(news_data)

def get_trend_simulation():
    hours = ["08:00", "10:00", "12:00", "14:00", "16:00", "18:00", "20:00"]
    return pd.DataFrame({
        "Saat": hours,
        "Destekleyici": [random.randint(40, 60) for _ in hours],
        "Eleştirel": [random.randint(30, 50) for _ in hours]
    })