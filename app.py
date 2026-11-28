import streamlit as st
import re
import os
import time
import urllib.parse
import random
import pandas as pd
from datetime import datetime, timedelta

st.set_page_config(
    page_title="TrendSutra AI - 1 AI • 1 India",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded"
)

def get_gemini_client():
    from google import genai
    keys = []
    if "GEMINI_API_KEYS" in st.secrets:
        keys = [k.strip() for k in st.secrets["GEMINI_API_KEYS"].split(",") if k.strip()]
    elif "GEMINI_API_KEY" in st.secrets:
        keys = [st.secrets["GEMINI_API_KEY"].strip()]
    if not keys:
        return None
    selected_key = random.choice(keys)
    return genai.Client(api_key=selected_key)

FAST_MODELS = [
    "gemini-3.5-flash-lite",
    "gemini-3.5-flash",
    "gemini-3-flash-preview"
]

LANGUAGES = [
    "Auto-Detect Video Language",
    "Assamese", "Bengali", "Bhojpuri", "Bodo", "Dogri",
    "English", "Gujarati", "Hindi", "Kannada", "Kashmiri",
    "Konkani", "Maithili", "Malayalam", "Manipuri", "Marathi",
    "Nepali", "Odia", "Punjabi", "Sanskrit", "Santali",
    "Sindhi", "Tamil", "Telugu", "Urdu"
]

@st.cache_resource
def get_gsheet_service():
    try:
        from google.oauth2.service_account import Credentials
        from googleapiclient.discovery import build
        if "gcp_service_account" not in st.secrets or "SHEET_ID" not in st.secrets:
            return None, None
        creds_dict = dict(st.secrets["gcp_service_account"])
        creds = Credentials.from_service_account_info(
            creds_dict,
            scopes=["https://www.googleapis.com/auth/spreadsheets"]
        )
        service = build("sheets", "v4", credentials=creds, cache_discovery=False)
        return service, st.secrets["SHEET_ID"]
    except Exception:
        return None, None

def get_user_access_status(email):
    service, sheet_id = get_gsheet_service()
    if not service or not sheet_id:
        return True, 0, "Active (Local)"
    try:
        res = service.spreadsheets().values().get(
            spreadsheetId=sheet_id, range="Users!A:E"
        ).execute()
        rows = res.get("values", [])
        now = datetime.now()
        for row in rows[1:]:
            if len(row) > 0 and row[0].strip().lower() == email.strip().lower():
                plan = row[1] if len(row) > 1 else "Free"
                expiry_str = row[2] if len(row) > 2 else ""
                free_used = int(row[3]) if len(row) > 3 and str(row[3]).isdigit() else 0
                if plan in ["1M", "12M"] and expiry_str:
                    try:
                        exp_dt = datetime.strptime(expiry_str.strip(), "%Y-%m-%d %H:%M:%S")
                        if now < exp_dt:
                            return True, free_used, f"Pro ({plan}) till {exp_dt.strftime('%d %b %Y')}"
                    except Exception:
                        pass
                return free_used < 3, free_used, f"{max(0, 3 - free_used)}/3 Free Reports Left"
        service.spreadsheets().values().append(
            spreadsheetId=sheet_id,
            range="Users!A:E",
            valueInputOption="USER_ENTERED",
            body={"values": [[email.strip().lower(), "Free", "", 0, now.strftime("%Y-%m-%d %H:%M:%S")]]}
        ).execute()
        return True, 0, "3/3 Free Reports Left"
    except Exception:
        return True, 0, "3/3 Free Reports Left"

