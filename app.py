import streamlit as st
import re
import os
import base64
import requests
import random
from datetime import datetime

# --- 1. PAGE CONFIG ---
page_icon = "logo.png" if os.path.exists("logo.png") else "📊"
st.set_page_config(page_title="TrendSutra AI - 1 AI • 1 India", page_icon=page_icon, layout="wide")

# --- 2. LOAD SECRETS ---
GEMINI_KEYS = [
    str(st.secrets.get("GEMINI_API_KEY_4", "")).strip(),
    str(st.secrets.get("GEMINI_API_KEY_3", "")).strip(),
    str(st.secrets.get("GEMINI_API_KEY_2", "")).strip(),
    str(st.secrets.get("GEMINI_API_KEY", "")).strip(),
]
GEMINI_KEYS = [k for k in GEMINI_KEYS if k]

YOUTUBE_KEY = str(st.secrets.get("YOUTUBE_API_KEY", "")).strip()
SHEET_API = str(st.secrets.get("GOOGLE_SHEET_API", "")).strip()
OWNER_CODE = str(st.secrets.get("OWNER_SECRET_CODE", "")).strip()
SENDER_EMAIL = str(st.secrets.get("SENDER_EMAIL", "")).strip()
SENDER_PASS = str(st.secrets.get("SENDER_APP_PASSWORD", "")).strip().replace(" ", "")

RAZORPAY_1M = "https://rzp.io/rzp/70Y3L0K"
RAZORPAY_12M = "https://rzp.io/rzp/77zX68U"

TEMP_DOMAINS = {
    "mailinator.com", "tempmail.com", "10minutemail.com", "guerrillamail.com",
    "yopmail.com", "throwawaymail.com", "fakeinbox.com", "trashmail.com",
    "getnada.com", "temp-mail.org", "dispostable.com", "maildrop.cc"
}

# --- 3. A-TO-Z LANGUAGES & UI TRANSLATIONS ---
LANGUAGES_A_TO_Z = [
    "Auto-Detect Video Language",
    "Assamese (অসমীয়া)",
    "Bengali (বাংলা)",
    "Bhojpuri (भोजपुरी)",
    "Bodo (बर')",
    "Dogri (डोगरी)",
    "English",
    "Gujarati (ગુજરાતી)",
    "Hindi (हिन्दी)",
    "Hinglish (Hindi + English)",
    "Kannada (ಕನ್ನಡ)",
    "Kashmiri (कॉशुर)",
    "Konkani (कोंकणी)",
    "Maithili (मैथिली)",
    "Malayalam (മലയാളം)",
    "Manipuri (মৈতৈলোন্)",
    "Marathi (मराठी)",
    "Nepali (नेपाली)",
    "Odia (ଓଡ଼ିଆ)",
    "Punjabi (ਪੰਜਾਬੀ)",
    "Sanskrit (संस्कृतम्)",
    "Santali (ᱥᱟᱱᱛᱟᱲᱤ)",
    "Sindhi (سنڌي)",
    "Tamil (தமிழ்)",
    "Telugu (తెలుగు)",
    "Tenglish (Telugu + English)",
    "Urdu (اردو)"
]

