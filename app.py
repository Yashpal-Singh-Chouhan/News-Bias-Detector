import streamlit as st
import pandas as pd
import sqlite3
import matplotlib.pyplot as plt
import seaborn as sns
import time
from datetime import datetime
import os
import sys
import subprocess
from rag import load_index, ask

DB_NAME = "news_bias.db"

st.set_page_config(page_title="Indian News Bias Detector", page_icon="📰", layout="wide", initial_sidebar_state="expanded")

st.markdown("""
<style>
.stApp{background-color:#0e1117;}
[data-testid="metric-container"]{background:linear-gradient(135deg,#1e2130,#252840);border:1px solid #3a3f5c;border-radius:12px;padding:16px;box-shadow:0 4px 15px rgba(0,0,0,0.3);}
[data-testid="metric-container"] label{color:#8892b0!important;font-size:0.8rem!important;}
[data-testid="metric-container"] [data-testid="stMetricValue"]{color:#ccd6f6!important;font-size:1.8rem!important;font-weight:700!important;}
h2{color:#ccd6f6!important;border-bottom:2px solid #64ffda;padding-bottom:6px;}
.article-card{background:#1e2130;border:1px solid #3a3f5c;border-radius:10px;padding:14px;margin-bottom:10px;}
.source-badge{display:inline-block;padding:3px 10px;border-radius:20px;font-size:0.75rem;font-weight:600;margin-bottom:6px;}
.badge-NDTV{background:#e53935;color:white;}
.badge-IndiaToday{background:#1565c0;color:white;}
.badge-TheWire{background:#2e7d32;color:white;}
.badge-TimesOfIndia{background:#f57f17;color:white;}
.bias-high{color:#ff5252;font-weight:700;}
.bias-medium{color:#ffab40;font-weight:700;}
.bias-low{color:#69f0ae;font-weight:700;}
.live-dot{display:inline-block;width:10px;height:10px;background:#64ffda;border-radius:50%;margin-right:6px;}
[data-testid="stSidebar"]{background:#161b27!important;border-right:1px solid #3a3f5c;}
hr{border-color:#3a3f5c!important;}
.rag-answer{background:#1e2130;border:1px solid #64ffda;border-radius:10px;padding:20px;margin-top:10px;}
.rag-source{background:#0e1117;border:1px solid #3a3f5c;border-radius:8px;padding:10px;margin-top:8px;}
</style>
""", unsafe_allow_html=True)

SOURCE_COLORS = {"NDTV":"#e53935","IndiaToday":"#1565c0","TheWire":"#2e7d32","TimesOfIndia":"#f57f17"}

def bias_label(score):
    if score >= 0.5:  return "HIGH","bias-high"
    if score >= 0.25: return "MEDIUM","bias-medium"
    return "LOW","bias-low"

@st.cache_data(ttl=1800)
def load_data():
    try:
        conn = sqlite3.connect(DB_NAME)
        df = pd.read_sql_query("SELECT * FROM articles", conn)
        conn.close()
        return df
    except:
        return pd.DataFrame()

@st.cache_resource
def get_rag_index():
    return load_index()

def run_scraper():
    scraper_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "scraper.py")
    subprocess.Popen(
        [sys.executable, scraper_path],
        creationflags=subprocess.CREATE_NO_WINDOW,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL
    )

col_title, col_btn = st.columns([5,1])
with col_title:
    st.markdown("<h1 style='color:#ccd6f6;margin-bottom:0;'>📰 Indian News Bias Detector</h1><p style='color:#8892b0;margin-top:4px;'>Real-time analysis of how NDTV · Times of India · India Today · The Wire frame the same stories</p>", unsafe_allow_html=True)
with col_btn:
    st.markdown("<br>", unsafe_allow_html=True)
    if st.button("🔄 Refresh", use_container_width=True):
        run_scraper()
        st.cache_data.clear()
        st.success("Scraper started! 2-3 mins mein naye articles aayenge.")
        time.sleep(2)
        st.rerun()