def increment_free_usage(email):
    service, sheet_id = get_gsheet_service()
    if not service or not sheet_id:
        return
    try:
        res = service.spreadsheets().values().get(
            spreadsheetId=sheet_id, range="Users!A:E"
        ).execute()
        rows = res.get("values", [])
        for idx, row in enumerate(rows):
            if idx == 0:
                continue
            if len(row) > 0 and row[0].strip().lower() == email.strip().lower():
                plan = row[1] if len(row) > 1 else "Free"
                if plan in ["1M", "12M"]:
                    return
                used = int(row[3]) if len(row) > 3 and str(row[3]).isdigit() else 0
                new_used = used + 1
                service.spreadsheets().values().update(
                    spreadsheetId=sheet_id,
                    range=f"Users!D{idx+1}",
                    valueInputOption="USER_ENTERED",
                    body={"values": [[new_used]]}
                ).execute()
                st.session_state["free_used_cache"] = new_used
                return
    except Exception:
        pass

def activate_pro_plan(email, plan_type, payment_id):
    service, sheet_id = get_gsheet_service()
    if not service or not sheet_id:
        return False, "Database connection unavailable."
    try:
        days = 365 if plan_type == "12M" else 30
        expiry = (datetime.now() + timedelta(days=days)).strftime("%Y-%m-%d %H:%M:%S")
        res = service.spreadsheets().values().get(
            spreadsheetId=sheet_id, range="Users!A:E"
        ).execute()
        rows = res.get("values", [])
        updated = False
        for idx, row in enumerate(rows):
            if idx == 0:
                continue
            if len(row) > 0 and row[0].strip().lower() == email.strip().lower():
                service.spreadsheets().values().update(
                    spreadsheetId=sheet_id,
                    range=f"Users!B{idx+1}:E{idx+1}",
                    valueInputOption="USER_ENTERED",
                    body={"values": [[plan_type, expiry, row[3] if len(row) > 3 else 0, payment_id]]}
                ).execute()
                updated = True
                break
        if not updated:
            service.spreadsheets().values().append(
                spreadsheetId=sheet_id,
                range="Users!A:E",
                valueInputOption="USER_ENTERED",
                body={"values": [[email.strip().lower(), plan_type, expiry, 0, payment_id]]}
            ).execute()
        st.session_state["plan_status_cache"] = f"Pro ({plan_type}) Active"
        return True, f"Pro {plan_type} Plan Activated!"
    except Exception as e:
        return False, f"Error activating plan: {e}"

def send_otp_email(receiver_email, otp_code):
    import smtplib
    from email.mime.text import MIMEText
    try:
        sender = st.secrets["SMTP_EMAIL"]
        password = st.secrets["SMTP_PASSWORD"]
        body_text = (
            f"Welcome to TrendSutra AI (1 AI • 1 India)!\n\n"
            f"Your 6-digit Login Verification Code is: {otp_code}\n\n"
            f"Valid for 10 minutes. Do not share this OTP with anyone."
        )
        msg = MIMEText(body_text)
        msg["Subject"] = f"TrendSutra AI Login OTP: {otp_code}"
        msg["From"] = sender
        msg["To"] = receiver_email
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(sender, password)
            server.sendmail(sender, receiver_email, msg.as_string())
        return True
    except Exception:
        return False

def extract_youtube_id(url):
    patterns = [
        r"(?:v=|\/)([0-9A-Za-z_-]{11}).*",
        r"youtu\.be\/([0-9A-Za-z_-]{11})",
        r"shorts\/([0-9A-Za-z_-]{11})"
    ]
    for p in patterns:
        m = re.search(p, url)
        if m:
            return m.group(1)
    return None

def fetch_youtube_metadata(video_id):
    try:
        from googleapiclient.discovery import build
        if "YOUTUBE_API_KEY" not in st.secrets:
            return None
        yt = build("youtube", "v3", developerKey=st.secrets["YOUTUBE_API_KEY"], cache_discovery=False)
        resp = yt.videos().list(part="snippet,statistics", id=video_id).execute()
        items = resp.get("items", [])
        if not items:
            return None
        snip = items[0]["snippet"]
        stats = items[0].get("statistics", {})
        return {
            "title": snip.get("title", ""),
            "channel": snip.get("channelTitle", ""),
            "description": snip.get("description", "")[:1200],
            "tags": ", ".join(snip.get("tags", [])[:15]),
            "views": stats.get("viewCount", "N/A"),
            "likes": stats.get("likeCount", "N/A"),
            "comments": stats.get("commentCount", "N/A"),
            "thumbnail": snip.get("thumbnails", {}).get("high", {}).get("url", f"https://img.youtube.com/vi/{video_id}/hqdefault.jpg")
        }
    except Exception:
        return None