UI_STRINGS = {
    "Telugu": {
        "email_ph": "మీ Email ID ఎంటర్ చేయండి...",
        "send_otp": "OTP పంపండి 📩",
        "otp_sent": "కి 6-అంకెల OTP పంపబడింది! ఇన్‌బాక్స్ / Spam చెక్ చేయండి.",
        "otp_ph": "6-అంకెల OTP",
        "verify_btn": "OTP నిర్ధారించండి ✅",
        "otp_err": "❌ తప్పు OTP! దయచేసి మళ్ళీ చెక్ చేయండి.",
        "invalid_email": "❌ సరైన Email ID ఎంటర్ చేయండి.",
        "temp_email": "❌ తాత్కాలిక ఈమెయిల్ అనుమతించబడదు.",
        "free_left": "ఉచిత రిపోర్ట్‌లు మిగిలాయి",
        "free_done": "మీ 3 ఉచిత రిపోర్ట్‌లు పూర్తయ్యాయి!",
        "login_for_free": "లాగిన్ అయి 3 ఉచిత రిపోర్ట్‌లు పొందండి",
        "gen_yt": "గ్రోత్ రిపోర్ట్ తయారు చేయండి 🔍",
        "gen_ig": "Instagram రిపోర్ట్ తయారు చేయండి 🔍",
        "gen_tt": "TikTok రిపోర్ట్ తయారు చేయండి 🔍",
        "gen_script": "వైరల్ స్క్రిప్ట్ తయారు చేయండి ✍️",
        "gen_thumb": "థంబ్‌నెయిల్ స్కోర్ చెక్ చేయండి 🖼️",
        "fetching": "🔄 వీడియో వివరాలు & కామెంట్లు సేకరిస్తోంది... ⏳",
        "generating": "⚡ AI తయారు చేస్తోంది... ⏳",
        "done": "✅ రిపోర్ట్ సిద్ధమైంది!",
        "download": "📥 పూర్తి రిపోర్ట్ డౌన్‌లోడ్ చేయండి (.txt)",
        "paste_warn": "దయచేసి వివరాలు లేదా లింక్ ఇవ్వండి.",
        "lock_err": "🔒 మీ 3 ఉచిత రిపోర్ట్‌లు పూర్తయ్యాయి! అన్‌లిమిటెడ్ కోసం ఎడమ వైపు Pro Plan తీసుకోండి.",
        "bad_link": "❌ సరైన వీడియో లింక్ ఇవ్వండి.",
        "no_data": "❌ వీడియో వివరాలు పొందలేకపోయాము. Public లో ఉందో లేదో చూడండి."
    },
    "Hindi": {
        "email_ph": "अपना Email ID दर्ज करें...",
        "send_otp": "OTP भेजें 📩",
        "otp_sent": "पर 6-अंकों का OTP भेजा गया है! इनबॉक्स / स्पैम देखें।",
        "otp_ph": "6-अंकों का OTP",
        "verify_btn": "OTP सत्यापित करें ✅",
        "otp_err": "❌ गलत OTP! कृपया पुनः जांचें।",
        "invalid_email": "❌ सही Email ID दर्ज करें।",
        "temp_email": "❌ अस्थायी ईमेल मान्य नहीं है।",
        "free_left": "मुफ्त रिपोर्ट शेष हैं",
        "free_done": "आपकी 3 मुफ्त रिपोर्ट पूरी हो गई हैं!",
        "login_for_free": "लॉगिन करें और 3 मुफ्त रिपोर्ट पाएं",
        "gen_yt": "ग्रोथ रिपोर्ट बनाएं 🔍",
        "gen_ig": "Instagram रिपोर्ट बनाएं 🔍",
        "gen_tt": "TikTok रिपोर्ट बनाएं 🔍",
        "gen_script": "वायरल स्क्रिप्ट बनाएं ✍️",
        "gen_thumb": "थंबनेल स्कोर जांचें 🖼️",
        "fetching": "🔄 वीडियो विवरण और कमेंट्स लिए जा रहे हैं... ⏳",
        "generating": "⚡ AI तैयार कर रहा है... ⏳",
        "done": "✅ रिपोर्ट तैयार है!",
        "download": "📥 पूरी रिपोर्ट डाउनलोड करें (.txt)",
        "paste_warn": "कृपया वीडियो लिंक या टॉपिक दर्ज करें।",
        "lock_err": "🔒 आपकी 3 मुफ्त रिपोर्ट पूरी हो गई हैं! अनलिमिटेड के लिए Pro Plan लें।",
        "bad_link": "❌ सही वीडियो लिंक दर्ज करें।",
        "no_data": "❌ वीडियो डेटा नहीं मिल सका। जांचें कि वीडियो Public है।"
    },
    "Default": {
        "email_ph": "Login with Mail ID...",
        "send_otp": "Send OTP 📩",
        "otp_sent": "— 6-digit OTP sent! Check Inbox / Spam.",
        "otp_ph": "Enter 6-digit OTP",
        "verify_btn": "Verify OTP ✅",
        "otp_err": "❌ Invalid OTP! Please check again.",
        "invalid_email": "❌ Please enter a valid Email ID.",
        "temp_email": "❌ Temporary email is not allowed.",
        "free_left": "Free Reports Left",
        "free_done": "Your 3 Free Reports are used!",
        "login_for_free": "Login to get 3 Free Reports",
        "gen_yt": "Generate Growth Report 🔍",
        "gen_ig": "Generate Instagram Report 🔍",
        "gen_tt": "Generate TikTok Report 🔍",
        "gen_script": "Generate Viral Script ✍️",
        "gen_thumb": "Check Thumbnail Score 🖼️",
        "fetching": "🔄 Fetching video details & comments... ⏳",
        "generating": "⚡ Generating fast AI report... ⏳",
        "done": "✅ Report Ready!",
        "download": "📥 Download Complete Report (.txt)",
        "paste_warn": "Please enter a video link or topic first.",
        "lock_err": "🔒 Your 3 Free Reports are used! Upgrade to Pro on the left.",
        "bad_link": "❌ Please enter a valid video link.",
        "no_data": "❌ Could not fetch video details. Make sure it is Public."
    }
}

def get_ui(lang_choice):
    if "Telugu" in lang_choice or "Tenglish" in lang_choice:
        return UI_STRINGS["Telugu"]
    if "Hindi" in lang_choice or "Hinglish" in lang_choice:
        return UI_STRINGS["Hindi"]
    return UI_STRINGS["Default"]

