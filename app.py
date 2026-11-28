import streamlit as st
import re
import os
import json
import time
import random
from datetime import datetime, timedelta

# ---------------------------------------------------------
# 1. PAGE CONFIG & CUSTOM CSS (FULL GREEN BORDER + DARK UI)
# ---------------------------------------------------------
st.set_page_config(
    page_title="TrendSutra AI — 1 AI • 1 India",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
<style>
    /* Main Background */
    .stApp {
        background-color: #0b0f19;
        color: #f1f5f9;
    }
    section[data-testid="stSidebar"] {
        background-color: #111827;
        border-right: 1px solid #1f2937;
    }

    /* Header Banner with Green Border */
    .hero-banner {
        background: linear-gradient(135deg, #06281e 0%, #0f172a 55%, #06281e 100%);
        border: 2px solid #10b981;
        box-shadow: 0 0 22px rgba(16, 185, 129, 0.28);
        border-radius: 16px;
        padding: 24px 20px;
        text-align: center;
        margin-bottom: 18px;
    }
    .hero-title {
        font-size: 2.2rem;
        font-weight: 800;
        color: #ffffff;
        margin: 0;
        letter-spacing: -0.5px;
    }
    .hero-subtitle {
        font-size: 1.02rem;
        color: #cbd5e1;
        margin-top: 6px;
        margin-bottom: 12px;
    }
    .hero-badge {
        display: inline-block;
        background: rgba(16, 185, 129, 0.16);
        border: 1px solid #10b981;
        color: #34d399;
        padding: 4px 14px;
        border-radius: 999px;
        font-size: 0.82rem;
        font-weight: 600;
    }

    /* Full Green Border Around Main Tabs Container */
    div[data-testid="stTabs"] {
        border: 2px solid #10b981 !important;
        box-shadow: 0 0 20px rgba(16, 185, 129, 0.22) !important;
        border-radius: 16px !important;
        padding: 18px 20px 24px 20px !important;
        background-color: #0f172a !important;
        margin-top: 10px !important;
    }

    /* Login Card */
    .login-box {
        background-color: #111827;
        border: 2px solid #10b981;
        box-shadow: 0 0 18px rgba(16, 185, 129, 0.2);
        border-radius: 16px;
        padding: 26px;
        max-width: 520px;
        margin: 18px auto;
    }

    /* Primary Red/Coral Action Buttons */
    div.stButton > button[kind="primary"] {
        background: linear-gradient(90deg, #ef4444 0%, #dc2626 100%) !important;
        color: #ffffff !important;
        border: none !important;
        border-radius: 10px !important;
        font-weight: 700 !important;
        padding: 0.55rem 1.2rem !important;
        transition: all 0.2s ease !important;
    }
    div.stButton > button[kind="primary"]:hover {
        transform: translateY(-1px);
        box-shadow: 0 4px 14px rgba(239, 68, 68, 0.4);
    }

    /* Plan Card in Sidebar */
    .plan-box {
        background-color: #1e293b;
        border: 1px solid #334155;
        border-radius: 12px;
        padding: 12px 14px;
        margin-bottom: 12px;
        font-size: 0.9rem;
    }
    .plan-box a {
        color: #38bdf8;
        text-decoration: underline;
        font-weight: 600;
    }
    .status-pill {
        background-color: #1e293b;
        border: 1px solid #334155;
        border-radius: 10px;
        padding: 8px 14px;
        font-size: 0.88rem;
        color: #e2e8f0;
        display: inline-block;
    }
</style>
""", unsafe_allow_html=True)

# ---------------------------------------------------------
# 2. LANGUAGES (22 SCHEDULED INDIAN + BHOJPURI + AUTO)
# ---------------------------------------------------------
LANGUAGES = [
    "Auto-Detect Video Language",
    "Telugu (తెలుగు)",
    "Hindi (हिन्दी)",
    "Tamil (தமிழ்)",
    "Kannada (ಕನ್ನಡ)",
    "Malayalam (മലയാളം)",
    "Marathi (मराठी)",
    "Bengali (বাংলা)",
    "Gujarati (ગુજરાતી)",
    "Punjabi (ਪੰਜਾਬੀ)",
    "Odia (ଓଡ଼ିଆ)",
    "Urdu (اردو)",
    "Assamese (অসমীয়া)",
    "Bhojpuri (भोजपुरी)",
    "Maithili (मैथिली)",
    "Santali (ᱥᱟᱱᱛᱟᱲᱤ)",
    "Kashmiri (कॉशुर / کٲشُر)",
    "Nepali (नेपाली)",
    "Konkani (कोंकणी)",
    "Sindhi (سنڌي)",
    "Dogri (डोगरी)",
    "Manipuri (মৈতৈলোন্)",
    "Bodo (बर')",
    "Sanskrit (संस्कृतम्)",
    "English"
]

FAST_MODELS = [
    "gemini-3.5-flash-lite",
    "gemini-3.5-flash",
    "gemini-3-flash-preview"
]

# ---------------------------------------------------------
# 3. SECRETS & LAZY CLIENT HELPERS
# ---------------------------------------------------------
def get_secret(keys_list, default=""):
    for k in keys_list:
        try:
            if k in st.secrets and st.secrets[k]:
                return str(st.secrets[k]).strip()
        except Exception:
            pass
        val = os.environ.get(k, "")
        if val:
            return val.strip()
    return default

def get_gemini_keys():
    keys = []
    for k_name in ["GEMINI_API_KEY", "GEMINI_API_KEY_1", "GEMINI_API_KEY_2", "GOOGLE_API_KEY"]:
        val = get_secret([k_name])
        if val and val not in keys:
            keys.append(val)
    return keys

@st.cache_resource(show_spinner=False)
def get_genai_client(api_key):
    from google import genai
    return genai.Client(api_key=api_key)

# ---------------------------------------------------------
# 4. EMAIL OTP SENDER (ROBUST SECRET LOOKUP)
# ---------------------------------------------------------
def send_otp_email(receiver_email, otp_code):
    import smtplib
    from email.mime.text import MIMEText
    from email.mime.multipart import MIMEMultipart

    smtp_user = get_secret(["SMTP_EMAIL", "SENDER_EMAIL", "EMAIL_USER", "GMAIL_USER", "SMTP_USER"])
    smtp_pass = get_secret(["SMTP_PASSWORD", "SENDER_PASSWORD", "EMAIL_PASSWORD", "GMAIL_APP_PASSWORD", "SMTP_PASS"])
    smtp_server = get_secret(["SMTP_SERVER", "SMTP_HOST"], "smtp.gmail.com")
    smtp_port = int(get_secret(["SMTP_PORT"], "587"))

    if not smtp_user or not smtp_pass:
        return False, "SMTP secrets (SMTP_EMAIL / SMTP_PASSWORD) not found in Streamlit Secrets."

    try:
        msg = MIMEMultipart()
        msg["From"] = f"TrendSutra AI <{smtp_user}>"
        msg["To"] = receiver_email
        msg["Subject"] = f"{otp_code} is your TrendSutra AI Login OTP"

        body = (
            f"Welcome to TrendSutra AI (1 AI • 1 India)!\n\n"
            f"Your 6-digit verification code is: {otp_code}\n\n"
            f"This code is valid for 10 minutes. Do not share it with anyone.\n\n"
            f"— Team TrendSutra AI"
        )
        msg.attach(MIMEText(body, "plain", "utf-8"))

        server = smtplib.SMTP(smtp_server, smtp_port, timeout=15)
        server.starttls()
        server.login(smtp_user, smtp_pass)
        server.sendmail(smtp_user, receiver_email, msg.as_string())
        server.quit()
        return True, "OTP Sent!"
    except Exception as e:
        return False, f"SMTP Error: {str(e)}"

# ---------------------------------------------------------
# 5. GOOGLE SHEETS USER & SUBSCRIPTION TRACKING (CACHED)
# ---------------------------------------------------------
@st.cache_resource(show_spinner=False)
def get_gsheet_service():
    try:
        from google.oauth2.service_account import Credentials
        from googleapiclient.discovery import build

        if "gcp_service_account" in st.secrets:
            creds_dict = dict(st.secrets["gcp_service_account"])
        elif "GOOGLE_SERVICE_ACCOUNT_JSON" in st.secrets:
            creds_dict = json.loads(st.secrets["GOOGLE_SERVICE_ACCOUNT_JSON"])
        else:
            return None

        scopes = ["https://www.googleapis.com/auth/spreadsheets"]
        creds = Credentials.from_service_account_info(creds_dict, scopes=scopes)
        return build("sheets", "v4", credentials=creds)
    except Exception:
        return None

def get_user_usage_and_plan(email):
    cache_key = f"usage_cache_{email}"
    if cache_key in st.session_state:
        return st.session_state[cache_key]

    sheet_id = get_secret(["GOOGLE_SHEET_ID", "SHEET_ID", "SPREADSHEET_ID"])
    service = get_gsheet_service()

    if not sheet_id or not service:
        res = {"used": st.session_state.get(f"local_used_{email}", 0), "is_pro": False, "plan": "Free"}
        st.session_state[cache_key] = res
        return res

    try:
        sheet = service.spreadsheets()
        result = sheet.values().get(spreadsheetId=sheet_id, range="A:E").execute()
        rows = result.get("values", [])

        used_count = 0
        is_pro = False
        plan_name = "Free"

        for row in rows:
            if len(row) >= 1 and row[0].strip().lower() == email.strip().lower():
                if len(row) >= 2 and row[1].isdigit():
                    used_count = max(used_count, int(row[1]))
                if len(row) >= 3 and row[2].strip().lower() in ["pro", "active", "paid", "12m", "1m"]:
                    is_pro = True
                    plan_name = row[2].strip()

        res = {"used": used_count, "is_pro": is_pro, "plan": plan_name}
        st.session_state[cache_key] = res
        return res
    except Exception:
        res = {"used": st.session_state.get(f"local_used_{email}", 0), "is_pro": False, "plan": "Free"}
        st.session_state[cache_key] = res
        return res

def increment_user_usage(email):
    cache_key = f"usage_cache_{email}"
    info = get_user_usage_and_plan(email)
    new_used = info["used"] + 1
    st.session_state[f"local_used_{email}"] = new_used
    st.session_state[cache_key] = {"used": new_used, "is_pro": info["is_pro"], "plan": info["plan"]}

    sheet_id = get_secret(["GOOGLE_SHEET_ID", "SHEET_ID", "SPREADSHEET_ID"])
    service = get_gsheet_service()
    if not sheet_id or not service:
        return

    try:
        sheet = service.spreadsheets()
        result = sheet.values().get(spreadsheetId=sheet_id, range="A:E").execute()
        rows = result.get("values", [])
        row_idx = None
        for idx, row in enumerate(rows):
            if len(row) >= 1 and row[0].strip().lower() == email.strip().lower():
                row_idx = idx + 1
                break

        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        if row_idx:
            sheet.values().update(
                spreadsheetId=sheet_id,
                range=f"A{row_idx}:D{row_idx}",
                valueInputOption="USER_ENTERED",
                body={"values": [[email, str(new_used), info["plan"], now_str]]}
            ).execute()
        else:
            sheet.values().append(
                spreadsheetId=sheet_id,
                range="A:D",
                valueInputOption="USER_ENTERED",
                body={"values": [[email, str(new_used), "Free", now_str]]}
            ).execute()
    except Exception:
        pass

def activate_pro_plan(email, payment_id, selected_plan):
    sheet_id = get_secret(["GOOGLE_SHEET_ID", "SHEET_ID", "SPREADSHEET_ID"])
    service = get_gsheet_service()
    cache_key = f"usage_cache_{email}"
    info = get_user_usage_and_plan(email)

    st.session_state[cache_key] = {"used": info["used"], "is_pro": True, "plan": selected_plan}

    if not sheet_id or not service:
        return True

    try:
        sheet = service.spreadsheets()
        result = sheet.values().get(spreadsheetId=sheet_id, range="A:E").execute()
        rows = result.get("values", [])
        row_idx = None
        for idx, row in enumerate(rows):
            if len(row) >= 1 and row[0].strip().lower() == email.strip().lower():
                row_idx = idx + 1
                break

        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        if row_idx:
            sheet.values().update(
                spreadsheetId=sheet_id,
                range=f"A{row_idx}:E{row_idx}",
                valueInputOption="USER_ENTERED",
                body={"values": [[email, str(info["used"]), f"Pro ({selected_plan})", now_str, payment_id]]}
            ).execute()
        else:
            sheet.values().append(
                spreadsheetId=sheet_id,
                range="A:E",
                valueInputOption="USER_ENTERED",
                body={"values": [[email, "0", f"Pro ({selected_plan})", now_str, payment_id]]}
            ).execute()
        return True
    except Exception:
        return True

# ---------------------------------------------------------
# 6. VIDEO DATA FETCHERS (YOUTUBE / INSTAGRAM / TIKTOK)
# ---------------------------------------------------------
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
    yt_key = get_secret(["YOUTUBE_API_KEY", "YT_API_KEY"])
    if not yt_key:
        return {"title": f"YouTube Video ({video_id})", "description": "", "channel": "", "views": "N/A", "likes": "N/A", "comments": []}

    try:
        from googleapiclient.discovery import build
        yt = build("youtube", "v3", developerKey=yt_key)
        resp = yt.videos().list(part="snippet,statistics", id=video_id).execute()
        items = resp.get("items", [])
        if not items:
            return {"title": f"YouTube Video ({video_id})", "description": "", "channel": "", "views": "N/A", "likes": "N/A", "comments": []}

        snippet = items[0]["snippet"]
        stats = items[0].get("statistics", {})

        top_comments = []
        try:
            c_resp = yt.commentThreads().list(
                part="snippet", videoId=video_id, maxResults=15, order="relevance"
            ).execute()
            for c_item in c_resp.get("items", []):
                txt = c_item["snippet"]["topLevelComment"]["snippet"]["textDisplay"]
                top_comments.append(txt[:180])
        except Exception:
            pass

        return {
            "title": snippet.get("title", ""),
            "description": snippet.get("description", "")[:1000],
            "channel": snippet.get("channelTitle", ""),
            "tags": ", ".join(snippet.get("tags", [])[:15]),
            "views": stats.get("viewCount", "N/A"),
            "likes": stats.get("likeCount", "N/A"),
            "comment_count": stats.get("commentCount", "N/A"),
            "comments": top_comments
        }
    except Exception:
        return {"title": f"YouTube Video ({video_id})", "description": "", "channel": "", "views": "N/A", "likes": "N/A", "comments": []}

def fetch_social_metadata(url, platform):
    rapid_key = get_secret(["RAPIDAPI_KEY"])
    if not rapid_key:
        return {"url": url, "platform": platform, "note": "Analyze directly from URL structure and platform trends."}

    try:
        import urllib.request
        import urllib.parse
        if platform == "Instagram":
            host = get_secret(["IG_RAPIDAPI_HOST"], "instagram-scraper-api2.p.rapidapi.com")
            endpoint = f"https://{host}/v1/post_info?code_or_id_or_url={urllib.parse.quote(url)}"
        else:
            host = get_secret(["TIKTOK_RAPIDAPI_HOST"], "tiktok-scraper7.p.rapidapi.com")
            endpoint = f"https://{host}/?url={urllib.parse.quote(url)}"

        req = urllib.request.Request(endpoint, headers={
            "x-rapidapi-key": rapid_key,
            "x-rapidapi-host": host
        })
        with urllib.request.urlopen(req, timeout=10) as response:
            raw = response.read().decode("utf-8")[:2500]
            return {"url": url, "platform": platform, "raw_data": raw}
    except Exception:
        return {"url": url, "platform": platform, "note": "Public link provided for AI growth breakdown."}

# ---------------------------------------------------------
# 7. GEMINI AI GENERATOR WITH AUTO-KEY & MODEL ROTATION
# ---------------------------------------------------------
def run_gemini_generation(prompt_text, image_obj=None):
    keys = get_gemini_keys()
    if not keys:
        return None, "Gemini API Key missing in Secrets."

    last_err = ""
    for api_key in keys:
        client = get_genai_client(api_key)
        for model_name in FAST_MODELS:
            try:
                contents = [prompt_text, image_obj] if image_obj is not None else prompt_text
                response = client.models.generate_content(
                    model=model_name,
                    contents=contents
                )
                if response and response.text:
                    return response.text, None
            except Exception as e:
                last_err = str(e)
                continue

    return None, f"AI సర్వర్ రద్దీగా ఉంది. 5 సెకన్ల తర్వాత మళ్ళీ ప్రయత్నించండి. ({last_err})"

# ---------------------------------------------------------
# 8. SESSION STATE INITIALIZATION
# ---------------------------------------------------------
if "user_email" not in st.session_state:
    st.session_state["user_email"] = ""
if "otp_sent" not in st.session_state:
    st.session_state["otp_sent"] = False
if "generated_otp" not in st.session_state:
    st.session_state["generated_otp"] = ""
if "pending_email" not in st.session_state:
    st.session_state["pending_email"] = ""

# Single active report states (prevents duplicate rendering)
if "yt_report" not in st.session_state:
    st.session_state["yt_report"] = ""
if "ig_report" not in st.session_state:
    st.session_state["ig_report"] = ""
if "tt_report" not in st.session_state:
    st.session_state["tt_report"] = ""
if "script_report" not in st.session_state:
    st.session_state["script_report"] = ""
if "thumb_report" not in st.session_state:
    st.session_state["thumb_report"] = ""

# ---------------------------------------------------------
# 9. SIDEBAR (SETTINGS + 12 MONTHS FIRST PRO PLANS)
# ---------------------------------------------------------
with st.sidebar:
    st.markdown("### ⚙️ Settings")
    selected_lang = st.selectbox(
        "🔍 Search Language (A–Z):",
        LANGUAGES,
        index=0
    )

    audience_focus = st.radio(
        "Audience:",
        ["Regional", "Global", "Both"],
        index=0,
        horizontal=True
    )

    st.markdown("---")
    st.markdown("### 💎 Pro Plans")

    user_email = st.session_state["user_email"]
    if user_email:
        u_info = get_user_usage_and_plan(user_email)
        remaining = max(0, 3 - u_info["used"])
        if u_info["is_pro"]:
            st.success(f"👑 Active Plan: {u_info['plan']} (Unlimited)")
        else:
            st.info(f"🎁 {remaining}/3 Free Reports Left")
    else:
        st.info("🎁 3 Free Reports on Login")

    # 12 Months First, 1 Month Second
    st.markdown("""
    <div class="plan-box">
        • <b>12 Months (Best Value): ₹1,000</b> 👉 <a href="https://razorpay.me/@trendsutra" target="_blank">Pay ₹1,000</a><br><br>
        • <b>1 Month: ₹100</b> 👉 <a href="https://razorpay.me/@trendsutra" target="_blank">Pay ₹100</a>
    </div>
    """, unsafe_allow_html=True)

    plan_choice = st.radio(
        "Select Paid Plan:",
        ["12M (₹1,000)", "1M (₹100)"],
        index=0,
        horizontal=True
    )

    pay_id = st.text_input("Paste Payment ID (pay_...)", placeholder="pay_xxxxxxxxxxxxxx")
    if st.button("Activate Pro Plan ✅", use_container_width=True):
        if not user_email:
            st.warning("Please login first to activate Pro.")
        elif not pay_id.strip().startswith("pay_"):
            st.error("Enter a valid Razorpay Payment ID starting with pay_")
        else:
            activate_pro_plan(user_email, pay_id.strip(), plan_choice)
            st.success("🎉 Pro Plan Activated! Enjoy Unlimited Reports.")
            st.rerun()

# ---------------------------------------------------------
# 10. HERO BANNER (GREEN BORDER)
# ---------------------------------------------------------
st.markdown("""
<div class="hero-banner">
    <h1 class="hero-title">📈 TrendSutra AI</h1>
    <div class="hero-subtitle">A to Z Growth Analyzer, Viral Script & Thumbnail AI for Creators</div>
    <div class="hero-badge">🇮🇳 1 AI • 1 India — Supports All 22 Indian Official Languages + Bhojpuri</div>
</div>
""", unsafe_allow_html=True)

# ---------------------------------------------------------
# 11. CREATOR LOGIN (EMAIL OTP) OR LOGGED-IN BAR
# ---------------------------------------------------------
if not st.session_state["user_email"]:
    st.markdown('<div class="login-box">', unsafe_allow_html=True)
    st.markdown("### 🔐 Creator Login (Email OTP)")
    email_input = st.text_input("Enter your Gmail / Email:", placeholder="yourname@gmail.com")

    if st.button("Send 6-Digit OTP 📩", type="primary", use_container_width=True):
        if "@" not in email_input or "." not in email_input:
            st.error("Please enter a valid email address.")
        else:
            otp = str(random.randint(100000, 999999))
            ok, msg = send_otp_email(email_input.strip(), otp)
            if ok:
                st.session_state["otp_sent"] = True
                st.session_state["generated_otp"] = otp
                st.session_state["pending_email"] = email_input.strip()
                st.success(f"6-Digit OTP sent to {email_input.strip()}! Check Inbox/Spam.")
            else:
                st.error(f"Failed to send OTP: {msg}")

    if st.session_state["otp_sent"]:
        otp_entered = st.text_input("Enter 6-Digit OTP:", max_chars=6, placeholder="123456")
        if st.button("Verify & Login 🚀", type="primary", use_container_width=True):
            if otp_entered.strip() == st.session_state["generated_otp"]:
                st.session_state["user_email"] = st.session_state["pending_email"]
                st.session_state["otp_sent"] = False
                st.session_state["generated_otp"] = ""
                st.rerun()
            else:
                st.error("Invalid OTP. Please check and try again.")
    st.markdown('</div>', unsafe_allow_html=True)
    st.stop()

# Logged-in Top Bar
u_info = get_user_usage_and_plan(st.session_state["user_email"])
remaining_reports = "Unlimited (Pro)" if u_info["is_pro"] else f"{max(0, 3 - u_info['used'])}/3 Free Reports Left"

col_info, col_logout = st.columns([5, 1])
with col_info:
    st.markdown(
        f'<div class="status-pill">👤 Logged in as <b>{st.session_state["user_email"]}</b> &nbsp;|&nbsp; 🎯 <b>{remaining_reports}</b></div>',
        unsafe_allow_html=True
    )
with col_logout:
    if st.button("Logout", use_container_width=True):
        st.session_state["user_email"] = ""
        st.session_state["yt_report"] = ""
        st.session_state["ig_report"] = ""
        st.session_state["tt_report"] = ""
        st.session_state["script_report"] = ""
        st.session_state["thumb_report"] = ""
        st.rerun()

# Helper to check quota
def can_generate_report():
    info = get_user_usage_and_plan(st.session_state["user_email"])
    if info["is_pro"] or info["used"] < 3:
        return True
    st.error("⚠️ మీ 3 ఉచిత రిపోర్ట్‌లు పూర్తయ్యాయి. అన్‌లిమిటెడ్ యాక్సెస్ కోసం ఎడమవైపు Pro Plan యాక్టివేట్ చేసుకోండి.")
    return False

# Helper for strict language instruction
def build_language_directive(lang_choice):
    if lang_choice == "Auto-Detect Video Language":
        return (
            "CRITICAL LANGUAGE RULE: First detect the primary spoken/written language of the video/input. "
            "Write the ENTIRE report—INCLUDING ALL SECTION HEADINGS, BULLET LABELS, AND EXPLANATIONS—100% in that detected language and its native script. "
            "Do NOT output English headings if the video is in Telugu, Hindi, Urdu, Tamil, etc."
        )
    else:
        return (
            f"CRITICAL LANGUAGE RULE: Write the ENTIRE report—INCLUDING ALL SECTION HEADINGS, NUMBERED TITLES, BULLET LABELS, AND EXPLANATIONS—100% in {lang_choice}. "
            f"Translate every single heading into {lang_choice}. Do NOT mix English headings or English paragraphs."
        )

# ---------------------------------------------------------
# 12. MAIN 5-TAB WORKSPACE (SURROUNDED BY GREEN BORDER)
# ---------------------------------------------------------
tab_yt, tab_ig, tab_tt, tab_script, tab_thumb = st.tabs([
    "📺 YouTube Analyzer",
    "📸 Instagram Reels",
    "🎵 TikTok Analyzer",
    "✍️ Viral Script Generator",
    "🖼️ AI Thumbnail Checker & Scorer"
])

# === TAB 1: YOUTUBE ANALYZER ===
with tab_yt:
    c1, c2 = st.columns([3, 1])
    with c1:
        yt_url = st.text_input("YouTube URL", placeholder="https://youtu.be/... or https://www.youtube.com/watch?v=...", label_visibility="collapsed")
    with c2:
        yt_btn = st.button("Generate Growth Report 🔍", key="yt_go", type="primary", use_container_width=True)

    if yt_btn:
        if not yt_url.strip():
            st.warning("Please paste a valid YouTube link.")
        elif can_generate_report():
            vid_id = extract_youtube_id(yt_url.strip())
            if not vid_id:
                st.error("Invalid YouTube URL.")
            else:
                with st.spinner("Analyzing YouTube video & generating A-to-Z growth report..."):
                    meta = fetch_youtube_metadata(vid_id)
                    lang_rule = build_language_directive(selected_lang)
                    prompt = f"""
You are TrendSutra AI, an expert YouTube growth strategist for {audience_focus} creators.
{lang_rule}

Analyze this YouTube video:
- URL: {yt_url}
- Title: {meta.get('title')}
- Channel: {meta.get('channel')}
- Views: {meta.get('views')} | Likes: {meta.get('likes')} | Comments: {meta.get('comment_count')}
- Tags: {meta.get('tags', '')}
- Description: {meta.get('description')}
- Top Audience Comments: {meta.get('comments')}

Provide a comprehensive, structured A-to-Z Growth Report covering these 7 sections (translate ALL 7 section titles into the target language):
1. Video Story Recap & Creator Appreciation
2. Hook & First 15 Seconds Retention Breakdown
3. Why This Video Worked (Audience Psychology & Algorithm Triggers)
4. Title, Description & SEO Keyword Optimization (with 3 high-CTR title ideas)
5. Audience Comment Sentiment & Content Gaps
6. Next 3 Viral Video Ideas Based on This Topic
7. Actionable Improvement Checklist (Where viewers might drop off & how to fix it)
"""
                    report_text, err = run_gemini_generation(prompt)
                    if err:
                        st.error(err)
                    else:
                        increment_user_usage(st.session_state["user_email"])
                        st.session_state["yt_report"] = report_text

    if st.session_state["yt_report"]:
        st.markdown(st.session_state["yt_report"])
        st.success("✅ Report Ready!")
        st.download_button(
            label="📥 Download Complete Report (.txt)",
            data=st.session_state["yt_report"].encode("utf-8"),
            file_name="TrendSutra_YouTube_Report.txt",
            mime="text/plain",
            key="dl_yt"
        )

# === TAB 2: INSTAGRAM REELS ANALYZER ===
with tab_ig:
    c1, c2 = st.columns([3, 1])
    with c1:
        ig_url = st.text_input("Instagram Reel URL", placeholder="https://www.instagram.com/reel/...", label_visibility="collapsed")
    with c2:
        ig_btn = st.button("Generate Growth Report 🔍", key="ig_go", type="primary", use_container_width=True)

    if ig_btn:
        if not ig_url.strip():
            st.warning("Please paste an Instagram Reels link.")
        elif can_generate_report():
            with st.spinner("Analyzing Instagram Reel..."):
                meta = fetch_social_metadata(ig_url.strip(), "Instagram")
                lang_rule = build_language_directive(selected_lang)
                prompt = f"""
You are TrendSutra AI, an Instagram Reels viral strategist for {audience_focus} audiences.
{lang_rule}

Analyze this Instagram Reel link and metadata:
{json.dumps(meta, ensure_ascii=False)}

Provide a complete A-to-Z Reels Growth Report with these 6 sections (translate ALL section headings into the target language):
1. Reel Concept & Virality Score (0–100)
2. First 3-Second Visual & Audio Hook Analysis
3. Pacing, Loopability & Shareability Triggers
4. High-Reach Caption & Trending Hashtag Strategy
5. 3 Ready-to-Shoot Remix / Follow-up Reel Ideas
6. Mistakes to Avoid & Retention Fixes
"""
                report_text, err = run_gemini_generation(prompt)
                if err:
                    st.error(err)
                else:
                    increment_user_usage(st.session_state["user_email"])
                    st.session_state["ig_report"] = report_text

    if st.session_state["ig_report"]:
        st.markdown(st.session_state["ig_report"])
        st.success("✅ Report Ready!")
        st.download_button(
            label="📥 Download Complete Report (.txt)",
            data=st.session_state["ig_report"].encode("utf-8"),
            file_name="TrendSutra_Instagram_Report.txt",
            mime="text/plain",
            key="dl_ig"
        )

# === TAB 3: TIKTOK ANALYZER ===
with tab_tt:
    c1, c2 = st.columns([3, 1])
    with c1:
        tt_url = st.text_input("TikTok Video URL", placeholder="https://www.tiktok.com/@user/video/...", label_visibility="collapsed")
    with c2:
        tt_btn = st.button("Generate Growth Report 🔍", key="tt_go", type="primary", use_container_width=True)

    if tt_btn:
        if not tt_url.strip():
            st.warning("Please paste a TikTok video link.")
        elif can_generate_report():
            with st.spinner("Analyzing TikTok video..."):
                meta = fetch_social_metadata(tt_url.strip(), "TikTok")
                lang_rule = build_language_directive(selected_lang)
                prompt = f"""
You are TrendSutra AI, a short-form viral content strategist for {audience_focus} creators.
{lang_rule}

Analyze this TikTok video link and data:
{json.dumps(meta, ensure_ascii=False)}

Provide a complete A-to-Z Growth Report with these 6 sections (translate ALL section headings into the target language):
1. Video Summary & Viral Potential Score (0–100)
2. 0–3 Second Scroll-Stopping Hook Breakdown
3. Storytelling Arc, Sound & Editing Rhythm
4. For-You-Page (FYP) SEO Keywords & Hashtags
5. How to Adapt This Trend for Indian/Regional Audiences
6. 3 Follow-up Short Video Scripts/Ideas
"""
                report_text, err = run_gemini_generation(prompt)
                if err:
                    st.error(err)
                else:
                    increment_user_usage(st.session_state["user_email"])
                    st.session_state["tt_report"] = report_text

    if st.session_state["tt_report"]:
        st.markdown(st.session_state["tt_report"])
        st.success("✅ Report Ready!")
        st.download_button(
            label="📥 Download Complete Report (.txt)",
            data=st.session_state["tt_report"].encode("utf-8"),
            file_name="TrendSutra_TikTok_Report.txt",
            mime="text/plain",
            key="dl_tt"
        )

# === TAB 4: VIRAL SCRIPT GENERATOR ===
with tab_script:
    s_col1, s_col2, s_col3 = st.columns([2, 1, 1])
    with s_col1:
        script_topic = st.text_input("Video Topic / Idea", placeholder="e.g., Top 3 AI tools for students, Weight loss tips...")
    with s_col2:
        script_platform = st.selectbox("Platform", ["YouTube Shorts (60s)", "Instagram Reels (45s)", "YouTube Long Video (5–8 min)"])
    with s_col3:
        script_tone = st.selectbox("Style / Tone", ["High-Energy & Viral", "Storytelling & Emotional", "Educational & Crisp", "Funny & Relatable"])

    script_btn = st.button("Generate Viral Script ✍️", key="script_go", type="primary")

    if script_btn:
        if not script_topic.strip():
            st.warning("Please enter a video topic first.")
        elif can_generate_report():
            with st.spinner("Writing high-retention viral script..."):
                target_lang = "Telugu (తెలుగు)" if selected_lang == "Auto-Detect Video Language" else selected_lang
                lang_rule = build_language_directive(target_lang)
                prompt = f"""
You are TrendSutra AI, India's top viral scriptwriter for {audience_focus} creators.
{lang_rule}

Write a complete, ready-to-shoot viral video script:
- Topic: {script_topic}
- Platform & Duration: {script_platform}
- Tone: {script_tone}

Include these 5 structured sections (translate ALL section headings into {target_lang}):
1. 3 Scroll-Stopping Viral Hooks (0–3 Seconds) — Question, Shocking Fact, Curiosity
2. Second-by-Second Shooting Script (Spoken Dialogue + On-Screen Text + Visual/B-Roll Cues)
3. High-Engagement Call to Action (CTA)
4. Recommended Background Music (BGM) & Sound Effects (SFX)
5. Viral Title, Caption & Hashtags
"""
                report_text, err = run_gemini_generation(prompt)
                if err:
                    st.error(err)
                else:
                    increment_user_usage(st.session_state["user_email"])
                    st.session_state["script_report"] = report_text

    if st.session_state["script_report"]:
        st.markdown(st.session_state["script_report"])
        st.success("✅ Script Ready!")
        st.download_button(
            label="📥 Download Viral Script (.txt)",
            data=st.session_state["script_report"].encode("utf-8"),
            file_name="TrendSutra_Viral_Script.txt",
            mime="text/plain",
            key="dl_script"
        )

# === TAB 5: AI THUMBNAIL CHECKER & SCORER ===
with tab_thumb:
    t_col1, t_col2 = st.columns(2)
    with t_col1:
        uploaded_thumb = st.file_uploader("Upload Thumbnail Image (JPG / PNG / WEBP)", type=["jpg", "jpeg", "png", "webp"])
    with t_col2:
        thumb_yt_url = st.text_input("OR Paste YouTube Video Link to Check Its Thumbnail", placeholder="https://youtu.be/...")

    thumb_btn = st.button("Analyze & Score Thumbnail 🖼️", key="thumb_go", type="primary")

    if thumb_btn:
        if not uploaded_thumb and not thumb_yt_url.strip():
            st.warning("Please upload a thumbnail image or paste a YouTube video link.")
        elif can_generate_report():
            with st.spinner("Scanning thumbnail CTR, mobile readability & visual psychology..."):
                from PIL import Image
                import io
                import urllib.request

                img_obj = None
                if uploaded_thumb is not None:
                    img_obj = Image.open(uploaded_thumb)
                else:
                    vid_id = extract_youtube_id(thumb_yt_url.strip())
                    if vid_id:
                        for q in ["maxresdefault.jpg", "hqdefault.jpg"]:
                            try:
                                req = urllib.request.urlopen(f"https://img.youtube.com/vi/{vid_id}/{q}", timeout=8)
                                img_obj = Image.open(io.BytesIO(req.read()))
                                break
                            except Exception:
                                continue

                if img_obj is None:
                    st.error("Could not load thumbnail image. Please upload the image directly.")
                else:
                    st.image(img_obj, caption="Analyzed Thumbnail", width=360)
                    target_lang = "Telugu (తెలుగు)" if selected_lang == "Auto-Detect Video Language" else selected_lang
                    lang_rule = build_language_directive(target_lang)
                    prompt = f"""
You are TrendSutra AI, a YouTube CTR & Thumbnail Design Expert for {audience_focus} creators.
{lang_rule}

Analyze this YouTube thumbnail image in detail and provide a complete scorecard (translate ALL section headings into {target_lang}):
1. Overall CTR Virality Score (0–100) & Verdict
2. Mobile Screen Readability Check (Is text under 4 words? High contrast?)
3. Facial Expression, Emotion & Focal Point Analysis
4. Color Psychology & Background Separation
5. 3 Actionable Fixes to Double Click-Through Rate (CTR)
6. 3 Better Thumbnail Text Overlay Alternatives
"""
                    report_text, err = run_gemini_generation(prompt, image_obj=img_obj)
                    if err:
                        st.error(err)
                    else:
                        increment_user_usage(st.session_state["user_email"])
                        st.session_state["thumb_report"] = report_text

    if st.session_state["thumb_report"]:
        st.markdown(st.session_state["thumb_report"])
        st.success("✅ Thumbnail Scorecard Ready!")
        st.download_button(
            label="📥 Download Thumbnail Report (.txt)",
            data=st.session_state["thumb_report"].encode("utf-8"),
            file_name="TrendSutra_Thumbnail_Report.txt",
            mime="text/plain",
            key="dl_thumb"
        )