def stream_gemini_response(contents, placeholder):
    client = get_gemini_client()
    if not client:
        placeholder.error("Gemini API Key missing in Secrets.")
        return ""
    last_err = None
    for model_name in FAST_MODELS:
        try:
            full_text = ""
            response = client.models.generate_content_stream(
                model=model_name,
                contents=contents
            )
            for chunk in response:
                if chunk.text:
                    full_text += chunk.text
                    placeholder.markdown(full_text + "▌")
            placeholder.markdown(full_text)
            return full_text
        except Exception as e:
            last_err = e
            continue
    placeholder.error(f"AI సర్వర్ రద్దీగా ఉంది. 5 సెకన్ల తర్వాత మళ్ళీ ప్రయత్నించండి. ({last_err})")
    return ""

# --- CUSTOM CSS WITH FULL GREEN BORDER ---
st.markdown("""
<style>
    .stApp {
        background-color: #0b0f19;
        color: #f1f5f9;
    }
    section[data-testid="stSidebar"] {
        background-color: #111827;
        border-right: 1px solid #1f2937;
    }
    .hero-box {
        background: linear-gradient(135deg, #064e3b 0%, #0f172a 55%, #1e1b4b 100%);
        border: 2px solid #10b981;
        box-shadow: 0 0 22px rgba(16, 185, 129, 0.28);
        border-radius: 14px;
        padding: 24px 20px;
        text-align: center;
        margin-bottom: 18px;
    }
    .hero-title {
        font-size: 2.1rem;
        font-weight: 800;
        color: #ffffff;
        margin: 0;
        letter-spacing: 0.5px;
    }
    .hero-sub {
        color: #cbd5e1;
        font-size: 0.98rem;
        margin-top: 6px;
        margin-bottom: 10px;
    }
    .india-badge {
        display: inline-block;
        background: rgba(16, 185, 129, 0.16);
        border: 1px solid #10b981;
        color: #6ee7b7;
        padding: 4px 14px;
        border-radius: 999px;
        font-size: 0.82rem;
        font-weight: 600;
    }
    div[data-testid="stTabs"] {
        border: 2px solid #10b981;
        box-shadow: 0 0 20px rgba(16, 185, 129, 0.22);
        border-radius: 14px;
        padding: 18px 20px;
        background-color: #0f172a;
        margin-top: 10px;
    }
    div.stButton > button {
        background: linear-gradient(90deg, #e11d48, #be123c);
        color: white;
        border: none;
        border-radius: 8px;
        font-weight: 600;
        padding: 0.5rem 1.2rem;
        transition: all 0.2s ease;
    }
    div.stButton > button:hover {
        background: linear-gradient(90deg, #f43f5e, #e11d48);
        box-shadow: 0 4px 14px rgba(225, 29, 72, 0.4);
    }
    .plan-card {
        background: #1e293b;
        border: 1px solid #334155;
        border-radius: 10px;
        padding: 12px;
        margin-bottom: 10px;
        font-size: 0.88rem;
    }
</style>
""", unsafe_allow_html=True)

# --- SESSION STATE INITIALIZATION ---
if "logged_in" not in st.session_state:
    st.session_state["logged_in"] = False
if "user_email" not in st.session_state:
    st.session_state["user_email"] = ""
if "otp_sent" not in st.session_state:
    st.session_state["otp_sent"] = False
if "generated_otp" not in st.session_state:
    st.session_state["generated_otp"] = ""
if "last_report" not in st.session_state:
    st.session_state["last_report"] = ""
if "last_detected_lang" not in st.session_state:
    st.session_state["last_detected_lang"] = ""