st.markdown(f"<p style='color:#8892b0;font-size:0.8rem;'><span class='live-dot'></span>Auto-refreshes every 30 mins · Last loaded: {datetime.now().strftime('%d %b %Y, %H:%M')}</p>", unsafe_allow_html=True)
st.markdown("---")

df = load_data()
if df.empty:
    st.error("No data. Run python scraper.py first.")
    st.stop()

with st.sidebar:
    st.markdown("<h2 style='color:#ccd6f6;'>🎛️ Filters</h2>", unsafe_allow_html=True)
    search_query = st.text_input("🔍 Search articles", placeholder="Type any keyword...")
    st.markdown("---")
    all_sources  = sorted(df["source"].unique().tolist())
    sel_sources  = st.multiselect("📡 Sources", all_sources, default=all_sources)
    all_topics   = ["All Topics"] + sorted(df["topic"].unique().tolist())
    sel_topic    = st.selectbox("🏷️ Topic", all_topics)
    st.markdown("**⚡ Bias Level**")
    show_high    = st.checkbox("🔴 High",   value=True)
    show_medium  = st.checkbox("🟡 Medium", value=True)
    show_low     = st.checkbox("🟢 Low",    value=True)
    st.markdown("---")
    df["date"]   = pd.to_datetime(df["date"])
    date_range   = st.date_input("📅 Date Range", value=(df["date"].min().date(), df["date"].max().date()))
    st.markdown(f"<p style='color:#8892b0;font-size:0.75rem;'>Total in DB: {len(df)} articles</p>", unsafe_allow_html=True)

filtered = df.copy()
if search_query:
    mask = (filtered["headline"].str.contains(search_query,case=False,na=False) |
            filtered["body"].str.contains(search_query,case=False,na=False) |
            filtered["topic"].str.contains(search_query,case=False,na=False))
    filtered = filtered[mask]
filtered = filtered[filtered["source"].isin(sel_sources)]
if sel_topic != "All Topics":
    filtered = filtered[filtered["topic"] == sel_topic]
masks = []
if show_high:   masks.append(filtered["bias_score"] >= 0.5)
if show_medium: masks.append((filtered["bias_score"] >= 0.25) & (filtered["bias_score"] < 0.5))
if show_low:    masks.append(filtered["bias_score"] < 0.25)
if masks:
    combined = masks[0]
    for m in masks[1:]: combined = combined | m
    filtered = filtered[combined]
if isinstance(date_range, tuple) and len(date_range)==2:
    filtered = filtered[(filtered["date"].dt.date >= date_range[0]) & (filtered["date"].dt.date <= date_range[1])]

if filtered.empty:
    st.warning("No articles match. Adjust your filters.")
    st.stop()

k1,k2,k3,k4,k5 = st.columns(5)
k1.metric("📄 Articles",     len(filtered))
k2.metric("🏷️ Topics",       filtered["topic"].nunique())
k3.metric("📡 Sources",      filtered["source"].nunique())
k4.metric("📊 Avg Bias Gap", f"{abs(filtered['headline_sentiment']-filtered['body_sentiment']).mean():.3f}")
k5.metric("🔴 High Bias",    len(filtered[filtered["bias_score"]>=0.5]))
st.markdown("---")