# --- 4. CUSTOM COMPACT CSS WITH FULL GREEN BORDER ---
st.markdown("""
<style>
    [data-testid="stToolbarActions"], #MainMenu, footer, .stDeployButton { display: none !important; }
    header[data-testid="stHeader"] { background: transparent !important; }
    [data-testid="stSidebarCollapsedControl"] { display: flex !important; visibility: visible !important; z-index: 99999 !important; }

    .block-container { padding-top: 0.7rem !important; padding-bottom: 0.8rem !important; max-width: 1220px; }
    section[data-testid="stSidebar"] .block-container { padding-top: 0.6rem !important; padding-bottom: 0.4rem !important; }
    section[data-testid="stSidebar"] hr { margin: 0.45rem 0 !important; }
    section[data-testid="stSidebar"] .stMarkdown p { margin-bottom: 0.25rem !important; font-size: 0.88rem !important; }

    .center-banner {
        background: linear-gradient(135deg, #0f172a 0%, #1e293b 100%);
        padding: 12px 18px;
        border-radius: 12px;
        border: 2px solid #10b981;
        box-shadow: 0 0 15px rgba(16, 185, 129, 0.22);
        margin-bottom: 10px;
        text-align: center;
        color: #ffffff;
    }
    .banner-title-row { display: inline-flex; align-items: center; justify-content: center; gap: 12px; }
    .banner-title-row h1 { margin: 0; font-size: 1.75rem; font-weight: 800; color: #ffffff; letter-spacing: 0.3px; }
    .banner-sub { margin: 4px 0 0 0; color: #cbd5e1; font-size: 0.92rem; }
    .india-badge {
        display: inline-block;
        background: rgba(16, 185, 129, 0.18);
        border: 1px solid #10b981;
        color: #6ee7b7;
        font-size: 0.76rem;
        font-weight: 700;
        padding: 2px 10px;
        border-radius: 999px;
        margin-top: 5px;
    }

    div[data-testid="stTabs"] {
        border: 2px solid #10b981;
        border-radius: 12px;
        padding: 14px 16px;
        background: rgba(15, 23, 42, 0.45);
        box-shadow: 0 0 14px rgba(16, 185, 129, 0.16);
        margin-top: 6px;
    }

    .or-pill { text-align: center; font-weight: 700; color: #94a3b8; padding-top: 7px; font-size: 0.85rem; }
    .loading-pill {
        background: #ecfdf5; border: 1.5px solid #10b981; color: #065f46;
        padding: 7px 14px; border-radius: 8px; font-weight: 600; font-size: 0.88rem;
        display: inline-flex; align-items: center; gap: 6px;
    }
</style>
""", unsafe_allow_html=True)

# --- 5. SESSION STATE ---
for key, default in [
    ("verified_email", ""),
    ("otp_code", ""),
    ("otp_target", ""),
    ("pro_unlocked", False),
    ("pro_label", ""),
    ("free_used_cache", None),
    ("yt_report", ""),
    ("yt_vid_id", ""),
    ("yt_detected_lang", ""),
    ("ig_report", ""),
    ("tt_report", ""),
    ("script_report", ""),
    ("thumb_report", "")
]:
    if key not in st.session_state:
        st.session_state[key] = default

# --- 6. GOOGLE OAUTH CHECK ---
try:
    if hasattr(st, "user") and getattr(st.user, "is_logged_in", False):
        g_email = getattr(st.user, "email", "")
        if g_email:
            st.session_state.verified_email = g_email.strip().lower()
except Exception:
    pass

# --- 7. GOOGLE SHEET HELPERS WITH SESSION CACHING ---
def get_free_used_count(user_id):
    if not SHEET_API or not user_id:
        return 0
    if st.session_state.free_used_cache is not None:
        return st.session_state.free_used_cache
    try:
        r = requests.get(
            SHEET_API,
            params={"device": user_id, "_ts": str(datetime.utcnow().timestamp())},
            timeout=5,
            allow_redirects=True
        )
        if r.status_code == 200 and r.text.strip().isdigit():
            val = min(3, int(r.text.strip()))
            st.session_state.free_used_cache = val
            return val
    except Exception:
        pass
    st.session_state.free_used_cache = 0
    return 0

def increment_free_used(user_id):
    if st.session_state.free_used_cache is not None:
        st.session_state.free_used_cache = min(3, st.session_state.free_used_cache + 1)
    if not SHEET_API or not user_id:
        return
    try:
        requests.get(
            SHEET_API,
            params={"device": user_id, "inc": "1", "_ts": str(datetime.utcnow().timestamp())},
            timeout=5,
            allow_redirects=True
        )
    except Exception:
        pass

def log_usage_to_sheet(user_id, platform, url):
    if not SHEET_API:
        return
    try:
        requests.get(
            SHEET_API,
            params={"log": "1", "device": user_id, "platform": platform, "url": url},
            timeout=4,
            allow_redirects=True
        )
    except Exception:
        pass

def verify_payment_id(pid, plan="1m"):
    pid = pid.strip()
    if OWNER_CODE and pid == OWNER_CODE:
        return "OWNER"
    if not pid.startswith("pay_") or len(pid) < 10:
        return "INVALID"
    if not SHEET_API:
        return "VALID"
    try:
        r = requests.get(
            SHEET_API,
            params={"pid": pid, "plan": plan, "_ts": str(datetime.utcnow().timestamp())},
            timeout=8,
            allow_redirects=True
        )
        if r.status_code == 200:
            res = r.text.strip().upper()
            if res in ["VALID", "ALREADY_USED", "EXPIRED", "INVALID"]:
                return res
    except Exception:
        pass
    return "ERROR"

# --- 8. AUTO-RETURN FROM RAZORPAY ---
qp_pid = st.query_params.get("razorpay_payment_id", "")
if qp_pid and not st.session_state.pro_unlocked:
    st_res = verify_payment_id(qp_pid, plan="1m")
    if st_res == "VALID":
        st.session_state.pro_unlocked = True
        st.session_state.pro_label = "PRO ACTIVE"

# --- 9. EMAIL OTP SENDER (LAZY IMPORT) ---
def send_otp_email(to_email, code):
    if not SENDER_EMAIL or not SENDER_PASS:
        return False, "SMTP not configured"
    try:
        import smtplib
        from email.mime.text import MIMEText
        body_text = (
            f"Welcome to TrendSutra AI (1 AI • 1 India)!\n\n"
            f"Your 6-digit verification code is: {code}\n\n"
            f"Enter this code on TrendSutra AI to unlock your 3 Free Growth Reports."
        )
        msg = MIMEText(body_text)
        msg["Subject"] = f"{code} is your TrendSutra AI Code"
        msg["From"] = f"TrendSutra AI <{SENDER_EMAIL}>"
        msg["To"] = to_email
        with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=10) as server:
            server.login(SENDER_EMAIL, SENDER_PASS)
            server.sendmail(SENDER_EMAIL, [to_email], msg.as_string())
        return True, "SENT"
    except Exception as e:
        return False, str(e)