# --- SIDEBAR ---
with st.sidebar:
    st.markdown("### ⚙️ Settings")
    selected_lang = st.selectbox("🔍 Search Language (A-Z):", LANGUAGES, index=0)
    audience_scope = st.radio("Audience:", ["Regional", "Global", "Both"], horizontal=True, index=0)

    st.markdown("---")
    st.markdown("### 💎 Pro Plans")

    if st.session_state["logged_in"]:
        if "plan_status_cache" not in st.session_state:
            allowed, used, status_label = get_user_access_status(st.session_state["user_email"])
            st.session_state["plan_status_cache"] = status_label
            st.session_state["free_used_cache"] = used
        st.info(f"🎁 {st.session_state['plan_status_cache']}")
    else:
        st.info("🎁 3 Free Reports on Login")

    rzp_12m = st.secrets.get("RAZORPAY_12M_LINK", "https://rzp.io/rzp/trendsutra12m")
    rzp_1m = st.secrets.get("RAZORPAY_1M_LINK", "https://rzp.io/rzp/trendsutra1m")

    st.markdown(f"""
    <div class="plan-card">
        • <b>12 Months (Best Value): ₹1,000</b> 👉 <a href="{rzp_12m}" target="_blank" style="color:#38bdf8;">Pay ₹1,000</a><br>
        • <b>1 Month: ₹100</b> 👉 <a href="{rzp_1m}" target="_blank" style="color:#38bdf8;">Pay ₹100</a>
    </div>
    """, unsafe_allow_html=True)

    plan_choice = st.radio("Select Paid Plan:", ["12M (₹1,000)", "1M (₹100)"], horizontal=True, index=0)
    payment_id = st.text_input("Paste Payment ID (pay_...)", placeholder="pay_xxxxxxxxxxxxxx")
    if st.button("Activate Pro Plan ✅", use_container_width=True):
        if not st.session_state["logged_in"]:
            st.warning("Please login first.")
        elif not payment_id.strip().startswith("pay_"):
            st.error("Valid Razorpay Payment ID (starts with pay_) ఇవ్వండి.")
        else:
            p_code = "12M" if "12M" in plan_choice else "1M"
            ok, msg = activate_pro_plan(st.session_state["user_email"], p_code, payment_id.strip())
            if ok:
                st.success(msg)
            else:
                st.error(msg)

# --- HERO HEADER ---
st.markdown("""
<div class="hero-box">
    <div class="hero-title">📈 TrendSutra AI</div>
    <div class="hero-sub">A to Z Growth Analyzer, Viral Script & Thumbnail AI for Creators</div>
    <div class="india-badge">🇮🇳 1 AI • 1 India — Supports All 22 Indian Official Languages + Bhojpuri</div>
</div>
""", unsafe_allow_html=True)

# --- LOGIN GATE ---
if not st.session_state["logged_in"]:
    col_l1, col_l2, col_l3 = st.columns([1, 2, 1])
    with col_l2:
        st.markdown("#### 🔐 Creator Login (Email OTP)")
        email_input = st.text_input("Enter your Gmail / Email:", placeholder="creator@gmail.com")
        if st.button("Send 6-Digit OTP 📩", use_container_width=True):
            if "@" in email_input and "." in email_input:
                otp = str(random.randint(100000, 999999))
                if send_otp_email(email_input.strip(), otp):
                    st.session_state["generated_otp"] = otp
                    st.session_state["user_email"] = email_input.strip()
                    st.session_state["otp_sent"] = True
                    st.success("OTP sent to your email! Check Inbox / Spam.")
                else:
                    st.error("Failed to send OTP. Check SMTP secrets.")
            else:
                st.warning("Please enter a valid email address.")

        if st.session_state["otp_sent"]:
            otp_entered = st.text_input("Enter 6-Digit OTP:", max_chars=6)
            if st.button("Verify & Login 🚀", use_container_width=True):
                if otp_entered.strip() == st.session_state["generated_otp"]:
                    st.session_state["logged_in"] = True
                    st.rerun()
                else:
                    st.error("Invalid OTP. Please try again.")
    st.stop()