c1,c2 = st.columns(2)
with c1:
    st.markdown("## 📊 Sentiment by Source")
    sent = filtered.groupby("source")[["headline_sentiment","body_sentiment"]].mean()
    fig,ax = plt.subplots(figsize=(6,3.5),facecolor="#1e2130")
    ax.set_facecolor("#1e2130")
    x=range(len(sent)); w=0.35
    ax.bar([i-w/2 for i in x],sent["headline_sentiment"],w,label="Headline",color="#64ffda",alpha=0.85)
    ax.bar([i+w/2 for i in x],sent["body_sentiment"],w,label="Body",color="#ff6b6b",alpha=0.85)
    ax.axhline(0,color="#8892b0",linewidth=0.8,linestyle="--")
    ax.set_xticks(list(x)); ax.set_xticklabels(sent.index,color="#ccd6f6",fontsize=9)
    ax.tick_params(colors="#8892b0"); ax.set_ylabel("Score",color="#8892b0",fontsize=9)
    ax.spines[:].set_color("#3a3f5c"); ax.legend(facecolor="#1e2130",labelcolor="#ccd6f6",fontsize=8)
    ax.set_title("Headline vs Body Sentiment",color="#ccd6f6",fontsize=10)
    st.pyplot(fig); plt.close()

with c2:
    st.markdown("## 💬 Subjectivity by Source")
    subj = filtered.groupby("source")["subjectivity"].mean().sort_values()
    fig2,ax2 = plt.subplots(figsize=(6,3.5),facecolor="#1e2130")
    ax2.set_facecolor("#1e2130")
    colors = [SOURCE_COLORS.get(s,"#64ffda") for s in subj.index]
    bars = ax2.barh(subj.index,subj.values,color=colors,alpha=0.85)
    for bar,val in zip(bars,subj.values):
        ax2.text(val+0.01,bar.get_y()+bar.get_height()/2,f"{val:.2f}",va="center",color="#ccd6f6",fontsize=9)
    ax2.set_xlim(0,1); ax2.tick_params(colors="#8892b0"); ax2.spines[:].set_color("#3a3f5c")
    ax2.set_xlabel("Subjectivity",color="#8892b0",fontsize=9)
    ax2.set_title("Language Subjectivity",color="#ccd6f6",fontsize=10)
    st.pyplot(fig2); plt.close()

if filtered["topic"].nunique()>1:
    st.markdown("## 🔥 Bias Score Heatmap")
    hm = filtered.pivot_table(values="bias_score",index="source",columns="topic",aggfunc="mean")
    fig3,ax3 = plt.subplots(figsize=(14,3),facecolor="#1e2130")
    ax3.set_facecolor("#1e2130")
    sns.heatmap(hm,annot=True,fmt=".2f",cmap="RdYlGn_r",linewidths=0.5,ax=ax3,linecolor="#0e1117")
    ax3.set_title("Bias Score: Source x Topic (red=high bias)",color="#ccd6f6",fontsize=11)
    ax3.tick_params(colors="#ccd6f6",labelsize=8)
    plt.xticks(rotation=35,ha="right")
    st.pyplot(fig3); plt.close()

st.markdown("---")

st.markdown("## 🤖 Ask AI — RAG powered Q&A")
st.markdown("<p style='color:#8892b0;'>Ask anything about how Indian news sources cover different topics. Powered by Groq LLaMA3.</p>", unsafe_allow_html=True)

example_questions = [
    "How does NDTV compare to The Wire in covering political topics?",
    "Which source is most biased in covering Kashmir?",
    "How do different outlets frame economic news?",
    "Which source uses most subjective language?"
]

selected_example = st.selectbox("💡 Try an example question", ["Choose an example..."] + example_questions)
user_question    = st.text_input("Or type your own question", value=selected_example if selected_example != "Choose an example..." else "")