# --- 10. YOUTUBE DATA FETCHER (LAZY IMPORT) ---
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

@st.cache_data(ttl=600, show_spinner=False)
def fetch_youtube_details(video_id):
    if not YOUTUBE_KEY:
        return None
    try:
        from googleapiclient.discovery import build
        yt = build("youtube", "v3", developerKey=YOUTUBE_KEY)
        v_res = yt.videos().list(part="snippet,statistics", id=video_id).execute()
        if not v_res.get("items"):
            return None
        item = v_res["items"][0]
        snip = item["snippet"]
        stats = item.get("statistics", {})
        comments = []
        try:
            c_res = yt.commentThreads().list(
                part="snippet", videoId=video_id, maxResults=15, order="relevance", textFormat="plainText"
            ).execute()
            for c in c_res.get("items", []):
                top = c["snippet"]["topLevelComment"]["snippet"]
                author = top.get("authorDisplayName", "Viewer")
                text = top.get("textDisplay", "").strip().replace("\n", " ")
                if text:
                    comments.append(f"{author}: {text[:200]}")
        except Exception:
            pass
        return {
            "title": snip.get("title", ""),
            "channel": snip.get("channelTitle", ""),
            "audio_lang": snip.get("defaultAudioLanguage", "") or snip.get("defaultLanguage", ""),
            "description": snip.get("description", "")[:1000],
            "tags": snip.get("tags", [])[:15],
            "views": int(stats.get("viewCount", 0)),
            "likes": int(stats.get("likeCount", 0)),
            "comment_count": int(stats.get("commentCount", 0)),
            "comments": comments
        }
    except Exception:
        return None

# --- 11. ULTRA-FAST GEMINI AI WITH CACHED CLIENT ---
FAST_MODELS = [
    "gemini-3.5-flash-lite",
    "gemini-3.5-flash",
    "gemini-3-flash-preview"
]

@st.cache_resource(show_spinner=False)
def get_gemini_client(api_key):
    from google import genai
    return genai.Client(api_key=api_key)

def clean_mentor_word(text):
    return text.replace("మెంటర్", "సలహాదారు").replace("స్ట్రాటజిస్ట్", "సలహాదారు")

def generate_report_stream(contents):
    if not GEMINI_KEYS:
        raise RuntimeError("API Key missing in Secrets.")
    from google.genai import types
    last_err = ""
    for api_key in GEMINI_KEYS:
        try:
            client = get_gemini_client(api_key)
            for model_name in FAST_MODELS:
                try:
                    response = client.models.generate_content_stream(
                        model=model_name,
                        contents=contents,
                        config=types.GenerateContentConfig(temperature=0.75, max_output_tokens=6144)
                    )
                    yielded = False
                    for chunk in response:
                        if chunk.text:
                            yielded = True
                            yield clean_mentor_word(chunk.text)
                    if yielded:
                        return
                except Exception as me:
                    last_err = str(me)
                    continue
        except Exception as ke:
            last_err = str(ke)
            continue
    raise RuntimeError(f"AI సర్వర్ రద్దీగా ఉంది. 5 సెకన్ల తర్వాత మళ్ళీ ప్రయత్నించండి. ({last_err})")

# --- 12. COMPACT NO-SCROLL SIDEBAR ---
with st.sidebar:
    st.markdown("### ⚙️ Settings")
    report_lang = st.selectbox(
        "🔍 Search Language (A–Z):",
        LANGUAGES_A_TO_Z,
        index=0,
        label_visibility="visible"
    )
    active_lang_for_ui = st.session_state.yt_detected_lang if ("Auto-Detect" in report_lang and st.session_state.yt_detected_lang) else report_lang
    ui = get_ui(active_lang_for_ui)
    audience_scope = st.radio("Audience:", ["Regional", "Global", "Both"], horizontal=True)

    st.divider()
    st.markdown("### 💎 Pro Plans")
    free_used = get_free_used_count(st.session_state.verified_email) if st.session_state.verified_email else 0
    free_left = max(0, 3 - free_used)

    if st.session_state.pro_unlocked:
        st.success(f"✅ {st.session_state.pro_label}")
    elif st.session_state.verified_email:
        if free_left > 0:
            st.info(f"🎁 **{free_left}/3** {ui['free_left']}")
        else:
            st.error(f"🔒 {ui['free_done']}")
    else:
        st.info(f"🎁 {ui['login_for_free']}")

    st.markdown(f"• **1 Month:** ₹100 👉 [Pay ₹100]({RAZORPAY_1M})\n• **12 Months:** ₹1,000 👉 [Pay ₹1,000]({RAZORPAY_12M})")
    plan_choice = st.radio("Plan:", ["1M (₹100)", "12M (₹1,000)"], horizontal=True, label_visibility="collapsed")
    pay_input = st.text_input("Payment ID:", placeholder="Paste Payment ID (pay_...)", label_visibility="collapsed")
    if st.button("Unlock Pro 🔓", use_container_width=True):
        if pay_input.strip():
            p_code = "12m" if "12" in plan_choice else "1m"
            status = verify_payment_id(pay_input, plan=p_code)
            if status == "OWNER":
                st.session_state.pro_unlocked = True
                st.session_state.pro_label = "OWNER UNLIMITED"
                st.rerun()
            elif status == "VALID":
                st.session_state.pro_unlocked = True
                st.session_state.pro_label = f"PRO ({plan_choice})"
                st.rerun()
            elif status == "EXPIRED":
                st.error("⏰ Plan Expired! Please renew.")
            elif status == "ALREADY_USED":
                st.error("❌ Used on 3 devices already.")
            else:
                st.error("❌ Invalid Payment ID.")

    st.divider()
    st.caption("📩 support@aiengtel.com | aiengtel.com")