# --- LOGGED IN BAR ---
top_c1, top_c2 = st.columns([4, 1])
with top_c1:
    st.markdown(f"👤 Logged in as **{st.session_state['user_email']}** | 🎁 **{st.session_state.get('plan_status_cache', '3/3 Free Reports Left')}**")
with top_c2:
    if st.button("Logout", use_container_width=True):
        for k in ["logged_in", "user_email", "otp_sent", "generated_otp", "plan_status_cache", "free_used_cache", "last_report", "last_detected_lang"]:
            if k in st.session_state:
                del st.session_state[k]
        st.rerun()

def check_quota_before_run():
    allowed, used, status_label = get_user_access_status(st.session_state["user_email"])
    st.session_state["plan_status_cache"] = status_label
    if not allowed:
        st.error("⚠️ మీ 3 ఉచిత రిపోర్ట్‌లు పూర్తయ్యాయి. అన్‌లిమిటెడ్ రిపోర్ట్‌ల కోసం ఎడమవైపు Pro Plan యాక్టివేట్ చేసుకోండి.")
        return False
    return True

def get_strict_language_instruction(lang_choice):
    if lang_choice == "Auto-Detect Video Language":
        return (
            "CRITICAL LANGUAGE RULE: Detect the exact primary spoken/written language of the input video/topic. "
            "Write 100% of the ENTIRE report—including ALL section headings, bullet points, explanations, and tips—STRICTLY in that detected language and its native script! "
            "Do NOT mix English headings or English sentences unless technical terms are unavoidable."
        )
    else:
        return (
            f"CRITICAL LANGUAGE RULE: Write 100% of the ENTIRE response—including ALL section headings, subheadings, bullet points, explanations, and recommendations—STRICTLY in {lang_choice} (using native {lang_choice} script). "
            f"Even if the video title or input is in another language, translate and write EVERY SINGLE WORD of your output in {lang_choice} ONLY. Do NOT write English headings or English paragraphs."
        )

# --- MAIN 5 TABS ---
tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "📺 YouTube Analyzer",
    "📸 Instagram Reels",
    "🎵 TikTok Analyzer",
    "✍️ Viral Script Generator",
    "🖼️ AI Thumbnail Checker & Scorer"
])

# === TAB 1: YOUTUBE ANALYZER ===
with tab1:
    yt_url = st.text_input("Paste YouTube Video or Shorts URL:", placeholder="https://youtu.be/...", label_visibility="collapsed")
    if st.button("Generate Growth Report 🔍", key="yt_btn"):
        if not yt_url.strip():
            st.warning("Please paste a valid YouTube link.")
        elif check_quota_before_run():
            vid_id = extract_youtube_id(yt_url.strip())
            meta = fetch_youtube_metadata(vid_id) if vid_id else None
            lang_rule = get_strict_language_instruction(selected_lang)

            context_block = f"Video URL: {yt_url.strip()}\n"
            if meta:
                context_block += (
                    f"Title: {meta['title']}\nChannel: {meta['channel']}\n"
                    f"Views: {meta['views']} | Likes: {meta['likes']} | Comments: {meta['comments']}\n"
                    f"Tags: {meta['tags']}\nDescription: {meta['description']}\n"
                )

            prompt = f"""
You are TrendSutra AI, an expert YouTube Growth Strategist for Indian & Global creators.
Target Audience Scope: {audience_scope}
Selected Language Preference: {selected_lang}

{lang_rule}

Analyze this YouTube video and provide a crisp, high-impact A-to-Z Growth Report:
{context_block}

Structure the report with these 5 numbered sections (translate the section headings too into the target language!):
1. Video Story Recap & Creator Appreciation
2. Viral Hook & Retention Breakdown (First 3-10 seconds analysis)
3. Audience Psychology & Why It Works ({audience_scope} perspective)
4. SEO, Title & Hashtag Upgrades (3 better title ideas + high-reach tags)
5. Actionable Next Video Blueprint (What the creator should make next to multiply views)
"""
            report_box = st.empty()
            result = stream_gemini_response(prompt, report_box)
            if result:
                st.session_state["last_report"] = result
                increment_free_usage(st.session_state["user_email"])
                st.success("✅ Report Ready!")