if st.button("🔍 Ask AI", use_container_width=False) and user_question:
    with st.spinner("AI analyze kar raha hai articles..."):
        try:
            index, articles, texts = get_rag_index()
            answer, sources        = ask(user_question, index, articles, texts)
            st.markdown(f"""
            <div class='rag-answer'>
                <p style='color:#64ffda;font-weight:600;margin-bottom:10px;'>🤖 AI Answer:</p>
                <p style='color:#ccd6f6;line-height:1.7;'>{answer}</p>
            </div>""", unsafe_allow_html=True)
            st.markdown("<p style='color:#8892b0;margin-top:16px;font-weight:600;'>📚 Sources used:</p>", unsafe_allow_html=True)
            for s in sources[:3]:
                blabel,bclass = bias_label(s["bias_score"])
                st.markdown(f"""
                <div class='rag-source'>
                    <span class='source-badge badge-{s["source"].replace(" ","")}'>{s["source"]}</span>
                    <span style='color:#ccd6f6;font-size:0.85rem;margin-left:8px;'>{s["headline"]}</span><br>
                    <span style='color:#8892b0;font-size:0.8rem;'>Bias: <span class='{bclass}'>{blabel}</span></span>
                    <a href='{s["url"]}' target='_blank' style='color:#64ffda;font-size:0.8rem;margin-left:12px;'>Read →</a>
                </div>""", unsafe_allow_html=True)
        except Exception as e:
            st.error(f"Error: {e}")

st.markdown("---")
st.markdown("## 📋 Article Feed")
sort_by = st.selectbox("Sort by",["Bias Score ↓","Date (newest)","Sentiment ↓"])
if sort_by=="Bias Score ↓":    display_df=filtered.sort_values("bias_score",ascending=False)
elif sort_by=="Date (newest)": display_df=filtered.sort_values("date",ascending=False)
else:                          display_df=filtered.sort_values("headline_sentiment",ascending=False)

per_page=10
total_pages=max(1,(len(display_df)-1)//per_page+1)
page=st.number_input("Page",min_value=1,max_value=total_pages,value=1,step=1)
start=(page-1)*per_page
st.markdown(f"<p style='color:#8892b0;font-size:0.85rem;'>Showing {start+1}-{min(start+per_page,len(display_df))} of {len(display_df)}</p>",unsafe_allow_html=True)

for _,row in display_df.iloc[start:start+per_page].iterrows():
    blabel,bclass = bias_label(row["bias_score"])
    sc = "#69f0ae" if row["headline_sentiment"]>0 else "#ff5252" if row["headline_sentiment"]<0 else "#8892b0"
    st.markdown(f"""
    <div class='article-card'>
        <span class='source-badge badge-{row["source"].replace(" ","")}'>{row["source"]}</span>
        &nbsp;<span style='color:#8892b0;font-size:0.75rem;'>📅 {str(row["date"])[:10]}</span>
        &nbsp;<span style='background:#1a2332;color:#8892b0;padding:2px 8px;border-radius:12px;font-size:0.72rem;'>{row["topic"]}</span>
        <p style='color:#ccd6f6;font-weight:600;margin:8px 0 4px 0;font-size:0.95rem;'>{row["headline"]}</p>
        <div style='display:flex;gap:20px;flex-wrap:wrap;margin-top:6px;'>
            <span style='font-size:0.8rem;color:#8892b0;'>Headline: <span style='color:{sc};'>{row["headline_sentiment"]:.3f}</span></span>
            <span style='font-size:0.8rem;color:#8892b0;'>Body: <span style='color:#ccd6f6;'>{row["body_sentiment"]:.3f}</span></span>
            <span style='font-size:0.8rem;color:#8892b0;'>Subjectivity: <span style='color:#ccd6f6;'>{row["subjectivity"]:.3f}</span></span>
            <span style='font-size:0.8rem;color:#8892b0;'>Bias: <span class='{bclass}'>{blabel} ({row["bias_score"]:.3f})</span></span>
            <a href='{row["url"]}' target='_blank' style='font-size:0.8rem;color:#64ffda;text-decoration:none;'>Read article →</a>
        </div>
    </div>""", unsafe_allow_html=True)

st.markdown("---")
st.markdown("<p style='color:#8892b0;font-size:0.75rem;text-align:center;'>Built with newspaper3k · VADER · TextBlob · spaCy · Groq LLaMA3 · FAISS · Streamlit</p>", unsafe_allow_html=True)