# --- 13. CENTERED HEADER WITH LOGO ---
logo_html = ""
if os.path.exists("logo.png"):
    with open("logo.png", "rb") as lf:
        b64_logo = base64.b64encode(lf.read()).decode()
    logo_html = f'<img src="data:image/png;base64,{b64_logo}" style="height:44px; width:44px; border-radius:10px; object-fit:contain;" />'

st.markdown(f"""
<div class="center-banner">
    <div class="banner-title-row">
        {logo_html}
        <h1>TrendSutra AI</h1>
    </div>
    <p class="banner-sub">A to Z Growth Analyzer, Viral Script & Thumbnail AI for Creators</p>
    <span class="india-badge">🇮🇳 1 AI • 1 India — Supports All 22 Indian Official Languages + Bhojpuri</span>
</div>
""", unsafe_allow_html=True)

# --- 14. SINGLE-ROW COMPACT LOGIN BAR ---
if not st.session_state.verified_email and not st.session_state.pro_unlocked:
    lc1, lc2, lc3, lc4 = st.columns([2.1, 0.4, 2.3, 1.3])
    with lc1:
        if st.button("🔵 Continue with Gmail", type="primary", use_container_width=True):
            try:
                st.login("google")
            except Exception as e:
                st.error(f"Google Login error: {e}")
    with lc2:
        st.markdown('<div class="or-pill">OR</div>', unsafe_allow_html=True)
    with lc3:
        email_in = st.text_input("Mail", placeholder=ui["email_ph"], label_visibility="collapsed")
    with lc4:
        if st.button(ui["send_otp"], use_container_width=True):
            clean_em = email_in.strip().lower()
            if "@" not in clean_em or "." not in clean_em.split("@")[-1]:
                st.error(ui["invalid_email"])
            elif clean_em.split("@")[-1] in TEMP_DOMAINS:
                st.error(ui["temp_email"])
            else:
                code = str(random.randint(100000, 999999))
                ok, err_msg = send_otp_email(clean_em, code)
                if ok:
                    st.session_state.otp_code = code
                    st.session_state.otp_target = clean_em
                    st.success(f"✅ {clean_em} {ui['otp_sent']}")
                else:
                    st.error(f"OTP Error: {err_msg}")

    if st.session_state.otp_target:
        oc1, oc2 = st.columns([2, 1])
        with oc1:
            otp_in = st.text_input("OTP", placeholder=ui["otp_ph"], max_chars=6, label_visibility="collapsed")
        with oc2:
            if st.button(ui["verify_btn"], type="primary", use_container_width=True):
                if otp_in.strip() == st.session_state.otp_code:
                    st.session_state.verified_email = st.session_state.otp_target
                    st.session_state.otp_code = ""
                    st.session_state.free_used_cache = None
                    st.rerun()
                else:
                    st.error(ui["otp_err"])
else:
    uc1, uc2 = st.columns([5, 1])
    with uc1:
        who = st.session_state.verified_email or st.session_state.pro_label
        st.caption(f"👤 Logged in as **{who}**  |  🎯 **{free_left}/3** {ui['free_left']}")
    with uc2:
        if st.session_state.verified_email and st.button("Logout", use_container_width=True):
            st.session_state.verified_email = ""
            st.session_state.pro_unlocked = False
            st.session_state.free_used_cache = None
            try:
                if hasattr(st, "logout"):
                    st.logout()
            except Exception:
                pass
            st.rerun()

# --- 15. MAIN WORKSPACE (5 TABS INSIDE GREEN BORDER) ---
tab_yt, tab_ig, tab_tt, tab_script, tab_thumb = st.tabs([
    "📺 YouTube Analyzer",
    "📸 Instagram Reels",
    "🎵 TikTok Analyzer",
    "✍️ Viral Script Generator",
    "🖼️ AI Thumbnail Checker & Scorer"
])