# === TAB 2: INSTAGRAM REELS ===
with tab2:
    ig_url = st.text_input("Paste Instagram Reel URL or Topic:", placeholder="https://www.instagram.com/reel/...", key="ig_in")
    if st.button("Analyze Instagram Reel 🔍", key="ig_btn"):
        if not ig_url.strip():
            st.warning("Please paste an Instagram Reel link or describe the Reel.")
        elif check_quota_before_run():
            lang_rule = get_strict_language_instruction(selected_lang)
            prompt = f"""
You are TrendSutra AI, an expert Instagram Reels Growth Strategist.
Audience: {audience_scope} | Language: {selected_lang}

{lang_rule}

Analyze this Instagram Reel link/concept: {ig_url.strip()}
Provide a crisp 5-part report (with ALL headings and content strictly in the target language):
1. Reel Concept & Virality Score (0-100)
2. First 3-Second Visual & Audio Hook Analysis
3. Shareability & Save Triggers (Why users send this to friends)
4. Caption & Trending Hashtag Strategy
5. Step-by-Step Remake Formula for Higher Reach
"""
            report_box = st.empty()
            result = stream_gemini_response(prompt, report_box)
            if result:
                st.session_state["last_report"] = result
                increment_free_usage(st.session_state["user_email"])
                st.success("✅ Report Ready!")

# === TAB 3: TIKTOK ANALYZER ===
with tab3:
    tt_url = st.text_input("Paste TikTok Video URL or Concept:", placeholder="https://www.tiktok.com/@user/video/...", key="tt_in")
    if st.button("Analyze TikTok Video 🔍", key="tt_btn"):
        if not tt_url.strip():
            st.warning("Please paste a TikTok video link or topic.")
        elif check_quota_before_run():
            lang_rule = get_strict_language_instruction(selected_lang)
            prompt = f"""
You are TrendSutra AI, an expert Short-Form Video & TikTok Strategist.
Audience: {audience_scope} | Language: {selected_lang}

{lang_rule}

Analyze this TikTok video link/concept: {tt_url.strip()}
Provide a crisp 5-part report (with ALL headings and content strictly in the target language):
1. Content Summary & Pacing Score
2. Scroll-Stopping Hook & Loop Technique
3. Sound, Text-Overlay & Editing Secrets
4. Comment-Bait & Engagement Triggers
5. Indian Regional Adaptation Idea (How to recreate this for YouTube Shorts / Reels)
"""
            report_box = st.empty()
            result = stream_gemini_response(prompt, report_box)
            if result:
                st.session_state["last_report"] = result
                increment_free_usage(st.session_state["user_email"])
                st.success("✅ Report Ready!")