# TAB 1: YOUTUBE ANALYZER
with tab_yt:
    yc1, yc2, yc3 = st.columns([3.4, 1.8, 1.8])
    with yc1:
        yt_url = st.text_input("YouTube URL", placeholder="Paste YouTube Video or Shorts Link...", label_visibility="collapsed")
    with yc2:
        run_yt = st.button(ui["gen_yt"], key="btn_yt", type="primary", use_container_width=True)
    with yc3:
        yt_status_slot = st.empty()

    if run_yt:
        if not yt_url.strip():
            st.warning(ui["paste_warn"])
        elif not st.session_state.pro_unlocked and free_left <= 0:
            st.error(ui["lock_err"])
        else:
            vid_id = extract_youtube_id(yt_url.strip())
            if not vid_id:
                st.error(ui["bad_link"])
            else:
                yt_status_slot.markdown(f'<div class="loading-pill">{ui["fetching"]}</div>', unsafe_allow_html=True)
                data = fetch_youtube_details(vid_id)
                if not data:
                    yt_status_slot.empty()
                    st.error(ui["no_data"])
                else:
                    comments_block = "\n".join(data["comments"][:12]) if data["comments"] else "No public comments available."
                    lang_instruction = (
                        "First, automatically detect the primary spoken/written language of this video from its Title, Description, Audio Language tag, and Comments (e.g., Telugu, Hindi, Tamil, Kannada, Malayalam, Marathi, Bengali, Gujarati, Punjabi, Odia, Assamese, Urdu, Bhojpuri, English, etc.). Start the very first line with: **🌐 Detected Video Language: <Language Name>** and write the ENTIRE 6-section report in that exact detected language!"
                        if "Auto-Detect" in report_lang
                        else f"Start the very first line with: **🌐 Report Language: {report_lang}** and write the ENTIRE 6-section report in **{report_lang}**!"
                    )

                    prompt = f"""
You are a warm, encouraging, expert human social media growth advisor ("సలహాదారు" / advisor).
{lang_instruction}
Target Audience Scope: **{audience_scope}**.
Write a crisp, high-impact, easy-to-understand growth audit report (800 to 1,000 words) using simple everyday spoken words (never use complex bookish words, and if writing in Telugu NEVER use the word 'మెంటర్'—use 'సలహాదారు' instead).

VIDEO DATA:
- Channel: {data['channel']}
- Title: {data['title']}
- Audio Tag: {data['audio_lang']}
- Views: {data['views']:,} | Likes: {data['likes']:,} | Comments: {data['comment_count']:,}
- Description: {data['description']}
- Tags: {', '.join(data['tags'])}
- Real Audience Comments:
{comments_block}

STRICTLY FOLLOW THIS 6-SECTION STRUCTURE (Translate headings into the target report language):
### 🎬 1. Video Story Recap & Creator Appreciation
### 💬 2. Real Audience Comments & Translation
### 🔥 3. 3 Next Viral Video Ideas + 5-Second Opening Hooks
### 🎯 4. Copy-Paste SEO Makeover (Titles, Description & 15 Tags)
### 💰 5. Monetization & Earning Blueprint
### 📅 6. 30-Day Step-by-Step Action Plan
"""
                    yt_status_slot.markdown(f'<div class="loading-pill">{ui["generating"]}</div>', unsafe_allow_html=True)
                    report_box = st.empty()
                    full_text = ""
                    try:
                        for piece in generate_report_stream(prompt):
                            full_text += piece
                            report_box.markdown(full_text)
                        yt_status_slot.empty()
                        st.session_state.yt_report = full_text
                        st.session_state.yt_vid_id = vid_id
                        m_lang = re.search(r"Detected Video Language:\s*([A-Za-z]+)", full_text)
                        if m_lang:
                            st.session_state.yt_detected_lang = m_lang.group(1)
                        if not st.session_state.pro_unlocked:
                            increment_free_used(st.session_state.verified_email)
                        log_usage_to_sheet(st.session_state.verified_email or "PRO", "YouTube", yt_url.strip())
                    except Exception as e:
                        yt_status_slot.empty()
                        st.error(str(e))

    if st.session_state.yt_report:
        st.success(ui["done"])
        st.download_button(
            ui["download"],
            data=st.session_state.yt_report,
            file_name=f"TrendSutra_Report_{st.session_state.yt_vid_id or 'YouTube'}.txt",
            mime="text/plain",
            use_container_width=True
        )
        st.markdown(st.session_state.yt_report)

# TAB 2: INSTAGRAM REELS
with tab_ig:
    ic1, ic2, ic3 = st.columns([3.4, 1.8, 1.8])
    with ic1:
        ig_url = st.text_input("IG URL", placeholder="Paste Instagram Reel Link...", label_visibility="collapsed")
    with ic2:
        run_ig = st.button(ui["gen_ig"], key="btn_ig", type="primary", use_container_width=True)
    with ic3:
        ig_status_slot = st.empty()

    if run_ig:
        if not ig_url.strip():
            st.warning(ui["paste_warn"])
        elif not st.session_state.pro_unlocked and free_left <= 0:
            st.error(ui["lock_err"])
        else:
            ig_status_slot.markdown(f'<div class="loading-pill">{ui["generating"]}</div>', unsafe_allow_html=True)
            target_l = "Telugu or English (or detected regional language from link context)" if "Auto-Detect" in report_lang else report_lang
            ig_prompt = f"""
You are a warm, encouraging human Instagram Reels growth advisor ("సలహాదారు" / advisor).
Write a crisp 6-section Instagram Reels growth audit (800+ words) in **{target_l}** for a **{audience_scope}** audience using simple spoken words.
Reel Link: {ig_url.strip()}
Include:
1. Creator Appreciation & Reel Strategy Overview
2. Watch-Time, Audio & Retention Hook Analysis
3. 3 Viral Follow-Up Reel Ideas with word-for-word 3-second Hooks
4. Copy-Paste Caption & 15 Trending Hashtags
5. Brand Collaboration & Monetization Plan
6. 30-Day Instagram Growth Action Plan
"""
            report_box = st.empty()
            full_text = ""
            try:
                for piece in generate_report_stream(ig_prompt):
                    full_text += piece
                    report_box.markdown(full_text)
                ig_status_slot.empty()
                st.session_state.ig_report = full_text
                if not st.session_state.pro_unlocked:
                    increment_free_used(st.session_state.verified_email)
                log_usage_to_sheet(st.session_state.verified_email or "PRO", "Instagram", ig_url.strip())
            except Exception as e:
                ig_status_slot.empty()
                st.error(str(e))

    if st.session_state.ig_report:
        st.success(ui["done"])
        st.download_button(
            ui["download"],
            data=st.session_state.ig_report,
            file_name="TrendSutra_Instagram_Report.txt",
            mime="text/plain",
            use_container_width=True
        )
        st.markdown(st.session_state.ig_report)