# === TAB 4: VIRAL SCRIPT GENERATOR ===
with tab4:
    sc_col1, sc_col2, sc_col3 = st.columns([2, 1, 1])
    with sc_col1:
        script_topic = st.text_input("Video Topic or Reference Link:", placeholder="e.g., Best AI tools for students / paste viral link")
    with sc_col2:
        script_platform = st.selectbox("Platform:", ["YouTube Shorts (60s)", "Instagram Reels (45s)", "YouTube Long Video (5-8 min)"])
    with sc_col3:
        script_tone = st.selectbox("Tone / Style:", ["High Energy & Fast", "Storytelling & Emotional", "Funny & Relatable", "Educational & Crisp"])

    if st.button("Generate Viral Script ✍️", key="script_btn"):
        if not script_topic.strip():
            st.warning("Please enter a topic or reference link.")
        elif check_quota_before_run():
            target_script_lang = "Telugu" if selected_lang == "Auto-Detect Video Language" else selected_lang
            lang_rule = get_strict_language_instruction(target_script_lang)
            prompt = f"""
You are TrendSutra AI, India's top Viral Scriptwriter.
Topic/Reference: {script_topic.strip()}
Platform: {script_platform}
Tone: {script_tone}
Audience Scope: {audience_scope}

{lang_rule}

Write a complete, ready-to-shoot viral script (with ALL headings, cues, and dialogues strictly in {target_script_lang}):
1. 3 Scroll-Stopping Viral Hooks (0-3 Seconds)
2. Second-by-Second Shooting Script (Voiceover + Visual/B-Roll Cues)
3. High-Engagement Call to Action (CTA)
4. Suggested BGM Mood, Sound Effects & Title/Hashtags
"""
            report_box = st.empty()
            result = stream_gemini_response(prompt, report_box)
            if result:
                st.session_state["last_report"] = result
                increment_free_usage(st.session_state["user_email"])
                st.success("✅ Viral Script Ready!")

# === TAB 5: AI THUMBNAIL CHECKER & SCORER ===
with tab5:
    th_col1, th_col2 = st.columns(2)
    with th_col1:
        uploaded_thumb = st.file_uploader("Upload Thumbnail Image (JPG/PNG):", type=["jpg", "jpeg", "png"])
    with th_col2:
        thumb_yt_url = st.text_input("OR Paste YouTube Video Link to Check Thumbnail:", placeholder="https://youtu.be/...")

    if st.button("Check Thumbnail CTR Score 🖼️", key="thumb_btn"):
        if not uploaded_thumb and not thumb_yt_url.strip():
            st.warning("Please upload a thumbnail image OR paste a YouTube link.")
        elif check_quota_before_run():
            from PIL import Image
            import urllib.request
            import io

            img_obj = None
            if uploaded_thumb is not None:
                img_obj = Image.open(uploaded_thumb)
            elif thumb_yt_url.strip():
                vid_id = extract_youtube_id(thumb_yt_url.strip())
                if vid_id:
                    try:
                        t_url = f"https://img.youtube.com/vi/{vid_id}/hqdefault.jpg"
                        req = urllib.request.urlopen(t_url, timeout=8)
                        img_obj = Image.open(io.BytesIO(req.read()))
                    except Exception:
                        st.error("Could not fetch thumbnail from YouTube link.")

            if img_obj is not None:
                st.image(img_obj, caption="Analyzed Thumbnail", width=360)
                target_thumb_lang = "Telugu" if selected_lang == "Auto-Detect Video Language" else selected_lang
                lang_rule = get_strict_language_instruction(target_thumb_lang)
                prompt = f"""
You are TrendSutra AI, a YouTube CTR & Thumbnail Design Expert.
Audience: {audience_scope}

{lang_rule}

Analyze this YouTube thumbnail image and provide a detailed CTR audit (ALL headings and text strictly in {target_thumb_lang}):
1. Overall CTR Score (0-100) & First Impression Verdict
2. Mobile Screen Readability Check (Text size, word count, font clarity)
3. Color Contrast, Lighting & Face Emotion Analysis
4. Curiosity Gap & Click Psychology
5. Top 3 Exact Fixes to Double the Click-Through Rate (CTR)
"""
                report_box = st.empty()
                result = stream_gemini_response([prompt, img_obj], report_box)
                if result:
                    st.session_state["last_report"] = result
                    increment_free_usage(st.session_state["user_email"])
                    st.success("✅ Thumbnail Audit Complete!")

# --- SINGLE DOWNLOAD BUTTON AT BOTTOM (NO DUPLICATE) ---
if st.session_state.get("last_report"):
    st.markdown("---")
    st.download_button(
        label="📥 Download Complete Report (.txt)",
        data=st.session_state["last_report"],
        file_name=f"TrendSutra_Report_{datetime.now().strftime('%Y%m%d_%H%M')}.txt",
        mime="text/plain"
    )