# TAB 3: TIKTOK ANALYZER
with tab_tt:
    tc1, tc2, tc3 = st.columns([3.4, 1.8, 1.8])
    with tc1:
        tt_url = st.text_input("TT URL", placeholder="Paste TikTok Video Link...", label_visibility="collapsed")
    with tc2:
        run_tt = st.button(ui["gen_tt"], key="btn_tt", type="primary", use_container_width=True)
    with tc3:
        tt_status_slot = st.empty()

    if run_tt:
        if not tt_url.strip():
            st.warning(ui["paste_warn"])
        elif not st.session_state.pro_unlocked and free_left <= 0:
            st.error(ui["lock_err"])
        else:
            tt_status_slot.markdown(f'<div class="loading-pill">{ui["generating"]}</div>', unsafe_allow_html=True)
            target_l = "English (or detected regional language from link context)" if "Auto-Detect" in report_lang else report_lang
            tt_prompt = f"""
You are a warm, encouraging human TikTok growth advisor ("సలహాదారు" / advisor).
Write a crisp 6-section TikTok growth audit (800+ words) in **{target_l}** for a **{audience_scope}** audience using simple spoken words.
TikTok Link: {tt_url.strip()}
Include:
1. Creator Appreciation & Viral Potential Overview
2. Completion Rate & Looping Hook Formula
3. 3 Viral Follow-Up TikTok Ideas with word-for-word 3-second Hooks
4. Copy-Paste Caption & 15 FYP Hashtags
5. Creator Rewards & Brand Monetization Plan
6. 30-Day TikTok Growth Action Plan
"""
            report_box = st.empty()
            full_text = ""
            try:
                for piece in generate_report_stream(tt_prompt):
                    full_text += piece
                    report_box.markdown(full_text)
                tt_status_slot.empty()
                st.session_state.tt_report = full_text
                if not st.session_state.pro_unlocked:
                    increment_free_used(st.session_state.verified_email)
                log_usage_to_sheet(st.session_state.verified_email or "PRO", "TikTok", tt_url.strip())
            except Exception as e:
                tt_status_slot.empty()
                st.error(str(e))

    if st.session_state.tt_report:
        st.success(ui["done"])
        st.download_button(
            ui["download"],
            data=st.session_state.tt_report,
            file_name="TrendSutra_TikTok_Report.txt",
            mime="text/plain",
            use_container_width=True
        )
        st.markdown(st.session_state.tt_report)

# TAB 4: VIRAL SCRIPT GENERATOR
with tab_script:
    sc1, sc2, sc3 = st.columns([2.6, 1.4, 1.4])
    with sc1:
        script_topic = st.text_input("Topic", placeholder="Enter Video Topic (e.g., Best AI Tools for Students)...", label_visibility="collapsed")
    with sc2:
        script_platform = st.selectbox("Platform", ["YouTube Shorts (60s)", "Instagram Reels (45s)", "YouTube Long Video (8-10m)"], label_visibility="collapsed")
    with sc3:
        script_tone = st.selectbox("Tone", ["High Energy & Viral", "Storytelling & Emotional", "Educational & Crisp", "Comedy & Relatable"], label_visibility="collapsed")

    sb1, sb2 = st.columns([2, 3])
    with sb1:
        run_script = st.button(ui["gen_script"], key="btn_script", type="primary", use_container_width=True)
    with sb2:
        script_status_slot = st.empty()

    if run_script:
        if not script_topic.strip():
            st.warning(ui["paste_warn"])
        elif not st.session_state.pro_unlocked and free_left <= 0:
            st.error(ui["lock_err"])
        else:
            script_status_slot.markdown(f'<div class="loading-pill">{ui["generating"]}</div>', unsafe_allow_html=True)
            target_l = "Telugu (తెలుగు)" if "Auto-Detect" in report_lang else report_lang
            script_prompt = f"""
You are a viral short-form & YouTube scriptwriter ("సలహాదారు" / advisor).
Write a complete, ready-to-shoot viral script in **{target_l}** for a **{audience_scope}** audience.
Topic: **{script_topic.strip()}**
Format: **{script_platform}**
Style/Tone: **{script_tone}**

Use simple everyday spoken words (never use 'మెంటర్' in Telugu—use 'సలహాదారు'). Include:
### 🪝 1. 3 Scroll-Stopping Opening Hooks (0–3 Seconds)
- Give 3 different hook styles: Question Hook, Shocking Fact Hook, Curiosity Hook.
### 🎬 2. Second-by-Second Shooting Script (Voiceover + Visual Cues)
- Break down exact spoken lines alongside `[Visual / On-Screen Text / B-Roll]` cues.
### 📣 3. High-Converting Call to Action (CTA)
- Exact closing line to boost comments, shares, and subscribers.
### 🎵 4. BGM, Sound Effects (SFX) & Thumbnail Title Ideas
- Suggest suitable background music vibe, sound effects, and 3 clickable titles.
"""
            report_box = st.empty()
            full_text = ""
            try:
                for piece in generate_report_stream(script_prompt):
                    full_text += piece
                    report_box.markdown(full_text)
                script_status_slot.empty()
                st.session_state.script_report = full_text
                if not st.session_state.pro_unlocked:
                    increment_free_used(st.session_state.verified_email)
                log_usage_to_sheet(st.session_state.verified_email or "PRO", "ScriptGen", script_topic.strip())
            except Exception as e:
                script_status_slot.empty()
                st.error(str(e))

    if st.session_state.script_report:
        st.success(ui["done"])
        st.download_button(
            ui["download"],
            data=st.session_state.script_report,
            file_name="TrendSutra_Viral_Script.txt",
            mime="text/plain",
            use_container_width=True
        )
        st.markdown(st.session_state.script_report)

# TAB 5: AI THUMBNAIL CHECKER & SCORER
with tab_thumb:
    th1, th2 = st.columns([2.5, 2.5])
    with th1:
        uploaded_thumb = st.file_uploader("Upload Thumbnail Image (JPG/PNG)", type=["jpg", "jpeg", "png"])
    with th2:
        thumb_yt_url = st.text_input("Or Paste YouTube Video Link to Fetch Thumbnail", placeholder="https://youtube.com/watch?v=...")
        thumb_title_ctx = st.text_input("Video Title (Optional for CTR match)", placeholder="Enter your video title...")

    tb1, tb2 = st.columns([2, 3])
    with tb1:
        run_thumb = st.button(ui["gen_thumb"], key="btn_thumb", type="primary", use_container_width=True)
    with tb2:
        thumb_status_slot = st.empty()

    if run_thumb:
        pil_img = None
        if uploaded_thumb is not None:
            try:
                from PIL import Image
                pil_img = Image.open(uploaded_thumb)
            except Exception as ie:
                st.error(f"Image load error: {ie}")
        elif thumb_yt_url.strip():
            vid_id = extract_youtube_id(thumb_yt_url.strip())
            if vid_id:
                for quality in ["maxresdefault.jpg", "hqdefault.jpg"]:
                    try:
                        img_r = requests.get(f"https://img.youtube.com/vi/{vid_id}/{quality}", timeout=6)
                        if img_r.status_code == 200 and len(img_r.content) > 2000:
                            from PIL import Image
                            import io
                            pil_img = Image.open(io.BytesIO(img_r.content))
                            break
                    except Exception:
                        continue
            else:
                st.error(ui["bad_link"])

        if pil_img is None:
            st.warning("దయచేసి థంబ్‌నెయిల్ ఇమేజ్ అప్‌లోడ్ చేయండి లేదా సరైన YouTube లింక్ ఇవ్వండి.")
        elif not st.session_state.pro_unlocked and free_left <= 0:
            st.error(ui["lock_err"])
        else:
            st.image(pil_img, caption="Analyzed Thumbnail Preview", width=360)
            thumb_status_slot.markdown(f'<div class="loading-pill">{ui["generating"]}</div>', unsafe_allow_html=True)
            target_l = "Telugu (తెలుగు)" if "Auto-Detect" in report_lang else report_lang
            thumb_prompt = f"""
You are an expert YouTube Thumbnail & CTR Optimization advisor ("సలహాదారు" / advisor).
Analyze this thumbnail image in **{target_l}** for a **{audience_scope}** audience using simple everyday spoken words (never use 'మెంటర్' in Telugu—use 'సలహాదారు').
Video Title Context: {thumb_title_ctx.strip() or 'Not provided'}

Provide a detailed audit with:
### 🏆 1. Overall CTR Virality Score: XX / 100
- Give a clear score out of 100 and explain why in 2 lines.
### 📱 2. Mobile Screen Readability Check
- Can viewers read the text easily on a small mobile screen? Is there too much text?
### 🎨 3. Color Contrast, Face Emotion & Visual Focus
- Evaluate background vs foreground colors, facial expressions, and eye-tracking focal point.
### 🛠️ 4. Top 3 Actionable Fixes to Double Clicks
- Give 3 exact changes (e.g., exact 3-word replacement text, color tweak, zoom/crop advice).
### ✨ 5. 3 Better Thumbnail Text Variations
- Suggest 3 short, punchy 2-to-4 word text overlays for this thumbnail.
"""
            report_box = st.empty()
            full_text = ""
            try:
                for piece in generate_report_stream([thumb_prompt, pil_img]):
                    full_text += piece
                    report_box.markdown(full_text)
                thumb_status_slot.empty()
                st.session_state.thumb_report = full_text
                if not st.session_state.pro_unlocked:
                    increment_free_used(st.session_state.verified_email)
                log_usage_to_sheet(st.session_state.verified_email or "PRO", "ThumbnailAI", thumb_yt_url.strip() or "UploadedImage")
            except Exception as e:
                thumb_status_slot.empty()
                st.error(str(e))

    if st.session_state.thumb_report:
        st.success(ui["done"])
        st.download_button(
            ui["download"],
            data=st.session_state.thumb_report,
            file_name="TrendSutra_Thumbnail_Audit.txt",
            mime="text/plain",
            use_container_width=True
        )
        st.markdown(st.session_state.thumb_report)
