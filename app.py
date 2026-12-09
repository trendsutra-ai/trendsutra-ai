import requests
import streamlit as st

# --- Google Sheets Visitor Tracker (Admin Only View) ---
SHEET_URL = "మీ_GOOGLE_APPS_SCRIPT_URL_ఇక్కడ_పేస్ట్_చేయండి"

if "counted" not in st.session_state:
    st.session_state.counted = True
    try:
        res = requests.get(f"{SHEET_URL}?add=1", timeout=5)
        st.session_state.total_visitors = res.text.strip()
    except Exception:
        st.session_state.total_visitors = "N/A"

# సాధారణ యూజర్లకు ఇది కనిపించదు; కేవలం ?admin=1 తో ఓపెన్ చేస్తే మీకు మాత్రమే కనిపిస్తుంది
if st.query_params.get("admin") == "1":
    st.sidebar.success(
        f"👀 Total Visitors: {st.session_state.get('total_visitors', '0')}"
    )

import streamlit as st
from google import genai
from google.genai import types
from googleapiclient.discovery import build
import re
import os
import base64
import requests
import random
import smtplib
from email.mime.text import MIMEText
from datetime import datetime
import threading

# --- 1. PAGE CONFIG ---
page_icon = "logo.png" if os.path.exists("logo.png") else "📊"
st.set_page_config(page_title="TrendSutra AI - 1 AI • 1 India", page_icon=page_icon, layout="wide", initial_sidebar_state="expanded")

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

RAZORPAY_1M = "https://rzp.io/rzp/yop8jYS"
RAZORPAY_12M = "https://rzp.io/rzp/sjonGmqw"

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
        "otp_sent": "కి 4-అంకెల OTP పంపబడింది! ఇన్‌బాక్స్ / Spam చెక్ చేయండి.",
        "otp_ph": "4-అంకెల OTP",
        "verify_btn": "OTP నిర్ధారించండి ✅",
        "otp_err": "❌ తప్పు OTP! దయచేసి మళ్ళీ చెక్ చేయండి.",
        "invalid_email": "❌ సరైన Email ID ఎంటర్ చేయండి.",
        "temp_email": "❌ తాత్కాలిక ఈమెయిల్ అనుమతించబడదు.",
        "free_left": "ఉచిత రిపోర్ట్‌లు మిగిలాయి",
        "free_done": "మీ 20 ఉచిత రిపోర్ట్‌లు పూర్తయ్యాయి!",
        "login_for_free": "లాగిన్ అయి 20 ఉచిత రిపోర్ట్‌లు పొందండి",
        "login_first": "🔒 దయచేసి ముందుగా పైన Gmail లేదా Email OTP తో లాగిన్ అవ్వండి (20 ఉచిత రిపోర్ట్‌ల కోసం).",
        "gen_yt": "గ్రోత్ రిపోర్ట్ తయారు చేయండి 🔍",
        "gen_ig": "Instagram రిపోర్ట్ తయారు చేయండి 🔍",
        "gen_tt": "TikTok రిపోర్ట్ తయారు చేయండి 🔍",
        "fetching": "🔄 వీడియో వివరాలు & కామెంట్లు సేకరిస్తోంది... ⏳",
        "generating": "⚡ రిపోర్ట్ తయారవుతోంది... ⏳",
        "done": "✅ గ్రోత్ ఆడిట్ రిపోర్ట్ సిద్ధమైంది!",
        "download": "📥 పూర్తి రిపోర్ట్ డౌన్‌లోడ్ చేయండి (.txt)",
        "paste_warn": "దయచేసి వీడియో లింక్ పేస్ట్ చేయండి.",
        "lock_err": "🔒 మీ 20 ఉచిత రిపోర్ట్‌లు పూర్తయ్యాయి! అన్‌లిమిటెడ్ కోసం ఎడమ వైపు Pro Plan తీసుకోండి.",
        "bad_link": "❌ సరైన వీడియో లింక్ ఇవ్వండి.",
        "no_data": "❌ వీడియో వివరాలు పొందలేకపోయాము. Public లో ఉందో లేదో చూడండి."
    },
    "Hindi": {
        "email_ph": "अपना Email ID दर्ज करें...",
        "send_otp": "OTP भेजें 📩",
        "otp_sent": "पर 4-अंकों का OTP भेजा गया है! इनबॉक्स / स्पैम देखें।",
        "otp_ph": "4-अंकों का OTP",
        "verify_btn": "OTP सत्यापित करें ✅",
        "otp_err": "❌ गलत OTP! कृपया पुनः जांचें।",
        "invalid_email": "❌ सही Email ID दर्ज करें।",
        "temp_email": "❌ अस्थायी ईमेल मान्य नहीं है।",
        "free_left": "मुफ्त रिपोर्ट शेष हैं",
        "free_done": "आपकी 20 मुफ्त रिपोर्ट पूरी हो गई हैं!",
        "login_for_free": "लॉगिन करें और 20 मुफ्त रिपोर्ट पाएं",
        "login_first": "🔒 कृपया पहले ऊपर Gmail या Email OTP से लॉगिन करें (20 मुफ्त रिपोर्ट के लिए)।",
        "gen_yt": "ग्रोथ रिपोर्ट बनाएं 🔍",
        "gen_ig": "Instagram रिपोर्ट बनाएं 🔍",
        "gen_tt": "TikTok रिपोर्ट बनाएं 🔍",
        "fetching": "🔄 वीडियो विवरण और कमेंट्स लिए जा रहे हैं... ⏳",
        "generating": "⚡ रिपोर्ट तैयार हो रही है... ⏳",
        "done": "✅ ग्रोथ ऑडिट रिपोर्ट तैयार है!",
        "download": "📥 पूरी रिपोर्ट डाउनलोड करें (.txt)",
        "paste_warn": "कृपया वीडियो लिंक पेस्ट करें।",
        "lock_err": "🔒 आपकी 20 मुफ्त रिपोर्ट पूरी हो गई हैं! अनलिमिटेड के लिए Pro Plan लें।",
        "bad_link": "❌ सही वीडियो लिंक दर्ज करें।",
        "no_data": "❌ वीडियो डेटा नहीं मिल सका। जांचें कि वीडियो Public है।"
    },
    "Tamil": {
        "email_ph": "உங்கள் Email ID ஐ உள்ளிடவும்...",
        "send_otp": "OTP அனுப்பு 📩",
        "otp_sent": "க்கு 4-இலக்க OTP அனுப்பப்பட்டுள்ளது! Inbox / Spam பார்க்கவும்.",
        "otp_ph": "4-இலக்க OTP",
        "verify_btn": "OTP சரிபார் ✅",
        "otp_err": "❌ தவறான OTP! மீண்டும் சரிபார்க்கவும்.",
        "invalid_email": "❌ சரியான Email ID ஐ உள்ளிடவும்.",
        "temp_email": "❌ தற்காலிக மின்னஞ்சல் அனுமதிக்கப்படாது.",
        "free_left": "இலவச அறிக்கைகள் மீதமுள்ளன",
        "free_done": "உங்கள் 20 இலவச அறிக்கைகள் முடிந்துவிட்டன!",
        "login_for_free": "உள்நுழைந்து 20 இலவச அறிக்கைகளைப் பெறுங்கள்",
        "login_first": "🔒 முதலில் மேலே Gmail அல்லது Email OTP மூலம் உள்நுழையவும் (20 இலவச அறிக்கைகளுக்கு).",
        "gen_yt": "வளர்ச்சி அறிக்கையை உருவாக்கு 🔍",
        "gen_ig": "Instagram அறிக்கையை உருவாக்கு 🔍",
        "gen_tt": "TikTok அறிக்கையை உருவாக்கு 🔍",
        "fetching": "🔄 வீடியோ விவரங்கள் சேகரிக்கப்படுகின்றன... ⏳",
        "generating": "⚡ அறிக்கை உருவாக்கப்படுகிறது... ⏳",
        "done": "✅ வளர்ச்சி அறிக்கை தயாராகிவிட்டது!",
        "download": "📥 முழு அறிக்கையைப் பதிவிறக்கவும் (.txt)",
        "paste_warn": "வீடியோ இணைப்பை ஒட்டவும்.",
        "lock_err": "🔒 உங்கள் 20 இலவச அறிக்கைகள் முடிந்துவிட்டன! Pro Plan பெறவும்.",
        "bad_link": "❌ சரியான வீடியோ இணைப்பை வழங்கவும்.",
        "no_data": "❌ வீடியோ விவரங்களைப் பெற முடியவில்லை."
    },
    "Kannada": {
        "email_ph": "ನಿಮ್ಮ Email ID ನಮೂದಿಸಿ...",
        "send_otp": "OTP ಕಳುಹಿಸಿ 📩",
        "otp_sent": "ಗೆ 4-ಅಂಕಿಯ OTP ಕಳುಹಿಸಲಾಗಿದೆ! ಇನ್‌ಬಾಕ್ಸ್ / ಸ್ಪ್ಯಾಮ್ ಪರಿಶೀಲಿಸಿ.",
        "otp_ph": "4-ಅಂಕಿಯ OTP",
        "verify_btn": "OTP ದೃಢೀಕರಿಸಿ ✅",
        "otp_err": "❌ ತಪ್ಪಾದ OTP! ದಯವಿಟ್ಟು ಮತ್ತೆ ಪರಿಶೀಲಿಸಿ.",
        "invalid_email": "❌ ಸರಿಯಾದ Email ID ನಮೂದಿಸಿ.",
        "temp_email": "❌ ತಾತ್ಕಾಲಿಕ ಇಮೇಲ್ ಅನುಮತಿಸಲಾಗುವುದಿಲ್ಲ.",
        "free_left": "ಉಚಿತ ವರದಿಗಳು ಉಳಿದಿವೆ",
        "free_done": "ನಿಮ್ಮ 20 ಉಚಿತ ವರದಿಗಳು ಪೂರ್ಣಗೊಂಡಿವೆ!",
        "login_for_free": "ಲಾಗಿನ್ ಮಾಡಿ 20 ಉಚಿತ ವರದಿಗಳನ್ನು ಪಡೆಯಿರಿ",
        "login_first": "🔒 ದಯವಿಟ್ಟು ಮೊದಲು ಮೇಲೆ Gmail ಅಥವಾ Email OTP ಮೂಲಕ ಲಾಗಿನ್ ಮಾಡಿ (20 ಉಚಿತ ವರದಿಗಳಿಗಾಗಿ).",
        "gen_yt": "ಗ್ರೋತ್ ವರದಿ ತಯಾರಿಸಿ 🔍",
        "gen_ig": "Instagram ವರದಿ ತಯಾರಿಸಿ 🔍",
        "gen_tt": "TikTok ವರದಿ ತಯಾರಿಸಿ 🔍",
        "fetching": "🔄 ವೀಡಿಯೊ ವಿವರಗಳನ್ನು ಸಂಗ್ರಹಿಸಲಾಗುತ್ತಿದೆ... ⏳",
        "generating": "⚡ ವರದಿ ಸಿದ್ಧವಾಗುತ್ತಿದೆ... ⏳",
        "done": "✅ ಗ್ರೋತ್ ವರದಿ ಸಿದ್ಧವಾಗಿದೆ!",
        "download": "📥 ಪೂರ್ಣ ವರದಿ ಡೌನ್‌ಲೋಡ್ ಮಾಡಿ (.txt)",
        "paste_warn": "ದಯವಿಟ್ಟು ವೀಡಿಯೊ ಲಿಂಕ್ ಅಂಟಿಸಿ.",
        "lock_err": "🔒 ನಿಮ್ಮ 20 ಉಚಿತ ವರದಿಗಳು ಮುಗಿದಿವೆ! Pro Plan ತೆಗೆದುಕೊಳ್ಳಿ.",
        "bad_link": "❌ ಸರಿಯಾದ ವೀಡಿಯೊ ಲಿಂಕ್ ನೀಡಿ.",
        "no_data": "❌ ವೀಡಿಯೊ ವಿವರಗಳನ್ನು ಪಡೆಯಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ."
    },
    "Malayalam": {
        "email_ph": "നിങ്ങളുടെ Email ID നൽകുക...",
        "send_otp": "OTP അയയ്ക്കുക 📩",
        "otp_sent": "ലേക്ക് 4-അക്ക OTP അയച്ചിട്ടുണ്ട്! ഇൻബോക്സ് / സ്പാം പരിശോധിക്കുക.",
        "otp_ph": "4-അക്ക OTP",
        "verify_btn": "OTP സ്ഥിരീകരിക്കുക ✅",
        "otp_err": "❌ തെറ്റായ OTP! വീണ്ടും പരിശോധിക്കുക.",
        "invalid_email": "❌ ശരിയായ Email ID നൽകുക.",
        "temp_email": "❌ താൽക്കാലിക ഇമെയിൽ അനുവദനീയമല്ല.",
        "free_left": "സൗജന്യ റിപ്പോർട്ടുകൾ ബാക്കിയുണ്ട്",
        "free_done": "നിങ്ങളുടെ 20 സൗജന്യ റിപ്പോർട്ടുകൾ പൂർത്തിയായി!",
        "login_for_free": "ലോഗിൻ ചെയ്ത് 20 സൗജന്യ റിപ്പോർട്ടുകൾ നേടുക",
        "login_first": "🔒 ദയവായി ആദ്യം മുകളിൽ Gmail അല്ലെങ്കിൽ Email OTP വഴി ലോഗിൻ ചെയ്യുക (20 സൗജന്യ റിപ്പോർട്ടുകൾക്കായി).",
        "gen_yt": "ഗ്രോത്ത് റിപ്പോർട്ട് തയ്യാറാക്കുക 🔍",
        "gen_ig": "Instagram റിപ്പോർട്ട് തയ്യാറാക്കുക 🔍",
        "gen_tt": "TikTok റിപ്പോർട്ട് തയ്യാറാക്കുക 🔍",
        "fetching": "🔄 വീഡിയോ വിവരങ്ങൾ ശേഖരിക്കുന്നു... ⏳",
        "generating": "⚡ റിപ്പോർട്ട് തയ്യാറാകുന്നു... ⏳",
        "done": "✅ ഗ്രോത്ത് റിപ്പോർട്ട് തയ്യാറായി!",
        "download": "📥 പൂർണ്ണ റിപ്പോർട്ട് ഡൗൺലോഡ് ചെയ്യുക (.txt)",
        "paste_warn": "ദയവായി വീഡിയോ ലിങ്ക് പേസ്റ്റ് ചെയ്യുക.",
        "lock_err": "🔒 നിങ്ങളുടെ 20 സൗജന്യ റിപ്പോർട്ടുകൾ തീർന്നു! Pro Plan എടുക്കുക.",
        "bad_link": "❌ ശരിയായ വീഡിയോ ലിങ്ക് നൽകുക.",
        "no_data": "❌ വീഡിയോ വിവരങ്ങൾ ലഭ്യമായില്ല."
    },
    "Marathi": {
        "email_ph": "तुमचा Email ID टाका...",
        "send_otp": "OTP पाठवा 📩",
        "otp_sent": "वर 4-अंकी OTP पाठवला आहे! इनबॉक्स / स्पॅम तपासा.",
        "otp_ph": "4-अंकी OTP",
        "verify_btn": "OTP सत्यापित करा ✅",
        "otp_err": "❌ चुकीचा OTP! कृपया पुन्हा तपासा.",
        "invalid_email": "❌ योग्य Email ID टाका.",
        "temp_email": "❌ तात्पुरता ईमेल चालणार नाही.",
        "free_left": "मोफत रिपोर्ट शिल्लक आहेत",
        "free_done": "तुमचे 20 मोफत रिपोर्ट पूर्ण झाले आहेत!",
        "login_for_free": "लॉगिन करा आणि 20 मोफत रिपोर्ट मिळवा",
        "login_first": "🔒 कृपया आधी वर Gmail किंवा Email OTP ने लॉगिन करा (20 मोफत रिपोर्टसाठी).",
        "gen_yt": "ग्रोथ रिपोर्ट तयार करा 🔍",
        "gen_ig": "Instagram रिपोर्ट तयार करा 🔍",
        "gen_tt": "TikTok रिपोर्ट तयार करा 🔍",
        "fetching": "🔄 व्हिडिओ माहिती गोळा केली जात आहे... ⏳",
        "generating": "⚡ रिपोर्ट तयार होत आहे... ⏳",
        "done": "✅ ग्रोथ ऑडिट रिपोर्ट तयार आहे!",
        "download": "📥 संपूर्ण रिपोर्ट डाउनलोड करा (.txt)",
        "paste_warn": "कृपया व्हिडिओ लिंक पेस्ट करा.",
        "lock_err": "🔒 तुमचे 20 मोफत रिपोर्ट संपले आहेत! Pro Plan घ्या.",
        "bad_link": "❌ योग्य व्हिडिओ लिंक द्या.",
        "no_data": "❌ व्हिडिओ माहिती मिळू शकली नाही."
    },
    "Bengali": {
        "email_ph": "আপনার Email ID লিখুন...",
        "send_otp": "OTP পাঠান 📩",
        "otp_sent": "-এ 4-অঙ্কের OTP পাঠানো হয়েছে! ইনবক্স / স্প্যাম দেখুন।",
        "otp_ph": "4-অঙ্কের OTP",
        "verify_btn": "OTP যাচাই করুন ✅",
        "otp_err": "❌ ভুল OTP! অনুগ্রহ করে আবার দেখুন।",
        "invalid_email": "❌ সঠিক Email ID লিখুন।",
        "temp_email": "❌ অস্থায়ী ইমেল গ্রহণযোগ্য নয়।",
        "free_left": "বিনামূল্যে রিপোর্ট বাকি আছে",
        "free_done": "আপনার ২০টি বিনামূল্যে রিপোর্ট শেষ হয়েছে!",
        "login_for_free": "লগইন করে ২০টি বিনামূল্যে রিপোর্ট পান",
        "login_first": "🔒 অনুগ্রহ করে প্রথমে উপরে Gmail বা Email OTP দিয়ে লগইন করুন (২০টি বিনামূল্যে রিপোর্টের জন্য)।",
        "gen_yt": "গ্রোথ রিপোর্ট তৈরি করুন 🔍",
        "gen_ig": "Instagram রিপোর্ট তৈরি করুন 🔍",
        "gen_tt": "TikTok রিপোর্ট তৈরি করুন 🔍",
        "fetching": "🔄 ভিডিওর তথ্য সংগ্রহ করা হচ্ছে... ⏳",
        "generating": "⚡ রিপোর্ট তৈরি হচ্ছে... ⏳",
        "done": "✅ গ্রোথ অডিট রিপোর্ট তৈরি হয়েছে!",
        "download": "📥 সম্পূর্ণ রিপোর্ট ডাউনলোড করুন (.txt)",
        "paste_warn": "অনুগ্রহ করে ভিডিও লিংক পেস্ট করুন।",
        "lock_err": "🔒 আপনার ৩টি ফ্রি রিপোর্ট শেষ! আনলিমিটেডের জন্য Pro Plan নিন।",
        "bad_link": "❌ সঠিক ভিডিও লিংক দিন।",
        "no_data": "❌ ভিডিওর তথ্য পাওয়া যায়নি।"
    },
    "Gujarati": {
        "email_ph": "તમારું Email ID દાખલ કરો...",
        "send_otp": "OTP મોકલો 📩",
        "otp_sent": "પર 4-અંકનો OTP મોકલવામાં આવ્યો છે! ઇનબોક્સ / સ્પામ તપાસો.",
        "otp_ph": "4-અંકનો OTP",
        "verify_btn": "OTP ચકાસો ✅",
        "otp_err": "❌ ખોટો OTP! કૃપા કરીને ફરી તપાસો.",
        "invalid_email": "❌ સાચું Email ID દાખલ કરો.",
        "temp_email": "❌ કામચલાઉ ઇમેઇલ માન્ય નથી.",
        "free_left": "મફત રિપોર્ટ બાકી છે",
        "free_done": "તમારા 20 મફત રિપોર્ટ પૂરા થઈ ગયા છે!",
        "login_for_free": "લોગિન કરો અને 20 મફત રિપોર્ટ મેળવો",
        "login_first": "🔒 કૃપા કરીને પહેલા ઉપર Gmail અથવા Email OTP થી લોગિન કરો (20 મફત રિપોર્ટ માટે).",
        "gen_yt": "ગ્રોથ રિપોર્ટ બનાવો 🔍",
        "gen_ig": "Instagram રિપોર્ટ બનાવો 🔍",
        "gen_tt": "TikTok રિપોર્ટ બનાવો 🔍",
        "fetching": "🔄 વિડિયો વિગતો મેળવવામાં આવી રહી છે... ⏳",
        "generating": "⚡ રિપોર્ટ તૈયાર થઈ રહ્યો છે... ⏳",
        "done": "✅ ગ્રોથ ઓડિટ રિપોર્ટ તૈયાર છે!",
        "download": "📥 સંપૂર્ણ રિપોર્ટ ડાઉનલોડ કરો (.txt)",
        "paste_warn": "કૃપા કરીને વિડિયો લિંક પેસ્ટ કરો.",
        "lock_err": "🔒 તમારા 20 મફત રિપોર્ટ પૂરા થઈ ગયા છે! Pro Plan લો.",
        "bad_link": "❌ સાચી વિડિયો લિંક આપો.",
        "no_data": "❌ વિડિયો વિગતો મળી શકી નથી."
    },
    "Punjabi": {
        "email_ph": "ਆਪਣਾ Email ID ਦਰਜ ਕਰੋ...",
        "send_otp": "OTP ਭੇਜੋ 📩",
        "otp_sent": "ਤੇ 4-ਅੰਕਾਂ ਦਾ OTP ਭੇਜਿਆ ਗਿਆ ਹੈ! ਇਨਬਾਕਸ / ਸਪੈਮ ਚੈੱਕ ਕਰੋ।",
        "otp_ph": "4-ਅੰਕਾਂ ਦਾ OTP",
        "verify_btn": "OTP ਪੁਸ਼ਟੀ ਕਰੋ ✅",
        "otp_err": "❌ ਗਲਤ OTP! ਕਿਰਪਾ ਕਰਕੇ ਦੁਬਾਰਾ ਚੈੱਕ ਕਰੋ।",
        "invalid_email": "❌ ਸਹੀ Email ID ਦਰਜ ਕਰੋ।",
        "temp_email": "❌ ਅਸਥਾਈ ਈਮੇਲ ਮਨਜ਼ੂਰ ਨਹੀਂ ਹੈ।",
        "free_left": "ਮੁਫ਼ਤ ਰਿਪੋਰਟਾਂ ਬਾਕੀ ਹਨ",
        "free_done": "ਤੁਹਾਡੀਆਂ 20 ਮੁਫ਼ਤ ਰਿਪੋਰਟਾਂ ਪੂਰੀਆਂ ਹੋ ਗਈਆਂ ਹਨ!",
        "login_for_free": "ਲੌਗਇਨ ਕਰੋ ਅਤੇ 20 ਮੁਫ਼ਤ ਰਿਪੋਰਟਾਂ ਪਾਓ",
        "login_first": "🔒 ਕਿਰਪਾ ਕਰਕੇ ਪਹਿਲਾਂ ਉੱਪਰ Gmail ਜਾਂ Email OTP ਰਾਹੀਂ ਲੌਗਇਨ ਕਰੋ (20 ਮੁਫ਼ਤ ਰਿਪੋਰਟਾਂ ਲਈ)।",
        "gen_yt": "ਗਰੋਥ ਰਿਪੋਰਟ ਤਿਆਰ ਕਰੋ 🔍",
        "gen_ig": "Instagram ਰਿਪੋਰਟ ਤਿਆਰ ਕਰੋ 🔍",
        "gen_tt": "TikTok ਰਿਪੋਰਟ ਤਿਆਰ ਕਰੋ 🔍",
        "fetching": "🔄 ਵੀਡੀਓ ਵੇਰਵੇ ਲਏ ਜਾ ਰਹੇ ਹਨ... ⏳",
        "generating": "⚡ ਰਿਪੋਰਟ ਤਿਆਰ ਹੋ ਰਹੀ ਹੈ... ⏳",
        "done": "✅ ਗਰੋਥ ਆਡਿਟ ਰਿਪੋਰਟ ਤਿਆਰ ਹੈ!",
        "download": "📥 ਪੂਰੀ ਰਿਪੋਰਟ ਡਾਊਨਲੋਡ ਕਰੋ (.txt)",
        "paste_warn": "ਕਿਰਪਾ ਕਰਕੇ ਵੀਡੀਓ ਲਿੰਕ ਪੇਸਟ ਕਰੋ।",
        "lock_err": "🔒 ਤੁਹਾਡੀਆਂ 20 ਮੁਫ਼ਤ ਰਿਪੋਰਟਾਂ ਖ਼ਤਮ ਹੋ ਗਈਆਂ ਹਨ! Pro Plan ਲਓ।",
        "bad_link": "❌ ਸਹੀ ਵੀਡੀਓ ਲਿੰਕ ਦਿਓ।",
        "no_data": "❌ ਵੀਡੀਓ ਡਾਟਾ ਨਹੀਂ ਮਿਲ ਸਕਿਆ।"
    },
    "Odia": {
        "email_ph": "ଆପଣଙ୍କ Email ID ଦିଅନ୍ତୁ...",
        "send_otp": "OTP ପଠାନ୍ତୁ 📩",
        "otp_sent": "କୁ 4-ଅଙ୍କ ବିଶିଷ୍ଟ OTP ପଠାଯାଇଛି! ଇନବକ୍ସ / ସ୍ପାମ୍ ଯାଞ୍ଚ କରନ୍ତୁ।",
        "otp_ph": "4-ଅଙ୍କ OTP",
        "verify_btn": "OTP ଯାଞ୍ଚ କରନ୍ତୁ ✅",
        "otp_err": "❌ ଭୁଲ୍ OTP! ଦୟାକରି ପୁଣି ଯାଞ୍ଚ କରନ୍ତୁ।",
        "invalid_email": "❌ ସଠିକ୍ Email ID ଦିଅନ୍ତୁ।",
        "temp_email": "❌ ଅସ୍ଥାୟୀ ଇମେଲ୍ ଗ୍ରହଣୀୟ ନୁହେଁ।",
        "free_left": "ମାଗଣା ରିପୋର୍ଟ ବାକି ଅଛି",
        "free_done": "ଆପଣଙ୍କର 20ଟି ମାଗଣା ରିପୋର୍ଟ ଶେଷ ହୋଇଛି!",
        "login_for_free": "ଲଗଇନ୍ କରି 20ଟି ମାଗଣା ରିପୋର୍ଟ ପାଆନ୍ତୁ",
        "login_first": "🔒 ଦୟାକରି ପ୍ରଥମେ ଉପରେ Gmail କିମ୍ବା Email OTP ଦ୍ୱାରା ଲଗଇନ୍ କରନ୍ତୁ (20ଟି ମାଗଣା ରିପୋର୍ଟ ପାଇଁ)।",
        "gen_yt": "ଗ୍ରୋଥ୍ ରିପୋର୍ଟ ତିଆରି କରନ୍ତୁ 🔍",
        "gen_ig": "Instagram ରିପୋର୍ଟ ତିଆରି କରନ୍ତୁ 🔍",
        "gen_tt": "TikTok ରିପୋର୍ଟ ତିଆରି କରନ୍ତୁ 🔍",
        "fetching": "🔄 ଭିଡିଓ ତଥ୍ୟ ସଂଗ୍ରହ କରାଯାଉଛି... ⏳",
        "generating": "⚡ ରିପୋର୍ଟ ପ୍ରସ୍ତୁତ ହେଉଛି... ⏳",
        "done": "✅ ଗ୍ରୋଥ୍ ଅଡିଟ୍ ରିପୋର୍ଟ ପ୍ରସ୍ତୁତ!",
        "download": "📥 ସମ୍ପୂର୍ଣ୍ଣ ରିପୋର୍ଟ ଡାଉନଲୋଡ୍ କରନ୍ତୁ (.txt)",
        "paste_warn": "ଦୟାକରି ଭିଡିଓ ଲିଙ୍କ୍ ପେଷ୍ଟ କରନ୍ତୁ।",
        "lock_err": "🔒 ଆପଣଙ୍କର 20ଟି ମାଗଣା ରିପୋର୍ଟ ଶେଷ ହୋଇଛି! Pro Plan ନିଅନ୍ତୁ।",
        "bad_link": "❌ ସଠିକ୍ ଭିଡିଓ ଲିଙ୍କ୍ ଦିଅନ୍ତୁ।",
        "no_data": "❌ ଭିଡିଓ ତଥ୍ୟ ମିଳିପାରିଲା ନାହିଁ।"
    },
    "Assamese": {
        "email_ph": "আপোনাৰ Email ID লিখক...",
        "send_otp": "OTP পঠাওক 📩",
        "otp_sent": "লৈ ৬-অংকৰ OTP পঠোৱা হৈছে! ইনবক্স / স্পেম চাওক।",
        "otp_ph": "৬-অংকৰ OTP",
        "verify_btn": "OTP নিশ্চিত কৰক ✅",
        "otp_err": "❌ ভুল OTP! অনুগ্ৰহ কৰি পুনৰ চাওক।",
        "invalid_email": "❌ সঠিক Email ID লিখক।",
        "temp_email": "❌ অস্থায়ী ইমেইল গ্ৰহণযোগ্য নহয়।",
        "free_left": "বিনামূলীয়া ৰিপৰ্ট বাকী আছে",
        "free_done": "আপোনাৰ ৩টা বিনামূলীয়া ৰিপৰ্ট সম্পূৰ্ণ হৈছে!",
        "login_for_free": "লগইন কৰি ৩টা বিনামূলীয়া ৰিপৰ্ট পাওক",
        "login_first": "🔒 অনুগ্ৰহ কৰি প্ৰথমে ওপৰত Gmail বা Email OTP ৰে লগইন কৰক (৩টা বিনামূলীয়া ৰিপৰ্টৰ বাবে)।",
        "gen_yt": "গ্ৰোথ ৰিপৰ্ট তৈয়াৰ কৰক 🔍",
        "gen_ig": "Instagram ৰিপৰ্ট তৈয়াৰ কৰক 🔍",
        "gen_tt": "TikTok ৰিপৰ্ট তৈয়াৰ কৰক 🔍",
        "fetching": "🔄 ভিডিঅ'ৰ তথ্য সংগ্ৰহ কৰা হৈছে... ⏳",
        "generating": "⚡ ৰিপৰ্ট তৈয়াৰ হৈ আছে... ⏳",
        "done": "✅ গ্ৰোথ অডিট ৰিপৰ্ট সাজু হৈছে!",
        "download": "📥 সম্পূৰ্ণ ৰিপৰ্ট ডাউনলোড কৰক (.txt)",
        "paste_warn": "অনুগ্ৰহ কৰি ভিডিঅ' লিংক পেষ্ট কৰক।",
        "lock_err": "🔒 আপোনাৰ ৩টা বিনামূলীয়া ৰিপৰ্ট শেষ হৈছে! Pro Plan লওক।",
        "bad_link": "❌ সঠিক ভিডিঅ' লিংক দিয়ক।",
        "no_data": "❌ ভিডিঅ'ৰ তথ্য পোৱা নগ'ল।"
    },
    "Urdu": {
        "email_ph": "اپنا Email ID درج کریں...",
        "send_otp": "OTP بھیجیں 📩",
        "otp_sent": "پر 4 ہندسوں کا OTP بھیج دیا گیا ہے! ان باکس / اسپام چیک کریں۔",
        "otp_ph": "4 ہندسوں کا OTP",
        "verify_btn": "OTP کی تصدیق کریں ✅",
        "otp_err": "❌ غلط OTP! براہ کرم دوبارہ چیک کریں۔",
        "invalid_email": "❌ درست Email ID درج کریں۔",
        "temp_email": "❌ عارضی ای میل قابل قبول نہیں ہے۔",
        "free_left": "مفت رپورٹس باقی ہیں",
        "free_done": "آپ کی 20 مفت رپورٹس مکمل ہو گئی ہیں!",
        "login_for_free": "لاگ ان کریں اور 20 مفت رپورٹس حاصل کریں",
        "login_first": "🔒 براہ کرم پہلے اوپر Gmail یا Email OTP سے لاگ ان کریں (20 مفت رپورٹس کے لیے)۔",
        "gen_yt": "گروتھ رپورٹ بنائیں 🔍",
        "gen_ig": "Instagram رپورٹ بنائیں 🔍",
        "gen_tt": "TikTok رپورٹ بنائیں 🔍",
        "fetching": "🔄 ویڈیو کی تفصیلات حاصل کی جا رہی ہیں... ⏳",
        "generating": "⚡ رپورٹ تیار ہو رہی ہے... ⏳",
        "done": "✅ گروتھ آڈٹ رپورٹ تیار ہے!",
        "download": "📥 مکمل رپورٹ ڈاؤن لوڈ کریں (.txt)",
        "paste_warn": "براہ کرم ویڈیو لنک پیسٹ کریں۔",
        "lock_err": "🔒 آپ کی 20 مفت رپورٹس ختم ہو گئی ہیں! Pro Plan لیں۔",
        "bad_link": "❌ درست ویڈیو لنک دیں۔",
        "no_data": "❌ ویڈیو کا ڈیٹا نہیں مل سکا۔"
    },
    "Bhojpuri": {
        "email_ph": "आपन Email ID डालीं...",
        "send_otp": "OTP भेजीं 📩",
        "otp_sent": "पर 4-अंक के OTP भेज दिहल गइल बा! इनबॉक्स / स्पैम देखीं।",
        "otp_ph": "4-अंक के OTP",
        "verify_btn": "OTP सत्यापित करीं ✅",
        "otp_err": "❌ गलत OTP बा! फेर से जाँच करीं।",
        "invalid_email": "❌ सही Email ID डालीं।",
        "temp_email": "❌ टेम्प ईमेल मान्य नइखे।",
        "free_left": "फ्री रिपोर्ट बाचल बा",
        "free_done": "रउआ 20 गो फ्री रिपोर्ट पूरा हो गइल बा!",
        "login_for_free": "लॉगिन करीं आ 3 फ्री रिपोर्ट पाईं",
        "login_first": "🔒 कृपया पहिले ऊपर Gmail या Email OTP से लॉगिन करीं (20 गो फ्री रिपोर्ट खातिर)।",
        "gen_yt": "ग्रोथ रिपोर्ट बनाईं 🔍",
        "gen_ig": "Instagram रिपोर्ट बनाईं 🔍",
        "gen_tt": "TikTok रिपोर्ट बनाईं 🔍",
        "fetching": "🔄 वीडियो के जानकारी आ कमेंट्स जुटावल जा रहल बा... ⏳",
        "generating": "⚡ रिपोर्ट तैयार हो रहल बा... ⏳",
        "done": "✅ ग्रोथ ऑडिट रिपोर्ट तैयार बा!",
        "download": "📥 पूरा रिपोर्ट डाउनलोड करीं (.txt)",
        "paste_warn": "कृपया वीडियो लिंक पेस्ट करीं।",
        "lock_err": "🔒 रउआ 20 गो फ्री रिपोर्ट खतम हो गइल बा! Pro Plan लीं।",
        "bad_link": "❌ सही वीडियो लिंक दीं।",
        "no_data": "❌ वीडियो के जानकारी ना मिल पावल।"
    },
    "Default": {
        "email_ph": "Login with Mail ID...",
        "send_otp": "Send OTP 📩",
        "otp_sent": "— 4-digit OTP sent! Check Inbox / Spam.",
        "otp_ph": "Enter 4-digit OTP",
        "verify_btn": "Verify OTP ✅",
        "otp_err": "❌ Invalid OTP! Please check again.",
        "invalid_email": "❌ Please enter a valid Email ID.",
        "temp_email": "❌ Temporary email is not allowed.",
        "free_left": "Free Reports Left",
        "free_done": "Your 20 Free Reports are used!",
        "login_for_free": "Login to get 20 Free Reports",
        "login_first": "🔒 Please login first with Gmail or Email OTP above to claim your 20 Free Reports.",
        "gen_yt": "Generate Growth Report 🔍",
        "gen_ig": "Generate Instagram Report 🔍",
        "gen_tt": "Generate TikTok Report 🔍",
        "fetching": "🔄 Fetching video details & comments... ⏳",
        "generating": "⚡ Generating report... ⏳",
        "done": "✅ Growth Audit Report Ready!",
        "download": "📥 Download Complete Report (.txt)",
        "paste_warn": "Please paste a video link first.",
        "lock_err": "🔒 Your 20 Free Reports are used! Upgrade to Pro on the left.",
        "bad_link": "❌ Please enter a valid video link.",
        "no_data": "❌ Could not fetch video details. Make sure it is Public."
    }
}

def get_ui(lang_choice):
    if "Hinglish" in lang_choice:
        return UI_STRINGS["Hindi"]
    if "Telugu" in lang_choice or "Tenglish" in lang_choice:
        return UI_STRINGS["Telugu"]
    for key in ["Hindi", "Tamil", "Kannada", "Malayalam", "Marathi", "Bengali", "Gujarati", "Punjabi", "Odia", "Assamese", "Urdu", "Bhojpuri"]:
        if key in lang_choice:
            return UI_STRINGS[key]
    return UI_STRINGS["Default"]

# --- 4. CUSTOM COMPACT CSS ---
st.markdown("""
<style>
    [data-testid="stToolbarActions"], #MainMenu, footer, .stDeployButton { display: none !important; }
    header[data-testid="stHeader"] { background: transparent !important; pointer-events: none !important; }
    header[data-testid="stHeader"] * { pointer-events: auto !important; }
    [data-testid="stSidebarCollapsedControl"] {
        display: flex !important;
        visibility: visible !important;
        z-index: 99999 !important;
        position: fixed !important;
        left: 12px !important;
        top: 10px !important;
    }
    section[data-testid="stSidebar"][aria-expanded="true"] {
        width: 300px !important;
        min-width: 285px !important;
        max-width: 320px !important;
        flex: 0 0 300px !important;
    }
    section[data-testid="stSidebar"][aria-expanded="false"] {
        width: 0px !important;
        min-width: 0px !important;
        max-width: 0px !important;
        flex: 0 0 0px !important;
        overflow: hidden !important;
        padding: 0px !important;
        margin: 0px !important;
        border: none !important;
    }

    [data-testid="stAppViewContainer"] {
        display: flex !important;
        flex-direction: row !important;
        width: 100vw !important;
        max-width: 100vw !important;
        overflow-x: hidden !important;
    }
    section[data-testid="stMain"] {
        flex: 1 1 0% !important;
        width: 100% !important;
        min-width: 0 !important;
        max-width: 100% !important;
        display: flex !important;
        flex-direction: column !important;
        align-items: center !important;
        margin-left: 0 !important;
        margin-right: 0 !important;
    }
    section[data-testid="stMain"] > div[data-testid="stMainBlockContainer"],
    div[data-testid="stMainBlockContainer"].block-container {
        width: 100% !important;
        max-width: 1180px !important;
        padding-top: 0.65rem !important;
        padding-bottom: 0.75rem !important;
        padding-left: 1.5rem !important;
        padding-right: 1.5rem !important;
        margin-left: auto !important;
        margin-right: auto !important;
    }
    section[data-testid="stSidebar"] [data-testid="stSidebarHeader"] { height: 2.1rem !important; min-height: 2.1rem !important; padding: 0.25rem 0.6rem 0 0.6rem !important; }
    section[data-testid="stSidebar"] .block-container { padding-top: 0.35rem !important; padding-bottom: 0.35rem !important; }
    section[data-testid="stSidebar"] [data-testid="stVerticalBlock"] { gap: 0.35rem !important; }
    section[data-testid="stSidebar"] h3 { margin: 0.1rem 0 0.15rem 0 !important; font-size: 0.96rem !important; line-height: 1.3 !important; }
    section[data-testid="stSidebar"] hr { margin: 0.28rem 0 !important; }
    section[data-testid="stSidebar"] .stMarkdown p { margin-bottom: 0.15rem !important; font-size: 0.84rem !important; line-height: 1.35 !important; }

    .stApp {
        border: 2px solid #10b981 !important;
        box-sizing: border-box !important;
        min-height: 100vh !important;
    }
    .center-banner {
        position: relative;
        z-index: 10;
        background: linear-gradient(135deg, #0f172a 0%, #1e293b 100%);
        padding: 12px 18px;
        border-radius: 12px;
        border: 2px solid #10b981;
        border-bottom: 4px solid #10b981;
        margin-bottom: 10px;
        text-align: center;
        color: #ffffff;
    }
    .home-btn {
        position: absolute;
        top: 10px;
        left: 12px;
        z-index: 9999 !important;
        pointer-events: auto !important;
        display: inline-flex;
        align-items: center;
        justify-content: center;
        gap: 5px;
        background: rgba(16, 185, 129, 0.18);
        border: 1.5px solid #10b981;
        color: #6ee7b7 !important;
        font-size: 0.82rem;
        font-weight: 700;
        padding: 6px 14px;
        border-radius: 999px;
        text-decoration: none !important;
        cursor: pointer !important;
        user-select: none;
        transition: background 0.15s ease, color 0.15s ease;
    }
    .home-btn:hover { background: #10b981; color: #ffffff !important; }
    .doubt-top-btn {
        position: absolute;
        top: 10px;
        right: 12px;
        z-index: 9999 !important;
        pointer-events: auto !important;
        display: inline-flex;
        align-items: center;
        justify-content: center;
        gap: 5px;
        background: rgba(56, 189, 248, 0.16);
        border: 1.5px solid #38bdf8;
        color: #7dd3fc !important;
        font-size: 0.82rem;
        font-weight: 700;
        padding: 6px 14px;
        border-radius: 999px;
        text-decoration: none !important;
        cursor: pointer !important;
        user-select: none;
        transition: background 0.15s ease, color 0.15s ease;
    }
    .doubt-top-btn:hover { background: #38bdf8; color: #0f172a !important; }
    .doubt-panel-box {
        background: rgba(56, 189, 248, 0.08);
        border: 1.5px solid #38bdf8;
        border-radius: 10px;
        padding: 10px 14px;
        margin-bottom: 10px;
    }
    @media (max-width: 640px) {
        .home-btn { position: static; margin-bottom: 6px; }
        .doubt-top-btn { position: static; margin-bottom: 8px; margin-left: 6px; }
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
    .or-pill { text-align: center; font-weight: 700; color: #94a3b8; padding-top: 7px; font-size: 0.85rem; }
    .loading-pill {
        background: #ecfdf5; border: 1.5px solid #10b981; color: #065f46;
        padding: 7px 14px; border-radius: 8px; font-weight: 600; font-size: 0.88rem;
        display: inline-flex; align-items: center; gap: 6px;
    }
    div[data-testid="stHorizontalBlock"] button[kind="secondary"],
    div[data-testid="stHorizontalBlock"] button[kind="primary"] {
        font-size: 0.82rem !important;
        padding: 0.42rem 0.45rem !important;
        border-radius: 8px !important;
        font-weight: 700 !important;
    }
    .tab-intro-box {
        background: rgba(16, 185, 129, 0.08);
        border-left: 3px solid #10b981;
        padding: 7px 12px;
        border-radius: 6px;
        margin-bottom: 8px;
        font-size: 0.88rem;
        line-height: 1.45;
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
    ("yt_report", ""),
    ("yt_vid_id", ""),
    ("yt_detected_lang", ""),
    ("ig_report", ""),
    ("tt_report", ""),
    ("script_report", ""),
    ("thumb_report", ""),
    ("title_report", ""),
    ("ig_report_url", ""),
    ("tt_report_url", ""),
    ("script_lang_used", ""),
    ("thumb_lang_used", ""),
    ("title_lang_used", ""),
    ("hook_report", ""),
    ("hook_lang_used", ""),
    ("loc_report", ""),
    ("loc_lang_used", ""),
    ("battle_report", ""),
    ("battle_lang_used", ""),
    ("gap_report", ""),
    ("gap_lang_used", ""),
    ("active_tool_tab", "yt"),
    ("local_free_used", 0),
    ("ask_doubt_open", False),
    ("doubt_history", [])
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

# --- 7. GOOGLE SHEET FAST HELPERS (CACHED + ASYNC) ---
@st.cache_data(ttl=60, show_spinner=False)
def get_free_used_count(user_id):
    if not SHEET_API or not user_id:
        return 0
    try:
        r = requests.get(
            SHEET_API,
            params={"device": user_id},
            timeout=5,
            allow_redirects=True
        )
        if r.status_code == 200 and r.text.strip().isdigit():
            return min(20, int(r.text.strip()))
    except Exception:
        pass
    return 0

def _bg_increment(user_id):
    for _ in range(2):
        try:
            r = requests.get(
                SHEET_API,
                params={"device": user_id, "inc": "1", "_ts": str(datetime.utcnow().timestamp())},
                timeout=6,
                allow_redirects=True
            )
            if r.status_code == 200:
                return
        except Exception:
            pass

def increment_free_used(user_id):
    st.session_state["local_free_used"] = min(20, st.session_state.get("local_free_used", 0) + 1)
    if not SHEET_API or not user_id:
        return
    get_free_used_count.clear()
    threading.Thread(target=_bg_increment, args=(user_id,), daemon=True).start()

def _bg_log(user_id, platform, url):
    try:
        requests.get(
            SHEET_API,
            params={"log": "1", "device": user_id, "platform": platform, "url": url},
            timeout=5,
            allow_redirects=True
        )
    except Exception:
        pass

def log_usage_to_sheet(user_id, platform, url):
    if not SHEET_API:
        return
    threading.Thread(target=_bg_log, args=(user_id, platform, url), daemon=True).start()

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
            timeout=10,
            allow_redirects=True
        )
        if r.status_code == 200:
            res = r.text.strip().upper()
            if res in ["VALID", "ALREADY_USED", "EXPIRED", "INVALID"]:
                return res
    except Exception:
        pass
    return "ERROR"

# --- 8. HOME RESET, ASK DOUBT & AUTO-RETURN FROM RAZORPAY ---
if st.query_params.get("home", "") == "1":
    for r_key in ["yt_report", "yt_vid_id", "ig_report", "tt_report", "script_report", "thumb_report", "title_report", "hook_report", "loc_report", "battle_report", "gap_report"]:
        st.session_state[r_key] = ""
    try:
        del st.query_params["home"]
    except Exception:
        st.query_params.clear()

qp_pid = st.query_params.get("razorpay_payment_id", "")
if qp_pid and not st.session_state.pro_unlocked:
    st_res = verify_payment_id(qp_pid, plan="1m")
    if st_res == "VALID":
        st.session_state.pro_unlocked = True
        st.session_state.pro_label = "PRO ACTIVE"

# --- 9. EMAIL OTP SENDER ---
def send_otp_email(to_email, code):
    if not SENDER_EMAIL or not SENDER_PASS:
        return False, "SMTP not configured"
    try:
        msg = MIMEText(
            f"Welcome to TrendSutra AI (1 AI • 1 India)!\n\nYour 4-digit verification code is: {code}\n\n"
            f"Enter this code on TrendSutra AI to unlock your 20 Free Growth Reports."
        )
        msg["Subject"] = f"{code} is your TrendSutra AI Code"
        msg["From"] = f"TrendSutra AI <{SENDER_EMAIL}>"
        msg["To"] = to_email
        with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=12) as server:
            server.login(SENDER_EMAIL, SENDER_PASS)
            server.sendmail(SENDER_EMAIL, [to_email], msg.as_string())
        return True, "SENT"
    except Exception as e:
        return False, str(e)

# --- 10. YOUTUBE DATA FETCHER ---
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

@st.cache_data(ttl=300, show_spinner=False)
def fetch_youtube_details(video_id):
    if not YOUTUBE_KEY:
        return None
    try:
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
                part="snippet", videoId=video_id, maxResults=10, order="relevance", textFormat="plainText"
            ).execute()
            for c in c_res.get("items", []):
                top = c["snippet"]["topLevelComment"]["snippet"]
                author = top.get("authorDisplayName", "Viewer")
                text = top.get("textDisplay", "").strip().replace("\n", " ")
                if text:
                    comments.append(f"{author}: {text[:220]}")
        except Exception:
            pass
        return {
            "title": snip.get("title", ""),
            "channel": snip.get("channelTitle", ""),
            "audio_lang": snip.get("defaultAudioLanguage", "") or snip.get("defaultLanguage", ""),
            "description": snip.get("description", "")[:1200],
            "tags": snip.get("tags", [])[:20],
            "views": int(stats.get("viewCount", 0)),
            "likes": int(stats.get("likeCount", 0)),
            "comment_count": int(stats.get("commentCount", 0)),
            "comments": comments
        }
    except Exception:
        return None

# --- 10b. LANGUAGE DETECTION HELPERS (FREE, INSTANT - NO AI CALL) ---
LANG_CODE_MAP = {
    "te": "Telugu", "hi": "Hindi", "ta": "Tamil", "kn": "Kannada", "ml": "Malayalam",
    "mr": "Marathi", "bn": "Bengali", "gu": "Gujarati", "pa": "Punjabi", "or": "Odia",
    "od": "Odia", "as": "Assamese", "ur": "Urdu", "ne": "Nepali", "sa": "Sanskrit",
    "sd": "Sindhi", "en": "English", "bho": "Bhojpuri", "mai": "Maithili",
    "kok": "Konkani", "ks": "Kashmiri", "doi": "Dogri", "sat": "Santali",
    "mni": "Manipuri", "brx": "Bodo"
}
SCRIPT_RANGES = [
    ("Telugu", 0x0C00, 0x0C7F),
    ("Tamil", 0x0B80, 0x0BFF),
    ("Kannada", 0x0C80, 0x0CFF),
    ("Malayalam", 0x0D00, 0x0D7F),
    ("Bengali", 0x0980, 0x09FF),
    ("Gujarati", 0x0A80, 0x0AFF),
    ("Punjabi", 0x0A00, 0x0A7F),
    ("Odia", 0x0B00, 0x0B7F),
    ("Hindi", 0x0900, 0x097F),
    ("Urdu", 0x0600, 0x06FF),
]
AUTO_FALLBACK_TOPIC = "the same language as the video topic text given below (use English if unclear)"
AUTO_FALLBACK_THUMB = "the same language as the video title or the text written on the thumbnail (use English if unclear)"

def lang_from_code(code):
    if not code:
        return ""
    base = str(code).lower().replace("_", "-").split("-")[0]
    return LANG_CODE_MAP.get(base, "")

def detect_language_from_text(text):
    counts = {}
    for ch in text or "":
        o = ord(ch)
        for name, lo, hi in SCRIPT_RANGES:
            if lo <= o <= hi:
                counts[name] = counts.get(name, 0) + 1
                break
    if not counts:
        return ""
    name, n = max(counts.items(), key=lambda kv: kv[1])
    return name if n >= 3 else ""

def detect_video_language(data):
    """Quick guess from YouTube audio tag first, then script of title/description/comments."""
    if not data:
        return ""
    by_tag = lang_from_code(data.get("audio_lang", ""))
    if by_tag and by_tag != "English":
        return by_tag
    blob = " ".join([data.get("title", ""), data.get("description", ""), " ".join(data.get("comments", []))])
    return detect_language_from_text(blob) or by_tag

def language_from_link(link):
    """Returns (language, title) for an optional YouTube link. Empty strings if not usable."""
    link = (link or "").strip()
    if not link:
        return "", ""
    vid = extract_youtube_id(link)
    if not vid:
        return "", ""
    d = fetch_youtube_details(vid)
    if not d:
        return "", ""
    return detect_video_language(d), d.get("title", "")

def resolve_target_language(selected_lang, link_lang="", text_hint="", fallback_lang="", fallback_phrase=AUTO_FALLBACK_TOPIC):
    """Manual selection always wins. In Auto-Detect: video link -> script of typed text -> last analysed video -> phrase."""
    if "Auto-Detect" not in selected_lang:
        return selected_lang
    return link_lang or detect_language_from_text(text_hint) or fallback_lang or fallback_phrase

# --- 11. SINGLE-CALL UNIFIED GEMINI AI WITH 4-KEY SMART FAILOVER ---
def get_best_models(client):
    return [
        "gemini-3.5-flash-lite",
        "gemini-3.5-flash",
        "gemini-2.5-flash"
    ]

def clean_mentor_word(text):
    return text.replace("మెంటర్", "సలహాదారు").replace("స్ట్రాటజిస్ట్", "సలహాదారు")

STREAM_RESET = "\x00__STREAM_RESET__\x00"

def _stream_with_keys(contents, temperature=0.78):
    if not GEMINI_KEYS:
        raise RuntimeError("API Key missing in Secrets.")
    last_err = ""
    models = ["gemini-3.5-flash-lite", "gemini-3.5-flash", "gemini-2.5-flash"]
    http_opts = types.HttpOptions(timeout=120000)
    need_reset = False
    for api_key in GEMINI_KEYS:
        try:
            client = genai.Client(api_key=api_key, http_options=http_opts)
            for model_name in models:
                yielded = False
                try:
                    response = client.models.generate_content_stream(
                        model=model_name,
                        contents=contents,
                        config=types.GenerateContentConfig(
                            temperature=temperature,
                            max_output_tokens=8192
                        )
                    )
                    for chunk in response:
                        if chunk.text:
                            if need_reset:
                                need_reset = False
                                yield STREAM_RESET
                            yielded = True
                            yield clean_mentor_word(chunk.text)
                    if yielded:
                        return
                except Exception as me:
                    last_err = str(me)
                    if yielded:
                        need_reset = True
                    if "429" in last_err or "quota" in last_err.lower() or "resource_exhausted" in last_err.lower():
                        break
                    continue
        except Exception as ke:
            last_err = str(ke)
            continue
    raise RuntimeError(f"AI సర్వర్ రద్దీగా ఉంది. 5 సెకన్ల తర్వాత మళ్ళీ ప్రయత్నించండి. ({last_err})")

def generate_multimodal_stream(contents):
    return _stream_with_keys(contents, temperature=0.75)

def generate_report_stream(prompt):
    return _stream_with_keys(prompt, temperature=0.80)

# --- 12. COMPACT NO-SCROLL SIDEBAR ---
with st.sidebar:
    st.markdown("### ⚙️ Settings")
    report_lang = st.selectbox(
        "🔍 Select Language (A–Z):",
        LANGUAGES_A_TO_Z,
        index=0,
        key="sidebar_select_lang",
        label_visibility="visible"
    )
    active_lang_for_ui = st.session_state.yt_detected_lang if ("Auto-Detect" in report_lang and st.session_state.yt_detected_lang) else report_lang
    ui = get_ui(active_lang_for_ui)
    audience_scope = st.radio("Audience:", ["Regional", "Global", "Both"], horizontal=True)

    st.markdown("<div style='height:1px; background:rgba(148,163,184,0.25); margin:4px 0 4px 0;'></div>", unsafe_allow_html=True)
    st.markdown("### 💎 Pro Plans")
    sheet_used = get_free_used_count(st.session_state.verified_email) if (st.session_state.verified_email and not st.session_state.pro_unlocked) else 0
    local_used = st.session_state.get("local_free_used", 0) if (st.session_state.verified_email and not st.session_state.pro_unlocked) else 0
    free_used = min(20, max(sheet_used, local_used))
    free_left = max(0, 20 - free_used)

    if st.session_state.pro_unlocked:
        st.success(f"✅ {st.session_state.pro_label}")
    elif st.session_state.verified_email:
        if free_left > 0:
            st.info(f"🎁 **{free_left}/20** {ui['free_left']}")
        else:
            st.error(f"🔒 {ui['free_done']}")
    else:
        st.info(f"🎁 {ui['login_for_free']}")

    st.markdown(
        f"<div style='font-size:0.84rem; line-height:1.65; margin-bottom:4px;'>"
        f"• <b>1 Month:</b> ₹99 👉 <a href='{RAZORPAY_1M}' target='_blank' style='color:#38bdf8; text-decoration:none;'>Pay ₹99</a><br>"
        f"• <b>12 Months:</b> ₹999 👉 <a href='{RAZORPAY_12M}' target='_blank' style='color:#38bdf8; text-decoration:none;'>Pay ₹999</a>"
        f"</div>",
        unsafe_allow_html=True
    )
    plan_choice = st.radio("Plan:", ["1M (₹99)", "12M (₹999)"], horizontal=True, label_visibility="collapsed")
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

    st.markdown("<div style='height:1px; background:rgba(148,163,184,0.25); margin:4px 0 3px 0;'></div><div style='font-size:0.74rem; color:#94a3b8;'>📩 admin@aiengtel.com | aiengtel.com</div>", unsafe_allow_html=True)

# --- ACCESS CHECK HELPER (REQUIRES LOGIN OR PRO) ---
def can_generate_report():
    if st.session_state.pro_unlocked:
        return True
    if not st.session_state.verified_email:
        st.warning(ui["login_first"])
        return False
    if free_left <= 0:
        st.error(ui["lock_err"])
        return False
    return True

# --- 13. CENTERED HEADER WITH LOGO (CACHED) ---
@st.cache_data(show_spinner=False)
def get_logo_html():
    if os.path.exists("logo.png"):
        with open("logo.png", "rb") as lf:
            b64_logo = base64.b64encode(lf.read()).decode()
        return f'<img src="data:image/png;base64,{b64_logo}" style="height:44px; width:44px; border-radius:10px; object-fit:contain;" />'
    return ""

logo_html = get_logo_html()

def get_active_report_context():
    tab = st.session_state.get("active_tool_tab", "yt")
    mapping = {
        "yt": ("YouTube Report", st.session_state.get("yt_report", "")),
        "ig": ("Instagram Report", st.session_state.get("ig_report", "")),
        "tt": ("TikTok Report", st.session_state.get("tt_report", "")),
        "script": ("Viral Script", st.session_state.get("script_report", "")),
        "title": ("Viral Titles", st.session_state.get("title_report", "")),
        "thumb": ("Thumbnail Audit", st.session_state.get("thumb_report", "")),
        "hook": ("Hook & Retention Report", st.session_state.get("hook_report", "")),
        "loc": ("Localization Pack", st.session_state.get("loc_report", "")),
        "battle": ("5-Sec Scroll Battle", st.session_state.get("battle_report", "")),
        "gap": ("Content Gap Ideas", st.session_state.get("gap_report", "")),
    }
    label, txt = mapping.get(tab, ("Report", ""))
    cleaned = re.sub(r"<!--STATS:.*?-->\n?", "", txt or "").strip()
    return label, cleaned[:3500]

st.markdown(f"""
<div class="center-banner">
    <a class="home-btn" href="?home=1" target="_self">🏠 Home</a>
    <div class="banner-title-row">
        {logo_html}
        <h1>TrendSutra AI <span style="font-size:0.9rem; font-weight:700; color:#38bdf8; vertical-align:middle;">• powered by aiengtel.com</span></h1>
    </div>
    <p class="banner-sub">A to Z Growth Analyzer for YouTube, Instagram & TikTok Creators</p>
    <span class="india-badge">🇮🇳 1 AI • 1 India — Supports All 22 Indian Official Languages + Bhojpuri</span>
</div>
""", unsafe_allow_html=True)

import streamlit.components.v1 as _components
_components.html(
    """
    <script>
    (function() {
        try {
            if (window.top && window.top.__tsSidebarOpened) return;
            if (window.top) window.top.__tsSidebarOpened = true;
        } catch (e) {}
        function openSidebar() {
            try {
                const pdoc = window.parent && window.parent.document;
                if (!pdoc) return;
                const sb = pdoc.querySelector('section[data-testid="stSidebar"]');
                const btn = pdoc.querySelector('[data-testid="stSidebarCollapsedControl"] button') || pdoc.querySelector('[data-testid="stSidebarCollapsedControl"]');
                if (btn && (!sb || sb.getAttribute('aria-expanded') !== 'true')) {
                    btn.click();
                }
            } catch (e) {}
        }
        [50, 200, 500].forEach(d => setTimeout(openSidebar, d));

        try {
            const pdoc = window.parent && window.parent.document;
            if (pdoc && !pdoc.__tsEnterSelectBound) {
                pdoc.__tsEnterSelectBound = true;
                pdoc.addEventListener('keydown', function(e) {
                    if (e.key !== 'Enter') return;
                    const active = pdoc.activeElement;
                    if (!active) return;

                    // 1. Inside any Selectbox dropdown, pressing Enter immediately selects the highlighted/first matching option
                    const sbWrap = active.closest('[data-testid="stSelectbox"]');
                    if (sbWrap) {
                        const pop = pdoc.querySelector('[data-baseweb="popover"]');
                        if (pop) {
                            const highlighted = pop.querySelector('[aria-selected="true"]') || pop.querySelector('li[role="option"]');
                            if (highlighted) {
                                e.preventDefault();
                                highlighted.click();
                                return;
                            }
                        }
                    }

                    // 2. Inside any single-line text input, pressing Enter immediately triggers its primary button
                    if (active.tagName === 'INPUT' && active.type === 'text' && !sbWrap) {
                        let parent = active.parentElement;
                        while (parent && parent !== pdoc.body) {
                            const primaryBtn = parent.querySelector('button[kind="primary"]');
                            if (primaryBtn) {
                                e.preventDefault();
                                primaryBtn.click();
                                break;
                            }
                            parent = parent.parentElement;
                        }
                    }
                }, true);
            }
        } catch (e) {}
    })();
    </script>
    """,
    height=0
)

_doubt_lang_target = resolve_target_language(
    report_lang,
    "",
    str(st.session_state.get("doubt_question_input", "")),
    st.session_state.yt_detected_lang,
    "English (or the same language if the user explicitly writes in another Indian language)"
)

send_doubt = False
doubt_q = ""

if st.session_state.pop("clear_doubt_input_flag", False):
    st.session_state["doubt_question_input"] = ""

if not st.session_state.ask_doubt_open:
    _db_col1, _db_col2 = st.columns([6.5, 1.5])
    with _db_col2:
        if st.button("💬 Ask Doubt", key="btn_toggle_ask_doubt", use_container_width=True):
            st.session_state.ask_doubt_open = True
            st.rerun()
else:
    # Line 1: 💬 Ask Doubt — Ask any question about your content, script, titles, thumbnail, or growth.
    st.markdown(
        '<div class="doubt-panel-box" style="margin-bottom:4px;"><b>💬 Ask Doubt</b> — Ask any question about your content, script, titles, thumbnail, or growth.</div>',
        unsafe_allow_html=True
    )

    # Line 2: Input | Enter Doubt | Close Doubt (2nd line lone close button)
    dl2_left, dl2_mid, dl2_right = st.columns([5.2, 1.4, 1.4])
    with dl2_left:
        doubt_q = st.text_input(
            "Ask Doubt Input",
            placeholder="Type any doubt about your content, script, titles, thumbnail, or growth...",
            key="doubt_question_input",
            label_visibility="collapsed"
        )
    with dl2_mid:
        send_doubt = st.button("Enter Doubt", key="btn_ask_doubt_send", type="primary", use_container_width=True)
    with dl2_right:
        if st.button("✖ Close Doubt", key="btn_close_ask_doubt", use_container_width=True):
            st.session_state.ask_doubt_open = False
            st.session_state.doubt_history = []
            st.session_state["clear_doubt_input_flag"] = True
            st.rerun()

    if send_doubt and doubt_q.strip():
        if not st.session_state.verified_email and not st.session_state.pro_unlocked:
            login_req_msg = (
                "🔒 దయచేసి ముందుగా Gmail లేదా Email OTP తో లాగిన్ అవ్వండి (లేదా ఎడమ వైపు **Pro Plan** తీసుకోండి)."
                if ("telugu" in _doubt_lang_target.lower() or "tenglish" in _doubt_lang_target.lower())
                else "🔒 Please login first with Gmail or Email OTP above (or upgrade to a **Pro Plan** on the left) to use Ask Doubt."
            )
            st.session_state.doubt_history.append(("user", doubt_q.strip()))
            st.session_state.doubt_history.append(("assistant", login_req_msg))
        elif not st.session_state.pro_unlocked and free_left <= 0:
            pro_msg = (
                "🔒 మీ 20 ఉచిత రిపోర్ట్‌లు పూర్తయ్యాయి! Ask Doubt వాడటానికి ఎడమ వైపు **Pro Plan (₹99/నెల లేదా ₹999/సంవత్సరం)** తీసుకోండి."
                if ("telugu" in _doubt_lang_target.lower() or "tenglish" in _doubt_lang_target.lower())
                else "🔒 Your 20 Free Reports are used! Please upgrade to a **Pro Plan (₹99/month or ₹999/year)** on the left to use Ask Doubt."
            )
            st.session_state.doubt_history.append(("user", doubt_q.strip()))
            st.session_state.doubt_history.append(("assistant", pro_msg))
        else:
            ctx_label, ctx_text = get_active_report_context()
            doubt_prompt = f"""
You are **Ask Doubt**, a helpful, clear social media content & growth advisor ("సలహాదారు" / advisor).
Default language is **English**. Respond in **{_doubt_lang_target}** directly, accurately, and practically for a **{audience_scope}** audience. Only use another language if selected or clearly requested/detected.
If writing in Telugu, use simple spoken words and use 'సలహాదారు', never 'మెంటర్'.

Current Tool Context ({ctx_label}):
{ctx_text if ctx_text else "No generated report yet; answer the user's general or content doubt clearly."}

User Question / Doubt:
{doubt_q.strip()}
"""
            ans_slot = st.empty()
            ans_acc = ""
            try:
                for piece in generate_report_stream(doubt_prompt):
                    if piece == STREAM_RESET:
                        ans_acc = ""
                        continue
                    ans_acc += piece
                    ans_slot.markdown(ans_acc)
                ans_slot.empty()
                st.session_state.doubt_history.append(("user", doubt_q.strip()))
                st.session_state.doubt_history.append(("assistant", ans_acc))
            except Exception as de:
                ans_slot.empty()
                st.error(str(de))

    for role_m, msg_m in st.session_state.doubt_history[-6:]:
        if role_m == "user":
            st.markdown(f"**🙋 You:** {msg_m}")
        else:
            st.markdown(f"**🤖 Ask Doubt:** {msg_m}")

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
                code = str(random.randint(1000, 9999))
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
            otp_in = st.text_input("OTP", placeholder=ui["otp_ph"], max_chars=4, label_visibility="collapsed")
        with oc2:
            if st.button(ui["verify_btn"], type="primary", use_container_width=True):
                if otp_in.strip() == st.session_state.otp_code:
                    st.session_state.verified_email = st.session_state.otp_target
                    st.session_state.otp_code = ""
                    st.rerun()
                else:
                    st.error(ui["otp_err"])
else:
    uc1, uc2 = st.columns([5, 1])
    with uc1:
        who = st.session_state.verified_email or st.session_state.pro_label
        st.caption(f"👤 Logged in as **{who}**  |  🎯 **{free_left}/20** {ui['free_left']}")
    with uc2:
        if st.session_state.verified_email and st.button("Logout", use_container_width=True):
            st.session_state.verified_email = ""
            st.session_state.pro_unlocked = False
            try:
                if hasattr(st, "logout"):
                    st.logout()
            except Exception:
                pass
            st.rerun()


def render_feedback_bar(section_key, target_label):
    r_col, f_col1, f_col2 = st.columns([1.3, 2.5, 1.2])
    rate_state_key = f"last_logged_rate_{section_key}"
    fb_state_key = f"last_logged_fb_{section_key}"
    with r_col:
        q_rate = st.selectbox(
            "Quick Rate",
            ["⭐ Rate Report", "⭐⭐⭐⭐⭐ 5", "⭐⭐⭐⭐ 4", "⭐⭐⭐ 3", "⭐⭐ 2", "⭐ 1"],
            label_visibility="collapsed",
            key=f"quick_rate_{section_key}"
        )
        rate_sig = f"{section_key}:{q_rate}"
        if q_rate != "⭐ Rate Report" and st.session_state.get(rate_state_key) != rate_sig:
            st.session_state[rate_state_key] = rate_sig
            r_user = st.session_state.verified_email or st.session_state.pro_label or "Guest"
            log_usage_to_sheet(r_user, f"Rating-{q_rate}", f"{target_label}")
            st.toast("🙏 Thanks for your rating!")
    with f_col1:
        top_fb = st.text_input(
            "Top Feedback",
            placeholder="💬 Quick feedback or suggestion...",
            label_visibility="collapsed",
            key=f"top_feedback_{section_key}"
        )
    with f_col2:
        if st.button("Send Feedback ✉️", key=f"btn_top_fb_{section_key}", use_container_width=True):
            fb_text = top_fb.strip() or "No text"
            fb_sig = f"{section_key}:{q_rate}:{fb_text}"
            if st.session_state.get(fb_state_key) != fb_sig:
                st.session_state[fb_state_key] = fb_sig
                r_user = st.session_state.verified_email or st.session_state.pro_label or "Guest"
                rate_tag = q_rate if q_rate != "⭐ Rate Report" else "Feedback"
                log_usage_to_sheet(r_user, f"{rate_tag}-FB", f"{target_label}: {fb_text}")
                st.toast("🙏 Feedback sent!")


TAB_DESCRIPTIONS_ALL_LANGS = {
    "english": {
        "yt": "Analyze YouTube views, comments, hooks, SEO, monetization, and a 30-day growth plan.",
        "ig": "Audit Instagram Reels reach, retention hooks, audio fit, caption, and growth steps.",
        "tt": "Review TikTok completion rate, loop hooks, FYP hashtags, and creator growth steps.",
        "script": "Generate a ready-to-shoot viral script, opening hooks, camera guide, and tags.",
        "title": "Generate 10 clickable viral titles, character counts, an A/B pair, and tags.",
        "thumb": "Score thumbnail CTR, contrast, mobile readability, and get 5 exact fixes.",
        "hook": "Spot hook strength, drop-off risk moments, cut/B-roll fixes, and final flow before shooting.",
        "loc": "Adapt script, titles, and metadata for another language audience (text pack only; no audio/video).",
        "battle": "Put thumbnail + title side by side to see which wins clicks first on a mobile feed.",
        "gap": "Discover 5 unanswered audience questions and untapped viral video angles in your niche."
    },
    "telugu": {
        "yt": "YouTube వీడియో వ్యూస్, కామెంట్లు, హుక్స్, SEO, ఆదాయం & 30 రోజుల ప్లాన్ విశ్లేషణ.",
        "ig": "Instagram Reels రీచ్, వాచ్-టైమ్, ఆడియో హుక్స్, క్యాప్షన్ & గ్రోత్ ప్లాన్.",
        "tt": "TikTok వీడియో కంప్లీషన్ రేట్, లూప్ హుక్స్, FYP ట్యాగ్స్ & గ్రోత్ ప్లాన్.",
        "script": "షూటింగ్‌కు సిద్ధమైన వైరల్ స్క్రిప్ట్, హుక్స్, కెమెరా డైరెక్షన్ & ట్యాగ్స్.",
        "title": "ఎక్కువ క్లిక్స్ తెచ్చే 10 వైరల్ టైటిల్స్, అక్షరాల లెక్క, A/B జోడీ & ట్యాగ్స్.",
        "thumb": "మీ థంబ్‌నెయిల్ CTR స్కోర్, రంగులు, టెక్స్ట్ స్పష్టత & 5 కచ్చితమైన మార్పులు.",
        "hook": "షూట్ ముందే హుక్ బలం, ఎక్కడ బోర్ కొట్టొచ్చు, కట్/B-roll మార్పులు & ఫైనల్ ఫ్లో.",
        "loc": "ఒకే వీడియో స్క్రిప్ట్/టైటిల్స్‌ను వేరే భాష ఆడియన్స్‌కు తగ్గట్టు మార్చే ప్యాక్ (ఆడియో/వీడియో రాదు).",
        "battle": "థంబ్‌నెయిల్ + టైటిల్ పక్కపక్కన పెట్టి మొబైల్ ఫీడ్‌లో ఏది ముందు క్లిక్ తెస్తుందో పోలిక.",
        "gap": "మీ నిచ్‌లో ఆడియన్స్ అడుగుతున్న కానీ ఇంకా వీడియోలు రాని 5 కొత్త వైరల్ గ్యాప్ ఐడియాలు."
    },
    "hindi": {
        "yt": "YouTube वीडियो व्यूज, कमेंट्स, हुक्स, SEO, कमाई और 30-दिन प्लान का विश्लेषण।",
        "ig": "Instagram Reels रीच, वॉच-टाइम, ऑडियो हुक्स, कैप्शन और ग्रोथ प्लान।",
        "tt": "TikTok कम्प्लीशन रेट, लूप हुक्स, FYP हैशटैग्स और ग्रोथ प्लान।",
        "script": "शूटिंग के लिए तैयार वायरल स्क्रिप्ट, हुक्स, कैमरा गाइड और टैग्स।",
        "title": "ज्यादा क्लिक लाने वाले 10 वायरल टाइटल्स, कैरेक्टर काउंट, A/B जोड़ी और टैग्स।",
        "thumb": "थंबनेल CTR स्कोर, रंग/कंट्रास्ट, मोबाइल क्लैरिटी और 5 सटीक सुधार।",
        "hook": "शूट से पहले हुक स्कोर, बोरियत/ड्रॉप-ऑफ जगह, कट/B-roll सुझाव और फाइनल फ्लो।",
        "loc": "वीडियो स्क्रिप्ट व टाइटल्स को नई भाषा के दर्शकों के अनुकूल पैक (ऑडियो/वीडियो नहीं)।",
        "battle": "थंबनेल + टाइटल साथ रखकर मोबाइल फीड में कौन पहले क्लिक लाएगा इसकी तुलना।",
        "gap": "आपके निच में दर्शक क्या पूछ रहे हैं पर वीडियो कम हैं — ऐसे 5 नए वायरल कंटेंट गैप आइडिया।"
    },
    "tamil": {
        "yt": "YouTube பார்வைகள், கருத்துகள், ஹுக்ஸ், SEO, வருமானம் & 30 நாள் வளர்ச்சித் திட்டம்.",
        "ig": "Instagram Reels ரீச், வாட்ச்-டைம், ஆடியோ ஹுக்ஸ், கேப்ஷன் & வளர்ச்சித் திட்டம்.",
        "tt": "TikTok முடிக்கும் விகிதம், லூப் ஹுக்ஸ், FYP டேக்ஸ் & வளர்ச்சித் திட்டம்.",
        "script": "படப்பிடிப்புக்கு தயாரான வைரல் ஸ்கிரிப்ட், ஹுக்ஸ், கேமரா வழிகாட்டி & டேக்ஸ்.",
        "title": "அதிக கிளிக் தரும் 10 வைரல் தலைப்புகள், எழுத்து எண்ணிக்கை, A/B ஜோடி & டேக்ஸ்.",
        "thumb": "தம்ப்நெயில் CTR மதிப்பெண், நிறம்/தெளிவு, மொபைல் வாசிப்பு & 5 துல்லிய திருத்தங்கள்.",
        "hook": "படப்பிடிப்புக்கு முன்பே ஹுக் மதிப்பீடு, டிராப்-ஆஃப் இடங்கள், கட்/B-roll & இறுதி ஓட்டம்.",
        "loc": "ஸ்கிரிப்ட் மற்றும் தலைப்புகளை புதிய மொழி பார்வையாளர்களுக்கு ஏற்ப மாற்றும் பேக் (ஆடியோ/வீடியோ வராது).",
        "battle": "தம்ப்நெயில் + தலைப்பை அருகருகே வைத்து மொபைல் ஃபீடில் எது முதலில் கிளிக் பெறும் என ஒப்பீடு.",
        "gap": "உங்கள் பிரிவில் பார்வையாளர்கள் தேடும் ஆனால் வீடியோக்கள் குறைவாக உள்ள 5 புதிய வைரல் ஐடியாக்கள்."
    },
    "kannada": {
        "yt": "YouTube ವೀಕ್ಷಣೆ, ಕಾಮೆಂಟ್‌ಗಳು, ಹುಕ್‌ಗಳು, SEO, ಆದಾಯ ಮತ್ತು 30 ದಿನಗಳ ಯೋಜನೆ ವಿಶ್ಲೇಷಣೆ.",
        "ig": "Instagram Reels ರೀಚ್, ವಾಚ್-ಟೈಮ್, ಆಡಿಯೋ ಹುಕ್‌ಗಳು, ಕ್ಯಾಪ್ಷನ್ ಮತ್ತು ಗ್ರೋತ್ ಪ್ಲಾನ್.",
        "tt": "TikTok ಪೂರ್ಣ ವೀಕ್ಷಣೆ, ಲೂಪ್ ಹುಕ್‌ಗಳು, FYP ಟ್ಯಾಗ್‌ಗಳು ಮತ್ತು ಗ್ರೋತ್ ಪ್ಲಾನ್.",
        "script": "ಶೂಟಿಂಗ್‌ಗೆ ಸಿದ್ಧವಾದ ವೈರಲ್ ಸ್ಕ್ರಿಪ್ಟ್, ಹುಕ್‌ಗಳು, ಕ್ಯಾಮೆರಾ ಮಾರ್ಗದರ್ಶನ ಮತ್ತು ಟ್ಯಾಗ್‌ಗಳು.",
        "title": "ಹೆಚ್ಚು ಕ್ಲಿಕ್ ತರುವ 10 ವೈರಲ್ ಶೀರ್ಷಿಕೆಗಳು, ಅಕ್ಷರ ಎಣಿಕೆ, A/B ಜೋಡಿ ಮತ್ತು ಟ್ಯಾಗ್‌ಗಳು.",
        "thumb": "ಥಂಬ್‌ನೇಲ್ CTR ಸ್ಕೋರ್, ಬಣ್ಣ/ಸ್ಪಷ್ಟತೆ, ಮೊಬೈಲ್ ಓದುಬರಹ ಮತ್ತು 5 ನಿಖರ ಬದಲಾವಣೆಗಳು.",
        "hook": "ಶೂಟ್ ಮೊದಲೇ ಹುಕ್ ಶಕ್ತಿ, ಡ್ರಾಪ್-ಆಫ್ ಜಾಗಗಳು, ಕಟ್/B-roll ಸಲಹೆ ಮತ್ತು ಅಂತಿಮ ಹರಿವು.",
        "loc": "ಸ್ಕ್ರಿಪ್ಟ್ ಮತ್ತು ಶೀರ್ಷಿಕೆಗಳನ್ನು ಹೊಸ ಭಾಷೆಯ ಪ್ರೇಕ್ಷಕರಿಗೆ ಹೊಂದುವ ಪ್ಯಾಕ್ (ಆಡಿಯೋ/ವಿಡಿಯೋ ಬರುವುದಿಲ್ಲ).",
        "battle": "ಥಂಬ್‌ನೇಲ್ + ಶೀರ್ಷಿಕೆ ಪಕ್ಕಕ್ಕಿಟ್ಟು ಮೊಬೈಲ್ ಫೀಡ್‌ನಲ್ಲಿ ಯಾವುದು ಮೊದಲು ಕ್ಲಿಕ್ ತರುತ್ತದೆ ಎಂಬ ಹೋಲಿಕೆ.",
        "gap": "ನಿಮ್ಮ ವಿಭಾಗದಲ್ಲಿ ಪ್ರೇಕ್ಷಕರು ಹುಡುಕುತ್ತಿರುವ ಆದರೆ ವೀಡಿಯೊಗಳು ಕಡಿಮೆ ಇರುವ 5 ಹೊಸ ಗ್ಯಾಪ್ ಐಡಿಯಾಗಳು."
    },
    "malayalam": {
        "yt": "YouTube കാഴ്ചകൾ, കമന്റുകൾ, ഹുക്കുകൾ, SEO, വരുമാനം & 30 ദിവസത്തെ വളർച്ചാ പ്ലാൻ.",
        "ig": "Instagram Reels റീച്ച്, വാച്ച്-ടൈം, ഓഡിയോ ഹുക്കുകൾ, ക്യാപ്ഷൻ & ഗ്രോത്ത് പ്ലാൻ.",
        "tt": "TikTok കംപ്ലീഷൻ റേറ്റ്, ലൂപ്പ് ഹുക്കുകൾ, FYP ടാഗുകൾ & ഗ്രോത്ത് പ്ലാൻ.",
        "script": "ഷൂട്ടിംഗിന് തയ്യാറായ വൈറൽ സ്ക്രിപ്റ്റ്, ഹുക്കുകൾ, ക്യാമറ ഗൈഡ് & ടാഗുകൾ.",
        "title": "കൂടുതൽ ക്ലിക്കുകൾ നേടുന്ന 10 വൈറൽ ടൈറ്റിലുകൾ, അക്ഷരങ്ങളുടെ എണ്ണം, A/B ജോഡി & ടാഗുകൾ.",
        "thumb": "തംബ്നെയിൽ CTR സ്കോർ, നിറം/വ്യക്തത, മൊബൈൽ റീഡബിലിറ്റി & 5 കൃത്യമായ മാറ്റങ്ങൾ.",
        "hook": "ഷൂട്ടിന് മുമ്പേ ഹുക്ക് ശക്തി, ഡ്രോപ്പ്-ഓഫ് സാധ്യത, കട്ട്/B-roll നിർദ്ദേശങ്ങൾ & ഫൈനൽ ഫ്ലോ.",
        "loc": "സ്ക്രിപ്റ്റും ടൈറ്റിലുകളും മറ്റൊരു ഭാഷാ പ്രേക്ഷകർക്കായി മാറ്റുന്ന പാക്ക് (ഓഡിയോ/വീഡിയോ ലഭിക്കില്ല).",
        "battle": "തംബ്നെയിലും ടൈറ്റിലും അടുത്തടുത്ത് വെച്ച് മൊബൈൽ ഫീഡിൽ ഏതാണ് ആദ്യം ക്ലിക്ക് നേടുകയെന്ന് താരതമ്യം.",
        "gap": "നിങ്ങളുടെ വിഭാഗത്തിൽ പ്രേക്ഷകർ തിരയുന്ന എന്നാൽ വീഡിയോകൾ കുറവുള്ള 5 പുതിയ ഗ്യാപ്പ് ആശയങ്ങൾ."
    },
    "marathi": {
        "yt": "YouTube व्ह्यूज, कमेंट्स, हुक्स, SEO, कमाई आणि 30-दिवसांचा ग्रोथ प्लॅन विश्लेषण.",
        "ig": "Instagram Reels रीच, वॉच-टाइम, ऑडिओ हुक्स, कॅप्शन आणि ग्रोथ प्लॅन.",
        "tt": "TikTok कम्प्लीशन रेट, लूप हुक्स, FYP हॅशटॅग्स आणि ग्रोथ प्लॅन.",
        "script": "शूटिंगसाठी तयार व्हायरल स्क्रिप्ट, हुक्स, कॅमेरा गाईड आणि टॅग्स.",
        "title": "जास्त क्लिक मिळवणारे 10 व्हायरल टायटल्स, अक्षर मोजणी, A/B जोडी आणि टॅग्स.",
        "thumb": "थंबनेल CTR स्कोअर, रंग/स्पष्टता, मोबाईल वाचनक्षमता आणि 5 अचूक सुधारणा.",
        "hook": "शूटपूर्वी हुक ताकद, कंटाळा/ड्रॉप-ऑफ जागा, कट/B-roll सूचना आणि अंतिम फ्लो.",
        "loc": "व्हिडिओ स्क्रिप्ट व टायटल्स नवीन भाषेतील प्रेक्षकांसाठी अनुकूल पॅक (ऑडिओ/व्हिडिओ नाही).",
        "battle": "थंबनेल + टायटल शेजारी ठेवून मोबाईल फीडवर कोण आधी क्लिक मिळवेल याची तुलना.",
        "gap": "तुमच्या निचमध्ये प्रेक्षक शोधत असलेले पण व्हिडिओ कमी असलेले 5 नवीन व्हायरल गॅप आयडिया."
    },
    "bengali": {
        "yt": "YouTube ভিউ, কমেন্ট, হুক, SEO, আয় এবং ৩০ দিনের গ্রোথ প্ল্যান বিশ্লেষণ।",
        "ig": "Instagram Reels রিচ, ওয়াচ-টাইম, অডিও হুক, ক্যাপশন এবং গ্রোথ প্ল্যান।",
        "tt": "TikTok কমপ্লিশন রেট, লুপ হুক, FYP হ্যাশট্যাগ এবং গ্রোথ প্ল্যান।",
        "script": "শুটিংয়ের জন্য প্রস্তুত ভাইরাল স্ক্রিপ্ট, হুক, ক্যামেরা গাইড এবং ট্যাগ।",
        "title": "বেশি ক্লিক আনা ১০টি ভাইরাল টাইটেল, অক্ষর গণনা, A/B জুটি এবং ট্যাগ।",
        "thumb": "থাম্বনেইল CTR স্কোর, রঙ/স্পষ্টতা, মোবাইল পাঠযোগ্যতা এবং ৫টি সঠিক পরিবর্তন।",
        "hook": "শুটিংয়ের আগেই হুক শক্তি, ড্রপ-অফ ঝুঁকি, কাট/B-roll টিপস এবং ফাইনাল ফ্লো।",
        "loc": "ভিডিও স্ক্রিপ্ট ও টাইটেল অন্য ভাষার দর্শকদের উপযোগী করার প্যাক (অডিও/ভিডিও নয়)।",
        "battle": "থাম্বনেইল + টাইটেল পাশাপাশি রেখে মোবাইল ফিডে কোনটি আগে ক্লিক পাবে তার তুলনা।",
        "gap": "আপনার নিচে দর্শকরা খুঁজছেন কিন্তু ভিডিও কম আছে এমন ৫টি নতুন ভাইরাল আইডিয়া।"
    },
    "gujarati": {
        "yt": "YouTube વ્યૂઝ, કમેન્ટ્સ, હુક્સ, SEO, કમાણી અને 30-દિવસના ગ્રોથ પ્લાનનું વિશ્લેષણ.",
        "ig": "Instagram Reels રીચ, વોચ-ટાઇમ, ઓડિયો હુક્સ, કેપ્શન અને ગ્રોથ પ્લાન.",
        "tt": "TikTok કમ્પ્લીશન રેટ, લૂપ હુક્સ, FYP હેશટેગ્સ અને ગ્રોથ પ્લાન.",
        "script": "શૂટિંગ માટે તૈયાર વાયરલ સ્ક્રિપ્ટ, હુક્સ, કેમેરા ગાઇડ અને ટેગ્સ.",
        "title": "વધુ ક્લિક લાવતા 10 વાયરલ ટાઇટલ્સ, અક્ષર ગણતરી, A/B જોડી અને ટેગ્સ.",
        "thumb": "થમ્બનેલ CTR સ્કોર, રંગ/સ્પષ્ટતા, મોબાઇલ વાંચનક્ષમતા અને 5 ચોક્કસ સુધારા.",
        "hook": "શૂટ પહેલાં હુક શક્તિ, ડ્રોપ-ઓફ જોખમ, કટ/B-roll સૂચનો અને ફાઇનલ ફ્લો.",
        "loc": "વીડિયો સ્ક્રિપ્ટ અને ટાઇટલ્સને નવી ભાષાના દર્શકો મુજબ ઢાળતું પેક (ઓડિયો/વીડિયો નહીં).",
        "battle": "થમ્બનેલ + ટાઇટલ બાજુબાજુમાં મૂકી મોબાઇલ ફીડમાં કયું પહેલા ક્લિક લાવશે તેની સરખામણી.",
        "gap": "તમારા નિચમાં દર્શકો શોધી રહ્યા છે પણ વીડિયો ઓછા છે તેવા 5 નવા વાયરલ ગેપ આઇડિયા."
    },
    "punjabi": {
        "yt": "YouTube ਵਿਊਜ਼, ਕਮੈਂਟਸ, ਹੁੱਕਸ, SEO, ਕਮਾਈ ਅਤੇ 30-ਦਿਨਾਂ ਦੇ ਗਰੋਥ ਪਲਾਨ ਦਾ ਵਿਸ਼ਲੇਸ਼ਣ।",
        "ig": "Instagram Reels ਰੀਚ, ਵਾਚ-ਟਾਈਮ, ਆਡੀਓ ਹੁੱਕਸ, ਕੈਪਸ਼ਨ ਅਤੇ ਗਰੋਥ ਪਲਾਨ।",
        "tt": "TikTok ਕੰਪਲੀਸ਼ਨ ਰੇਟ, ਲੂਪ ਹੁੱਕਸ, FYP ਹੈਸ਼ਟੈਗਸ ਅਤੇ ਗਰੋਥ ਪਲਾਨ।",
        "script": "ਸ਼ੂਟਿੰਗ ਲਈ ਤਿਆਰ ਵਾਇਰਲ ਸਕ੍ਰਿਪਟ, ਹੁੱਕਸ, ਕੈਮਰਾ ਗਾਈਡ ਅਤੇ ਟੈਗਸ।",
        "title": "ਵੱਧ ਕਲਿੱਕ ਲਿਆਉਣ ਵਾਲੇ 10 ਵਾਇਰਲ ਟਾਈਟਲ, ਅੱਖਰ ਗਿਣਤੀ, A/B ਜੋੜੀ ਅਤੇ ਟੈਗਸ।",
        "thumb": "ਥੰਬਨੇਲ CTR ਸਕੋਰ, ਰੰਗ/ਸਪਸ਼ਟਤਾ, ਮੋਬਾਈਲ ਪੜ੍ਹਨਯੋਗਤਾ ਅਤੇ 5 ਸਟੀਕ ਸੁਧਾਰ।",
        "hook": "ਸ਼ੂਟ ਤੋਂ ਪਹਿਲਾਂ ਹੁੱਕ ਤਾਕਤ, ਡ੍ਰੌਪ-ਆਫ ਥਾਵਾਂ, ਕੱਟ/B-roll ਸੁਝਾਅ ਅਤੇ ਫਾਈਨਲ ਫਲੋ।",
        "loc": "ਵੀਡੀਓ ਸਕ੍ਰਿਪਟ ਤੇ ਟਾਈਟਲ ਨੂੰ ਨਵੀਂ ਭਾਸ਼ਾ ਦੇ ਦਰਸ਼ਕਾਂ ਮੁਤਾਬਕ ਢਾਲਣ ਵਾਲਾ ਪੈਕ (ਆਡੀਓ/ਵੀਡੀਓ ਨਹੀਂ)।",
        "battle": "ਥੰਬਨੇਲ + ਟਾਈਟਲ ਨਾਲ-ਨਾਲ ਰੱਖ ਕੇ ਮੋਬਾਈਲ ਫੀਡ ਵਿੱਚ ਕਿਹੜਾ ਪਹਿਲਾਂ ਕਲਿੱਕ ਲਿਆਵੇਗਾ ਇਸ ਦੀ ਤੁਲਨਾ।",
        "gap": "ਤੁਹਾਡੇ ਨਿਚ ਵਿੱਚ ਦਰਸ਼ਕ ਕੀ ਲੱਭ ਰਹੇ ਹਨ ਪਰ ਵੀਡੀਓ ਘੱਟ ਹਨ — ਅਜਿਹੇ 5 ਨਵੇਂ ਗੈਪ ਆਈਡੀਆ।"
    },
    "odia": {
        "yt": "YouTube ଭ୍ୟୁଜ୍, କମେଣ୍ଟ୍ସ, ହୁକ୍ସ, SEO, ରୋଜଗାର ଏବଂ 30-ଦିନର ଗ୍ରୋଥ୍ ପ୍ଲାନ୍ ବିଶ୍ଳେଷଣ।",
        "ig": "Instagram Reels ରିଚ୍, ୱାଚ୍-ଟାଇମ୍, ଅଡିଓ ହୁକ୍ସ, କ୍ୟାପସନ୍ ଏବଂ ଗ୍ରୋଥ୍ ପ୍ଲାନ୍।",
        "tt": "TikTok କମ୍ପ୍ଲିସନ୍ ରେଟ୍, ଲୁପ୍ ହୁକ୍ସ, FYP ହ୍ୟାସଟ୍ୟାଗ୍ସ ଏବଂ ଗ୍ରୋଥ୍ ପ୍ଲାନ୍।",
        "script": "ସୁଟିଂ ପାଇଁ ପ୍ରସ୍ତୁତ ଭାଇରାଲ୍ ସ୍କ୍ରିପ୍ଟ, ହୁକ୍ସ, କ୍ୟାମେରା ଗାଇଡ୍ ଏବଂ ଟ୍ୟାଗ୍ସ।",
        "title": "ଅଧିକ କ୍ଲିକ୍ ଆଣୁଥିବା 10ଟି ଭାଇରାଲ୍ ଟାଇଟଲ୍, ଅକ୍ଷର ଗଣନା, A/B ଯୋଡ଼ି ଏବଂ ଟ୍ୟାଗ୍ସ।",
        "thumb": "ଥମ୍ବନେଲ୍ CTR ସ୍କୋର, ରଙ୍ଗ/ସ୍ପଷ୍ଟତା, ମୋବାଇଲ୍ ପଠନୀୟତା ଏବଂ 5ଟି ସଠିକ୍ ପରିବର୍ତ୍ତନ।",
        "hook": "ସୁଟ୍ ପୂର୍ବରୁ ହୁକ୍ ଶକ୍ତି, ଡ୍ରପ୍-ଅଫ୍ ସ୍ଥାନ, କଟ୍/B-roll ପରାମର୍ଶ ଏବଂ ଫାଇନାଲ୍ ଫ୍ଲୋ।",
        "loc": "ଭିଡିଓ ସ୍କ୍ରିପ୍ଟ ଓ ଟାଇଟଲ୍ କୁ ଅନ୍ୟ ଭାଷାର ଦର୍ଶକଙ୍କ ପାଇଁ ଉପଯୋଗୀ ପ୍ୟାକ୍ (ଅଡିଓ/ଭିଡିଓ ନୁହେଁ)।",
        "battle": "ଥମ୍ବନେଲ୍ + ଟାଇଟଲ୍ ପାଖାପାଖି ରଖି ମୋବାଇଲ୍ ଫିଡ୍ ରେ କେଉଁଟି ପ୍ରଥମେ କ୍ଲିକ୍ ପାଇବ ତାର ତୁଳନା।",
        "gap": "ଆପଣଙ୍କ ନିଚ୍ ରେ ଦର୍ଶକ ଖୋଜୁଥିବା କିନ୍ତୁ ଭିଡିଓ କମ୍ ଥିବା 5ଟି ନୂଆ ଭାଇରାଲ୍ ଗ୍ୟାପ୍ ଆଇଡିଆ।"
    },
    "assamese": {
        "yt": "YouTube ভিউজ, কমেণ্ট, হুক, SEO, উপাৰ্জন আৰু ৩০ দিনৰ গ্ৰোথ প্লেন বিশ্লেষণ।",
        "ig": "Instagram Reels ৰিচ, ৱাচ-টাইম, অডিঅ' হুক, কেপচন আৰু গ্ৰোথ প্লেন।",
        "tt": "TikTok কমপ্লিশ্যন ৰেট, লুপ হুক, FYP হেচটেগ আৰু গ্ৰোথ প্লেন।",
        "script": "শ্বুটিঙৰ বাবে সাজু ভাইৰেল স্ক্ৰিপ্ট, হুক, কেমেৰা গাইড আৰু টেগ।",
        "title": "অধিক ক্লিক অনা ১০টা ভাইৰেল টাইটেল, আখৰ গণনা, A/B যুটি আৰু টেগ।",
        "thumb": "থাম্বনেইল CTR স্ক'ৰ, ৰং/স্পষ্টতা, মোবাইল পঢ়াৰ সুবিধা আৰু ৫টা সঠিক শুধৰণি।",
        "hook": "শ্বুটিঙৰ আগতেই হুক শক্তি, ড্ৰপ-অফ স্থান, কাট/B-roll দিহা আৰু ফাইনেল ফ্ল'।",
        "loc": "ভিডিঅ' স্ক্ৰিপ্ট আৰু টাইটেল আন ভাষাৰ দৰ্শকৰ উপযোগী কৰা পেকেজ (অডিঅ'/ভিডিঅ' নহয়)।",
        "battle": "থাম্বনেইল + টাইটেল কাষত ৰাখি মোবাইল ফিডত কোনটোৱে আগতে ক্লিক পাব তাৰ তুলনা।",
        "gap": "আপোনাৰ নিচত দৰ্শকে বিচাৰি থকা কিন্তু ভিডিঅ' কম থকা ৫টা নতুন ভাইৰেল আইডিয়া।"
    },
    "urdu": {
        "yt": "YouTube ویوز، کمنٹس، ہکس، SEO، کمائی اور 30 دن کے گروتھ پلان کا تجزیہ۔",
        "ig": "Instagram Reels ریچ، واچ ٹائم، آڈیو ہکس، کیپشن اور گروتھ پلان۔",
        "tt": "TikTok تکمیل کی شرح، لوپ ہکس، FYP ہیش ٹیگز اور گروتھ پلان۔",
        "script": "شوٹنگ کے لیے تیار وائرل اسکرپٹ، ہکس، کیمرہ گائیڈ اور ٹیگز۔",
        "title": "زیادہ کلکس لانے والے 10 وائرل ٹائٹلز، حروف کی گنتی، A/B جوڑی اور ٹیگز۔",
        "thumb": "تھمب نیل CTR اسکور، رنگ/وضاحت، موبائل پر پڑھنے کی آسانی اور 5 درست تبدیلیاں۔",
        "hook": "شوٹ سے پہلے ہک کی طاقت، ڈراپ آف مقامات، کٹ/B-roll مشورے اور فائنل فلو۔",
        "loc": "ویڈیو اسکرپٹ اور ٹائٹلز کو دوسری زبان کے ناظرین کے مطابق ڈھالنے والا پیک (آڈیو/ویڈیو نہیں)۔",
        "battle": "تھمب نیل + ٹائٹل ساتھ رکھ کر موبائل فیڈ میں کون پہلے کلک لائے گا اس کا موازنہ۔",
        "gap": "آپ کے موضوع میں ناظرین کیا تلاش کر رہے ہیں مگر ویڈیوز کم ہیں — ایسے 5 نئے وائرل آئیڈیاز۔"
    },
    "bhojpuri": {
        "yt": "YouTube व्यूज, कमेंट्स, हुक्स, SEO, कमाई आ 30-दिन के ग्रोथ प्लान के विश्लेषण।",
        "ig": "Instagram Reels रीच, वॉच-टाइम, ऑडियो हुक्स, कैप्शन आ ग्रोथ प्लान।",
        "tt": "TikTok कम्प्लीशन रेट, लूप हुक्स, FYP हैशटैग्स आ ग्रोथ प्लान।",
        "script": "शूटिंग खातिर तैयार वायरल स्क्रिप्ट, हुक्स, कैमरा गाइड आ टैग्स।",
        "title": "बेसी क्लिक लावे वाला 10 वायरल टाइटल्स, अक्षर गिनती, A/B जोड़ी आ टैग्स।",
        "thumb": "थंबनेल CTR स्कोर, रंग/सफाई, मोबाइल पर पढ़े के आसानी आ 5 सटीक सुधार।",
        "hook": "शूट से पहिले हुक के ताकत, बोरियत/ड्रॉप-ऑफ जगह, कट/B-roll सुझाव आ फाइनल फ्लो।",
        "loc": "वीडियो स्क्रिप्ट आ टाइटल्स के दोसर भाषा के दर्शकन खातिर बनावे वाला पैक (ऑडियो/वीडियो ना मिली)।",
        "battle": "थंबनेल + टाइटल संगे रख के मोबाइल फीड में के पहिले क्लिक लाई एकर तुलना।",
        "gap": "राउर टॉपिक में दर्शक का खोजत बाड़े बाकिर वीडियो कम बा — अइसन 5 नया वायरल गैप आइडिया।"
    },
    "nepali": {
        "yt": "YouTube भ्यूज, कमेन्ट, हुक्स, SEO, आम्दानी र ३०-दिने ग्रोथ प्लान विश्लेषण।",
        "ig": "Instagram Reels रिच, वाच-टाइम, अडियो हुक्स, क्याप्सन र ग्रोथ प्लान।",
        "tt": "TikTok कम्प्लिशन रेट, लुप हुक्स, FYP ह्यासट्याग र ग्रोथ प्लान।",
        "script": "सुटिङका लागि तयार भाइरल स्क्रिप्ट, हुक्स, क्यामेरा गाइड र ट्यागहरू।",
        "title": "बढी क्लिक ल्याउने १० भाइरल टाइटल, अक्षर गणना, A/B जोडी र ट्यागहरू।",
        "thumb": "थम्बनेल CTR स्कोर, रङ/स्पष्टता, मोबाइल पठनीयता र ५ सटीक सुधारहरू।",
        "hook": "सुट अघि नै हुक शक्ति, ड्रप-अफ स्थान, कट/B-roll सुझाव र फाइनल फ्लो।",
        "loc": "भिडियो स्क्रिप्ट र टाइटललाई अर्को भाषाका दर्शकअनुसार बदल्ने प्याक (अडियो/भिडियो आउँदैन)।",
        "battle": "थम्बनेल + टाइटल सँगै राखेर मोबाइल फिडमा कुनले पहिले क्लिक ल्याउँछ भन्ने तुलना।",
        "gap": "तपाईंको विषयमा दर्शकले खोजिरहेका तर भिडियो कम भएका ५ नयाँ भाइरल ग्याप आइडिया।"
    },
    "sanskrit": {
        "yt": "YouTube वीक्षणानि, टिप्पण्यः, आकर्षणवाक्यानि, SEO, आयः च ३०-दिवसीयवृद्धियोजनायाः विश्लेषणम्।",
        "ig": "Instagram Reels प्रसारः, वीक्षणसमयः, ध्वनि-आकर्षणम्, विवरणम् च वृद्धियोजना।",
        "tt": "TikTok पूर्णवीक्षणदरः, पुनरावृत्ति-आकर्षणम्, FYP सूचकाः च वृद्धियोजना।",
        "script": "चित्रग्रहणाय सज्जा लोकप्रियपटकथा, आकर्षणवाक्यानि, चित्रग्रहणनिर्देशाः च सूचकाः।",
        "title": "अधिकचयनप्रदानि १० शीर्षकाणि, अक्षरगणना, A/B युगलम् च सूचकाः।",
        "thumb": "लघुचित्रस्य CTR अङ्काः, वर्णस्पष्टता, दूरवाण्यां पठनीयता च ५ सटीकसंशोधनानि।",
        "hook": "चित्रग्रहणात् पूर्वम् आकर्षणबलम्, विरक्तिस्थानानि, दृश्यपरिवर्तननिर्देशाः च अन्तिमप्रवाहः।",
        "loc": "पटकथां शीर्षकाणि च अन्यभाषादर्शकेभ्यः अनुकूलं कर्तुं संग्रहः (केवलं पाठः, न ध्वनिः/चलच्चित्रम्)।",
        "battle": "लघुचित्रं शीर्षकं च पार्श्वे स्थापयित्वा दूरवाण्यां किं प्रथमं चयनं प्राप्नोति इति तुलना।",
        "gap": "भवतः विषये दर्शकैः अन्विष्यमाणाः किन्तु न्यूनचलच्चित्रयुक्ताः ५ नूतनविचाराः।"
    },
    "konkani": {
        "yt": "YouTube व्ह्यूज, कमेंट्स, हुक्स, SEO, कमाई आनी 30-दिसांच्या ग्रोथ प्लॅनाचें विश्लेषण.",
        "ig": "Instagram Reels रीच, वॉच-टायम, ऑडियो हुक्स, कॅप्शन आनी ग्रोथ प्लॅन.",
        "tt": "TikTok कम्प्लीशन रेट, लूप हुक्स, FYP हॅशटॅग्स आनी ग्रोथ प्लॅन.",
        "script": "शूटिंगाक तयार व्हायरल स्क्रिप्ट, हुक्स, कॅमेरा गाइड आनी टॅग्स.",
        "title": "चड क्लिक हाडपी 10 व्हायरल टायटल्स, अक्षर मेजणी, A/B जोडी आनी टॅग्स.",
        "thumb": "थंबनेल CTR स्कोर, रंग/स्पश्टताय, मोबायलाचेर वाचपाची सुलभताय आनी 5 नेमके बदल.",
        "hook": "शूट करचे पयलीं हुक बळगें, ड्रॉप-ऑफ सुवातो, कट/B-roll सुचोवण्यो आनी फायनल फ्लो.",
        "loc": "व्हिडिओ स्क्रिप्ट आनी टायटल्स दुसरे भाशेंतल्या प्रेक्षकां खातीर जुळोवपी पॅक (ऑडियो/व्हिडिओ मेळना).",
        "battle": "थंबनेल + टायटल कुशीक दवरून मोबायल फीडार खंयचें पयलीं क्लिक हाडटा ताची तुलना.",
        "gap": "तुमच्या विशयांत प्रेक्षक सोदतात पूण व्हिडिओ उणे आसात अश्यो 5 नव्यो व्हायरल कल्पना."
    },
    "maithili": {
        "yt": "YouTube व्यूज, कमेंट्स, हुक्स, SEO, कमाई आ 30-दिनक ग्रोथ प्लानक विश्लेषण।",
        "ig": "Instagram Reels रीच, वॉच-टाइम, ऑडियो हुक्स, कैप्शन आ ग्रोथ प्लान।",
        "tt": "TikTok कम्प्लीशन रेट, लूप हुक्स, FYP हैशटैग्स आ ग्रोथ प्लान।",
        "script": "शूटिंग लेल तैयार वायरल स्क्रिप्ट, हुक्स, कैमरा गाइड आ टैग्स।",
        "title": "बेसी क्लिक अनै बला 10 वायरल टाइटल्स, अक्षर गिनती, A/B जोड़ी आ टैग्स।",
        "thumb": "थंबनेल CTR स्कोर, रंग/स्पष्टता, मोबाइल पर पढ़बाक सुविधा आ 5 सटीक सुधार।",
        "hook": "शूट सं पहिने हुक शक्ति, ड्रॉप-ऑफ स्थान, कट/B-roll सुझाव आ फाइनल फ्लो।",
        "loc": "वीडियो स्क्रिप्ट आ टाइटल्स केँ दोसर भाषाक दर्शक लेल अनुकूल बनाबय बला पैक (ऑडियो/वीडियो नहि)।",
        "battle": "थंबनेल + टाइटल संग राखि मोबाइल फीड पर कोन पहिने क्लिक आओत ताहि केर तुलना।",
        "gap": "अहाँक विषय मे दर्शक की खोजि रहल छथि मुदा वीडियो कम अछि — एहन 5 नव वायरल आइडिया।"
    },
    "dogri": {
        "yt": "YouTube व्यूज, कमेंट्स, हुक्स, SEO, कमाई ते 30-दिनें दे ग्रोथ प्लान दा विश्लेषण।",
        "ig": "Instagram Reels रीच, वॉच-टाइम, ऑडियो हुक्स, कैप्शन ते ग्रोथ प्लान।",
        "tt": "TikTok कम्प्लीशन रेट, लूप हुक्स, FYP हैशटैग्स ते ग्रोथ प्लान।",
        "script": "शूटिंग लेई तैयार वायरल स्क्रिप्ट, हुक्स, कैमरा गाइड ते टैग्स।",
        "title": "ज्यादा क्लिक आह्‌ले 10 वायरल टाइटल्स, अक्खर गिनती, A/B जोड़ी ते टैग्स।",
        "thumb": "थंबनेल CTR स्कोर, रंग/सफाई, मोबाइल पर पढ़ने दी आसानी ते 5 सटीक सुधार।",
        "hook": "शूट थमां पैह्‌लें हुक ताकत, ड्रॉप-ऑफ थाह्‌रां, कट/B-roll सलाह ते फाइनल फ्लो।",
        "loc": "वीडियो स्क्रिप्ट ते टाइटल्स गी दूई भाषा दे दर्शकें मुजब ढालने आह्‌ला पैक (ऑडियो/वीडियो नेईं)।",
        "battle": "थंबनेल + टाइटल कन्नै-कन्नै रक्खियै मोबाइल फीड च केह्‌ड़ा पैह्‌लें क्लिक आह्‌ग उसदी तुलना।",
        "gap": "तुंदे विषय च दर्शक केह् तुप्पै करदे न पर वीडियो घट्ट न — इ'नें 5 नमें वायरल आइडिया।"
    },
    "kashmiri": {
        "yt": "YouTube ویوز، کمنٹس، ہکس، SEO، کمائی تہٕ 30 دۄہن ہُنٛد گروتھ پلان تجزیہ۔",
        "ig": "Instagram Reels ریچ، واچ ٹائم، آڈیو ہکس، کیپشن تہٕ گروتھ پلان۔",
        "tt": "TikTok تکمیل شرح، لوپ ہکس، FYP ہیش ٹیگز تہٕ گروتھ پلان۔",
        "script": "شوٹنگ خٲطرٕ تیار وائرل سکرپٹ، ہکس، کیمرہ گائیڈ تہٕ ٹیگز۔",
        "title": "زیٛادٕ کلکس انن وٲلؠ 10 وائرل ٹائٹلز، حرفن ہٕنٛز گنتی، A/B جوڑی تہٕ ٹیگز۔",
        "thumb": "تھمب نیل CTR سکور، رنگ/وضاحت، موبائلس پیٹھ پرنُک آسان طریقہٕ تہٕ 5 درست تبدیلیہٕ۔",
        "hook": "شوٹ برونٛہہ ہک طاقت، ڈراپ آف جاے، کٹ/B-roll مشورٕ تہٕ فائنل فلو۔",
        "loc": "ویڈیو سکرپٹ تہٕ ٹائٹلز بیٚیہِ زبٲنؠ ہٕنٛدؠن ناظرینن مطٲبق بناون وول پیک (آڈیو/ویڈیو نہٕ)۔",
        "battle": "تھمب نیل + ٹائٹل سۭتؠ تھٲوِتھ موبائل فیڈس منٛز کُس گۄڈٕ کلک انن، تمیُک موازنہٕ۔",
        "gap": "تُہنٛدِ موضوعس منٛز ناظرین کیاہ ژھانڈان چھِ مگر ویڈیو کم چھِ — یِتھؠ 5 نٔوؠ وائرل آئیڈیاز۔"
    },
    "sindhi": {
        "yt": "YouTube ويوز، ڪمينٽس، هڪس، SEO، ڪمائي ۽ 30 ڏينهن جي گروٿ پلان جو تجزيو.",
        "ig": "Instagram Reels ريچ، واچ ٽائيم، آڊيو هڪس، ڪيپشن ۽ گروٿ پلان.",
        "tt": "TikTok مڪمل ٿيڻ جي شرح، لوپ هڪس، FYP هيش ٽيگس ۽ گروٿ پلان.",
        "script": "شوٽنگ لاءِ تيار وائرل اسڪرپٽ، هڪس، ڪئميرا گائيڊ ۽ ٽيگس.",
        "title": "وڌيڪ ڪلڪس آڻيندڙ 10 وائرل ٽائيٽلز، اکرن جي ڳڻپ، A/B جوڙي ۽ ٽيگس.",
        "thumb": "ٿمب نيل CTR اسڪور، رنگ/صفائي، موبائيل تي پڙهڻ جي آساني ۽ 5 درست تبديليون.",
        "hook": "شوٽ کان اڳ هڪ جي طاقت، ڊراپ آف جايون، ڪٽ/B-roll صلاحون ۽ فائنل فلو.",
        "loc": "وڊيو اسڪرپٽ ۽ ٽائيٽلز کي ٻي ٻوليءَ جي ناظرين مطابق ٺاهيندڙ پيڪ (آڊيو/وڊيو ناهي).",
        "battle": "ٿمب نيل + ٽائيٽل گڏ رکي موبائيل فيڊ تي ڪهڙو پهريان ڪلڪ آڻيندو ان جو مقابلو.",
        "gap": "توهان جي موضوع ۾ ناظرين ڇا ڳولي رهيا آهن پر وڊيوز گهٽ آهن — اهڙا 5 نوان وائرل خيال."
    },
    "manipuri": {
        "yt": "YouTube ভ্যুজ, কমেন্তস, হুকস, SEO, শেন্থোক অমসুং নুমিৎ ৩০গী গ্রোথ প্লান নৈনবা।",
        "ig": "Instagram Reels রীচ, ৱাচ-তাইম, ওদিও হুকস, কেপসন অমসুং গ্রোথ প্লান।",
        "tt": "TikTok মপুং ফাবা চাং, লুপ হুকস, FYP হেসতেগস অমসুং গ্রোথ প্লান।",
        "script": "সুতিংগীদমক শেম-শাবা ভাইরেল স্ক্রিপ্ত, হুকস, কেমেরা গাইদ অমসুং তেগস।",
        "title": "হেন্না ক্লিক ফংহনবা ভাইরেল তাইতল ১০, ময়েক মশিং, A/B জুতি অমসুং তেগস।",
        "thumb": "থম্বনেল CTR স্কোর, মচু/ময়েক শেংবা, মোবাইলদা পাবা নুংঙাইবা অমসুং অচুম্বা শেমদোকপা ৫।",
        "hook": "সুত তৌদ্রিঙৈদা হুক পাঙ্গল, দ্রোপ-ওফ মফম, কত/B-roll পাউতাক অমসুং ফাইনেল ফ্লো।",
        "loc": "ভিদিও স্ক্রিপ্ত অমসুং তাইতলশিং অতোপ্পা লোনগী য়েংলিবশিংগীদমক শেম্বা পেক (ওদিও/ভিদিও নত্তে)।",
        "battle": "থম্বনেল + তাইতল নাকন্দা থম্লগা মোবাইল ফিদতা করম্বনা হান্না ক্লিক ফংগনি হায়বগী চাংদম্নবা।",
        "gap": "নহাক্কী হীরমদা য়েংলিবশিংনা থিরিবা অদুবু ভিদিও য়ামদবা অনৌবা ভাইরেল আইদিয়া ৫।"
    },
    "bodo": {
        "yt": "YouTube भिउस, कमेन्टस, हुकस, SEO, खामाय आरो 30-साननि ग्रोथ प्लान बिजिरनाय।",
        "ig": "Instagram Reels रिच, वाच-टाइम, अडिअ हुकस, केपसन आरो ग्रोथ प्लान।",
        "tt": "TikTok जोबनाय हार, लुप हुकस, FYP हेसटेगस आरो ग्रोथ प्लान।",
        "script": "सुटिं खालामनो थियारि भाइरेल स्क्रिप्ट, हुकस, केमेरा गाइड आरो टेगस।",
        "title": "बांसिन क्लिक लाबोनाय 10 भाइरेल टाइटेलस, हांखो साननाय, A/B जरा आरो टेगस।",
        "thumb": "थाम्बनेल CTR स्कर, गाब/रोखाथि, मबाइलाव फरायनो गोरलै आरो 5 थार फोसाबनाय।",
        "hook": "सुट खालामनायनि सिगां हुक गोहो, ड्रप-अफ जायगा, काट/B-roll बोसोन आरो फाइनेल फ्ल'।",
        "loc": "भिडिअ स्क्रिप्ट आरो टाइटेलखौ गुबुन रावनि नायगिरिफोरनि थाखाय गोरोबहोनाय पेक (अडिअ/भिडिअ नङा)।",
        "battle": "थाम्बनेल + टाइटेल खाथियाव दोननानै मबाइल फिडाव बबे गिबियाव क्लिक मोनगोन बेनि रुजुनाय।",
        "gap": "नोंथांनि आयदायाव नायगिरिफोरा नागिरगासिनो थानाय नाथाय भिडिअ खम थानाय 5 गोदान भाइरेल सानस्रि।"
    },
    "santali": {
        "yt": "YouTube ᱧᱮᱞ, ᱠᱚᱢᱮᱱᱴ, ᱦᱩᱠ, SEO, ᱠᱟᱹᱢᱟᱹᱭ ᱟᱨ 30-ᱢᱟᱦᱟᱸ ᱜᱨᱳᱛᱷ ᱯᱞᱟᱱ ᱵᱤᱥᱞᱮᱥᱚᱱ᱾",
        "ig": "Instagram Reels ᱨᱤᱪ, ᱣᱟᱪ-ᱴᱟᱭᱤᱢ, ᱚᱰᱤᱭᱳ ᱦᱩᱠ, ᱠᱮᱯᱥᱚᱱ ᱟᱨ ᱜᱨᱳᱛᱷ ᱯᱞᱟᱱ᱾",
        "tt": "TikTok ᱯᱩᱨᱟᱹᱣ ᱫᱚᱨ, ᱞᱩᱯ ᱦᱩᱠ, FYP ᱦᱮᱥᱴᱮᱜᱽ ᱟᱨ ᱜᱨᱳᱛᱷ ᱯᱞᱟᱱ᱾",
        "script": "ᱥᱩᱴᱤᱝ ᱞᱟᱹᱜᱤᱫ ᱛᱮᱭᱟᱨ ᱵᱷᱟᱭᱨᱟᱞ ᱥᱠᱨᱤᱯᱴ, ᱦᱩᱠ, ᱠᱮᱢᱮᱨᱟ ᱜᱟᱭᱤᱰ ᱟᱨ ᱴᱮᱜᱽ᱾",
        "title": "ᱵᱟᱹᱲᱛᱤ ᱠᱞᱤᱠ ᱟᱹᱜᱩᱭᱮᱫ 10 ᱵᱷᱟᱭᱨᱟᱞ ᱴᱟᱭᱴᱮᱞ, ᱚᱞ ᱞᱮᱠᱷᱟ, A/B ᱡᱚᱲᱟ ᱟᱨ ᱴᱮᱜᱽ᱾",
        "thumb": "ᱛᱷᱟᱢᱵᱽᱱᱮᱞ CTR ᱥᱠᱳᱨ, ᱨᱚᱝ/ᱥᱟᱯᱷᱟ, ᱢᱳᱵᱟᱭᱤᱞ ᱨᱮ ᱯᱟᱲᱦᱟᱣ ᱟᱨ 5 ᱴᱷᱤᱠ ᱥᱩᱫᱷᱨᱟᱹᱣ᱾",
        "hook": "ᱥᱩᱴ ᱢᱟᱲᱟᱝ ᱨᱮ ᱦᱩᱠ ᱫᱟᱲᱮ, ᱰᱨᱚᱯ-ᱚᱯᱷ ᱡᱟᱭᱜᱟ, ᱠᱟᱴ/B-roll ᱥᱩᱡᱷᱟᱹᱣ ᱟᱨ ᱯᱷᱟᱭᱱᱟᱞ ᱯᱷᱞᱳ᱾",
        "loc": "ᱵᱷᱤᱰᱤᱭᱳ ᱥᱠᱨᱤᱯᱴ ᱟᱨ ᱴᱟᱭᱴᱮᱞ ᱮᱴᱟᱜ ᱯᱟᱹᱨᱥᱤ ᱧᱮᱧᱮᱞᱤᱭᱟᱹ ᱞᱟᱹᱜᱤᱫ ᱵᱚᱫᱚᱞ ᱯᱮᱠ (ᱚᱰᱤᱭᱳ/ᱵᱷᱤᱰᱤᱭᱳ ᱵᱟᱝ)᱾",
        "battle": "ᱛᱷᱟᱢᱵᱽᱱᱮᱞ + ᱴᱟᱭᱴᱮᱞ ᱥᱟᱶᱛᱮ ᱫᱚᱦᱚ ᱠᱟᱛᱮ ᱢᱳᱵᱟᱭᱤᱞ ᱯᱷᱤᱰ ᱨᱮ ᱚᱠᱟ ᱢᱟᱲᱟᱝ ᱠᱞᱤᱠ ᱧᱟᱢᱟ ᱚᱱᱟ ᱛᱩᱞᱟᱹᱡᱚᱠᱷᱟ᱾",
        "gap": "ᱟᱢᱟᱜ ᱵᱤᱥᱚᱭ ᱨᱮ ᱧᱮᱧᱮᱞᱤᱭᱟᱹ ᱠᱚ ᱯᱟᱸᱡᱟᱭᱮᱫ ᱢᱮᱱᱠᱷᱟᱱ ᱵᱷᱤᱰᱤᱭᱳ ᱠᱚᱢ ᱢᱮᱱᱟᱜ 5 ᱱᱟᱣᱟ ᱵᱷᱟᱭᱨᱟᱞ ᱩᱭᱦᱟᱹᱨ᱾"
    }
}

def get_tab_description(tab_key, lang_label):
    l = (lang_label or "").lower()
    if "tenglish" in l or "telugu" in l:
        lang_key = "telugu"
    elif "hinglish" in l or "hindi" in l:
        lang_key = "hindi"
    else:
        lang_key = "english"
        for k in TAB_DESCRIPTIONS_ALL_LANGS:
            if k in l:
                lang_key = k
                break
    return TAB_DESCRIPTIONS_ALL_LANGS.get(lang_key, TAB_DESCRIPTIONS_ALL_LANGS["english"]).get(tab_key, "")

# --- 15. MAIN WORKSPACE ---
_ROW1_TABS = [
    ("yt", "📺 YouTube Analyzer"),
    ("ig", "📸 Instagram Reels"),
    ("tt", "🎵 TikTok Analyzer"),
    ("script", "✍️ Viral Script"),
    ("title", "🏷️ Viral Title"),
]
_ROW2_TABS = [
    ("thumb", "🖼️ Thumbnail Checker"),
    ("hook", "🪝 Hook Predictor"),
    ("loc", "🌐 Localization Pack"),
    ("battle", "⚔️ 5-Sec Scroll Battle"),
    ("gap", "💡 Content Gap Finder"),
]

_r1_cols = st.columns(5)
for _col, (_tid, _tlabel) in zip(_r1_cols, _ROW1_TABS):
    with _col:
        _is_act = (st.session_state.active_tool_tab == _tid)
        if st.button(_tlabel, key=f"nav_tab_{_tid}", type=("primary" if _is_act else "secondary"), use_container_width=True):
            st.session_state.active_tool_tab = _tid
            st.rerun()

_r2_cols = st.columns(5)
for _col, (_tid, _tlabel) in zip(_r2_cols, _ROW2_TABS):
    with _col:
        _is_act = (st.session_state.active_tool_tab == _tid)
        if st.button(_tlabel, key=f"nav_tab_{_tid}", type=("primary" if _is_act else "secondary"), use_container_width=True):
            st.session_state.active_tool_tab = _tid
            st.rerun()

_typed_sample = " ".join([
    str(st.session_state.get("script_topic_w", "")),
    str(st.session_state.get("title_topic_input", "")),
    str(st.session_state.get("hook_script_input", "")),
    str(st.session_state.get("loc_source_input", "")),
    str(st.session_state.get("battle_title_a", "")),
    str(st.session_state.get("gap_niche_input", ""))
])
_auto_guessed_desc_lang = detect_language_from_text(_typed_sample) or st.session_state.yt_detected_lang or "English"
_ui_desc_lang = report_lang if "Auto-Detect" not in report_lang else _auto_guessed_desc_lang

if st.session_state.active_tool_tab == "yt":
    st.markdown(f'<div class="tab-intro-box">{get_tab_description("yt", _ui_desc_lang)}</div>', unsafe_allow_html=True)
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
        elif can_generate_report():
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
                    comments_block = "\n".join(data["comments"][:15]) if data["comments"] else "No public comments available."
                    lang_instruction = (
                        "First, automatically detect the primary spoken/written language of this video from its Title, Description, Audio Language tag, and Comments (e.g., Telugu, Hindi, Tamil, Kannada, Malayalam, Marathi, Bengali, Gujarati, Punjabi, Odia, Assamese, Urdu, Bhojpuri, English, etc.). Start the very first line with: **🌐 Detected Video Language: <Language Name>** and write the ENTIRE 6-section report in that exact detected language!"
                        if "Auto-Detect" in report_lang
                        else f"Start the very first line with: **🌐 Report Language: {report_lang}** and write the ENTIRE 6-section report in **{report_lang}**!"
                    )

                    pre_lang = detect_video_language(data)
                    if "Auto-Detect" in report_lang and pre_lang:
                        st.session_state.yt_detected_lang = pre_lang
                        lang_instruction += f" (A quick audio-tag/script check suggests the video language is likely: {pre_lang}. Confirm it from the video data below before deciding.)"

                    prompt = f"""
You are a warm, encouraging, expert human social media growth advisor ("సలహాదారు" / advisor).
{lang_instruction}
Target Audience Scope: **{audience_scope}**.
Write a deeply detailed, crystal-clear, easy-to-understand growth audit report (1,100 to 1,500 words) using simple everyday spoken words (never use complex bookish words, and if writing in Telugu NEVER use the word 'మెంటర్'—use 'సలహాదారు' instead).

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
- Expand the video's story in detail (around 220-300 words): break down the viewer's starting pain point, how the video unfolds step by step (setup, core demonstration/solution, key takeaway), and the real-life impact it creates so the creator feels you truly followed every beat of their video.
- Genuinely appreciate the creator's effort, clarity, honesty, and connection with viewers.

### 💬 2. Real Audience Comments & Translation
- Pick 4 to 5 real viewer comments from above, translate/present them naturally in the target report language with the viewer's name, explain what viewers are feeling/asking, and give 3 ready-to-copy reply templates (including one for doubts/questions).

### 🔥 3. 3 Next Viral Video Ideas + 5-Second Opening Hooks
- Give 3 practical, high-demand follow-up video ideas directly answering viewer needs, each with a word-for-word **5-second opening Hook**, **key points to cover**, and a **Thumbnail idea**.

### 🎯 4. Copy-Paste SEO Makeover (Titles, Description & 15 Tags)
- Provide 3 clickable high-CTR title options, a ready-to-paste SEO description hook + key bullet summary, and 15 searchable tags.

### 💰 5. Monetization & Earning Blueprint
- Give concrete, actionable ways this specific creator can earn money (AdSense niche potential, relevant affiliate/tool/product recommendations, and practical sponsorship/brand pitch angles).

### 📅 6. 30-Day Step-by-Step Action Plan
- Give a complete, concise Week 1 to Week 4 checklist of specific actions the creator can execute immediately to boost watch time, comments, and subscribers, and end cleanly with a final encouraging closing line.
"""
                    yt_status_slot.markdown(f'<div class="loading-pill">{ui["generating"]}</div>', unsafe_allow_html=True)
                    report_box = st.empty()
                    full_text = ""
                    lang_saved = False
                    try:
                        for piece in generate_report_stream(prompt):
                            if piece == STREAM_RESET:
                                full_text = ""
                                lang_saved = False
                                continue
                            full_text += piece
                            if "Auto-Detect" in report_lang and not lang_saved:
                                m_early = re.search(r"Detected Video Language:\s*\**\s*([A-Za-z]+)(?=[\s\*\(\n.,])", full_text)
                                if m_early:
                                    st.session_state.yt_detected_lang = m_early.group(1)
                                    lang_saved = True
                            report_box.markdown(full_text)
                        yt_status_slot.empty()
                        report_box.empty()
                        stats_prefix = f"<!--STATS:{data['views']}|{data['likes']}|{data['comment_count']}-->\n"
                        st.session_state.yt_report = stats_prefix + full_text
                        st.session_state.yt_vid_id = vid_id
                        if "Auto-Detect" in report_lang:
                            m_lang = re.search(r"Detected Video Language:\s*\**\s*([A-Za-z]+)", full_text)
                            st.session_state.yt_detected_lang = m_lang.group(1) if m_lang else pre_lang
                        st.session_state["yt_last_logged_rate"] = ""
                        st.session_state["yt_last_logged_fb"] = ""
                        if not st.session_state.pro_unlocked:
                            increment_free_used(st.session_state.verified_email)
                        log_usage_to_sheet(st.session_state.verified_email or "PRO", "YouTube", yt_url.strip())
                        st.rerun()
                    except Exception as e:
                        yt_status_slot.empty()
                        st.error(str(e))

    if st.session_state.yt_report:
        st.success(ui["done"])
        m_stats = re.search(r"<!--STATS:(\d+)\|(\d+)\|(\d+)-->", st.session_state.yt_report)
        if m_stats:
            v_num, l_num, c_num = int(m_stats.group(1)), int(m_stats.group(2)), int(m_stats.group(3))
            k1, k2, k3 = st.columns(3)
            k1.metric("👁️ Views", f"{v_num:,}")
            k2.metric("👍 Likes", f"{l_num:,}")
            k3.metric("💬 Comments", f"{c_num:,}")
        clean_yt = re.sub(r"<!--STATS:.*?-->\n?", "", st.session_state.yt_report)
        dr1, dr2 = st.columns([2.3, 1.2])
        with dr1:
            st.download_button(
                ui["download"],
                data=clean_yt,
                file_name=f"TrendSutra_Report_{st.session_state.yt_vid_id or 'YouTube'}.txt",
                mime="text/plain",
                use_container_width=True
            )
        cur_vid_key = st.session_state.yt_vid_id or "video"
        with dr2:
            q_rate = st.selectbox(
                "Quick Rate",
                ["⭐ Rate Report", "⭐⭐⭐⭐⭐ 5", "⭐⭐⭐⭐ 4", "⭐⭐⭐ 3", "⭐⭐ 2", "⭐ 1"],
                label_visibility="collapsed",
                key=f"yt_quick_rate_{cur_vid_key}"
            )
            rate_sig = f"{cur_vid_key}:{q_rate}"
            if q_rate != "⭐ Rate Report" and st.session_state.get("yt_last_logged_rate") != rate_sig:
                st.session_state["yt_last_logged_rate"] = rate_sig
                r_user = st.session_state.verified_email or st.session_state.pro_label or "Guest"
                log_usage_to_sheet(r_user, f"Rating-{q_rate}", f"YT:{cur_vid_key}")
                st.toast("🙏 Thanks for your rating!")
        fb1, fb2 = st.columns([3.8, 1.2])
        with fb1:
            top_fb = st.text_input(
                "Top Feedback",
                placeholder="💬 Quick feedback or suggestion...",
                label_visibility="collapsed",
                key=f"yt_top_feedback_{cur_vid_key}"
            )
        with fb2:
            if st.button("Send Feedback ✉️", key=f"btn_top_fb_{cur_vid_key}", use_container_width=True):
                fb_text = top_fb.strip() or "No text"
                fb_sig = f"{cur_vid_key}:{q_rate}:{fb_text}"
                if st.session_state.get("yt_last_logged_fb") != fb_sig:
                    st.session_state["yt_last_logged_fb"] = fb_sig
                    r_user = st.session_state.verified_email or st.session_state.pro_label or "Guest"
                    rate_tag = q_rate if q_rate != "⭐ Rate Report" else "Feedback"
                    log_usage_to_sheet(r_user, f"{rate_tag}-FB", fb_text)
                    st.toast("🙏 Feedback sent!")
        st.markdown(clean_yt)

elif st.session_state.active_tool_tab == "ig":
    st.markdown(f'<div class="tab-intro-box">{get_tab_description("ig", _ui_desc_lang)}</div>', unsafe_allow_html=True)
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
        elif can_generate_report():
            ig_status_slot.markdown(f'<div class="loading-pill">{ui["generating"]}</div>', unsafe_allow_html=True)
            target_l = (st.session_state.yt_detected_lang or "Hindi or English (or detected regional language from link context)") if "Auto-Detect" in report_lang else report_lang
            ig_prompt = f"""
You are a warm, encouraging human Instagram Reels growth advisor ("సలహాదారు" / advisor).
Write a detailed 6-section Instagram Reels growth audit (1,000+ words) in **{target_l}** for a **{audience_scope}** audience using simple spoken words.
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
                    if piece == STREAM_RESET:
                        full_text = ""
                        continue
                    full_text += piece
                    report_box.markdown(full_text)
                ig_status_slot.empty()
                report_box.empty()
                st.session_state.ig_report = full_text
                st.session_state.ig_report_url = ig_url.strip()
                if not st.session_state.pro_unlocked:
                    increment_free_used(st.session_state.verified_email)
                log_usage_to_sheet(st.session_state.verified_email or "PRO", "Instagram", ig_url.strip())
                st.rerun()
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
        ig_key = re.sub(r"[^a-zA-Z0-9_-]", "_", (st.session_state.ig_report_url or "reel")[-40:])
        render_feedback_bar(f"ig_{ig_key}", f"IG:{st.session_state.ig_report_url or 'Reel'}")
        st.markdown(st.session_state.ig_report)

elif st.session_state.active_tool_tab == "tt":
    st.markdown(f'<div class="tab-intro-box">{get_tab_description("tt", _ui_desc_lang)}</div>', unsafe_allow_html=True)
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
        elif can_generate_report():
            tt_status_slot.markdown(f'<div class="loading-pill">{ui["generating"]}</div>', unsafe_allow_html=True)
            target_l = (st.session_state.yt_detected_lang or "English (or detected regional language from link context)") if "Auto-Detect" in report_lang else report_lang
            tt_prompt = f"""
You are a warm, encouraging human TikTok growth advisor ("సలహాదారు" / advisor).
Write a detailed 6-section TikTok growth audit (1,000+ words) in **{target_l}** for a **{audience_scope}** audience using simple spoken words.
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
                    if piece == STREAM_RESET:
                        full_text = ""
                        continue
                    full_text += piece
                    report_box.markdown(full_text)
                tt_status_slot.empty()
                report_box.empty()
                st.session_state.tt_report = full_text
                st.session_state.tt_report_url = tt_url.strip()
                if not st.session_state.pro_unlocked:
                    increment_free_used(st.session_state.verified_email)
                log_usage_to_sheet(st.session_state.verified_email or "PRO", "TikTok", tt_url.strip())
                st.rerun()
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
        tt_key = re.sub(r"[^a-zA-Z0-9_-]", "_", (st.session_state.tt_report_url or "video")[-40:])
        render_feedback_bar(f"tt_{tt_key}", f"TT:{st.session_state.tt_report_url or 'Video'}")
        st.markdown(st.session_state.tt_report)

elif st.session_state.active_tool_tab == "script":
    st.markdown(f'<div class="tab-intro-box">{get_tab_description("script", _ui_desc_lang)}</div>', unsafe_allow_html=True)
    sc1, sc2, sc3 = st.columns([2.2, 1.2, 1.2])
    with sc1:
        script_topic = st.text_input(
            "Script Topic",
            placeholder="Enter Video Topic (e.g., How to grow on YouTube in 2026)...",
            label_visibility="collapsed"
        )
    with sc2:
        script_platform = st.selectbox(
            "Platform",
            ["YouTube Long Video", "YouTube Shorts", "Instagram Reels", "TikTok Video"],
            label_visibility="collapsed"
        )
    with sc3:
        script_tone = st.selectbox(
            "Tone",
            ["Engaging & Storytelling", "High-Energy Viral", "Educational & Clear", "Emotional & Inspiring", "Comedy & Relatable"],
            label_visibility="collapsed"
        )

    script_link = st.text_input(
        "Reference YouTube Link (Optional)",
        placeholder="🔗 Optional: paste a YouTube link - script language auto-follows that video (Auto-Detect mode)...",
        key="script_ref_link",
        label_visibility="collapsed"
    )

    if "Auto-Detect" in report_lang:
        if script_link.strip():
            st.caption("🌐 Auto: script language will follow the reference video link.")
        else:
            _pl = resolve_target_language(report_lang, "", script_topic, st.session_state.yt_detected_lang, "the same language as your topic (English if unclear)")
            st.caption(f"🌐 Auto: script will be in {_pl}. For another language, choose it in the sidebar or paste a YouTube link above.")
    else:
        st.caption(f"🌐 Script language: {report_lang}")

    sb1, sb2 = st.columns([1.8, 3.2])
    with sb1:
        run_script = st.button("✍️ Generate Viral Script", key="btn_script", type="primary", use_container_width=True)
    with sb2:
        script_status_slot = st.empty()

    if run_script:
        if not script_topic.strip():
            st.warning(ui["paste_warn"].replace("వీడియో లింక్", "వీడియో టాపిక్").replace("video link", "video topic"))
        elif can_generate_report():
            script_status_slot.markdown(f'<div class="loading-pill">{ui["generating"]}</div>', unsafe_allow_html=True)
            link_lang, link_title = language_from_link(script_link)
            target_l = resolve_target_language(
                report_lang, link_lang, script_topic, st.session_state.yt_detected_lang, AUTO_FALLBACK_TOPIC
            )
            st.session_state.script_lang_used = target_l
            script_prompt = f"""
You are a warm, encouraging, expert human viral video scriptwriter ("సలహాదారు" / advisor).
Write a complete, ready-to-record, high-retention viral script in **{target_l}** for **{script_platform}** with a **{script_tone}** tone, targeting a **{audience_scope}** audience.
Use simple, natural, everyday spoken words (if writing in Telugu, NEVER use the word 'మెంటర్'—use 'సలహాదారు' instead).

VIDEO TOPIC: {script_topic.strip()}
{("REFERENCE VIDEO TITLE (for context/style): " + link_title) if link_title else ""}

STRICTLY FOLLOW THIS STRUCTURE (Translate headings into {target_l}):
### 🎬 1. Complete Continuous Story & Word-for-Word Script
- Write the COMPLETE spoken story/script smoothly from beginning to end first (Hook -> Pain Point / Setup -> Core Story & Steps -> Climax / Key Takeaway -> Call-to-Action) without breaking mid-story with camera/production cues.

### 🎯 2. 3 High-CTR Title & Thumbnail Text Ideas
- Provide 3 curiosity-driven titles and bold 3-word thumbnail text overlays.

### ⚡ 3. 3 Viral 5-Second Opening Hooks (Word-for-Word)
- Write 3 different scroll-stopping opening hooks with camera/visual cues.

### 🎥 4. Recording, Camera & Visual Directions
- Provide clear step-by-step recording & shooting directions for the script above: scene-by-scene camera framing/angles, voice tone & expressions, on-screen text popups, and B-roll shots.

### 🔁 5. Retention Triggers & Pattern Interrupts
- List 3 specific moments in the script designed to stop viewers from swiping away.

### 📢 6. Caption, Description & 15 Viral Tags/Hashtags
- Provide a ready-to-paste caption/description and 15 searchable tags.
"""
            report_box = st.empty()
            full_text = ""
            try:
                for piece in generate_report_stream(script_prompt):
                    if piece == STREAM_RESET:
                        full_text = ""
                        continue
                    full_text += piece
                    report_box.markdown(full_text)
                script_status_slot.empty()
                report_box.empty()
                st.session_state.script_report = full_text
                if not st.session_state.pro_unlocked:
                    increment_free_used(st.session_state.verified_email)
                log_usage_to_sheet(st.session_state.verified_email or "PRO", f"Script-{script_platform}", script_topic.strip())
                st.rerun()
            except Exception as e:
                script_status_slot.empty()
                st.error(str(e))

    if st.session_state.script_report:
        st.success(ui["done"])
        if st.session_state.script_lang_used:
            st.caption(f"🌐 Language: {st.session_state.script_lang_used}")
        st.download_button(
            ui["download"],
            data=st.session_state.script_report,
            file_name="TrendSutra_Viral_Script.txt",
            mime="text/plain",
            use_container_width=True
        )
        script_key = re.sub(r"[^a-zA-Z0-9_-]", "_", (script_topic.strip() or "script")[:30])
        render_feedback_bar(f"script_{script_key}", f"Script:{script_topic.strip() or 'Topic'}")
        st.markdown(st.session_state.script_report)

elif st.session_state.active_tool_tab == "title":
    st.markdown(f'<div class="tab-intro-box">{get_tab_description("title", _ui_desc_lang)}</div>', unsafe_allow_html=True)
    tlc1, tlc2, tlc3 = st.columns([2.2, 1.2, 1.2])
    with tlc1:
        title_topic = st.text_input(
            "Title Topic",
            placeholder="Enter Video Topic (e.g., కుక్క కరిస్తే ఏం చేయాలి / How to grow on YouTube)...",
            key="title_topic_input",
            label_visibility="collapsed"
        )
    with tlc2:
        title_platform = st.selectbox(
            "Title Platform",
            ["YouTube Long Video", "YouTube Shorts", "Instagram Reels", "TikTok Video"],
            key="title_platform_select",
            label_visibility="collapsed"
        )
    with tlc3:
        title_tone = st.selectbox(
            "Title Tone",
            ["Curiosity & Intriguing", "Emotional & Urgent", "Comedy & Relatable", "Educational & How-To", "Numbered List & Viral"],
            key="title_tone_select",
            label_visibility="collapsed"
        )

    tl_opt1, tl_opt2 = st.columns([2.2, 2.8])
    with tl_opt1:
        title_keyword = st.text_input(
            "Must-Include Keyword (Optional)",
            placeholder="🔑 Optional: Keyword to include in titles...",
            key="title_keyword_input",
            label_visibility="collapsed"
        )
    with tl_opt2:
        title_link = st.text_input(
            "Reference YouTube Link (Optional)",
            placeholder="🔗 Optional: paste a YouTube link - title language auto-follows that video...",
            key="title_ref_link",
            label_visibility="collapsed"
        )

    if "Auto-Detect" in report_lang:
        if title_link.strip():
            st.caption("🌐 Auto: title language will follow the reference video link.")
        else:
            _ttl = resolve_target_language(report_lang, "", f"{title_topic} {title_keyword}", st.session_state.yt_detected_lang, "the same language as your topic (English if unclear)")
            st.caption(f"🌐 Auto: titles will be in {_ttl}. For another language, choose it in the sidebar or paste a YouTube link above.")
    else:
        st.caption(f"🌐 Title language: {report_lang}")

    tlb1, tlb2 = st.columns([1.8, 3.2])
    with tlb1:
        run_title = st.button("🏷️ Generate 10 Viral Titles", key="btn_title", type="primary", use_container_width=True)
    with tlb2:
        title_status_slot = st.empty()

    if run_title:
        if not title_topic.strip():
            st.warning(ui["paste_warn"].replace("వీడియో లింక్", "వీడియో టాపిక్").replace("video link", "video topic"))
        elif can_generate_report():
            title_status_slot.markdown(f'<div class="loading-pill">{ui["generating"]}</div>', unsafe_allow_html=True)
            link_lang, link_title = language_from_link(title_link)
            target_l = resolve_target_language(
                report_lang, link_lang, f"{title_topic} {title_keyword}", st.session_state.yt_detected_lang, AUTO_FALLBACK_TOPIC
            )
            st.session_state.title_lang_used = target_l
            kw_line = f"MUST-INCLUDE KEYWORD: {title_keyword.strip()}" if title_keyword.strip() else "MUST-INCLUDE KEYWORD: None specified (use high-search natural keywords)"
            ref_line = f"REFERENCE VIDEO TITLE (for context/style): {link_title}" if link_title else ""

            title_prompt = f"""
You are a warm, encouraging, expert human YouTube & Social Media CTR & Title Strategist ("సలహాదారు" / advisor).
Generate a comprehensive, high-CTR Viral Title Package in **{target_l}** for **{title_platform}** with a **{title_tone}** tone, targeting a **{audience_scope}** audience.
Use simple, natural, everyday spoken words (if writing in Telugu, NEVER use the word 'మెంటర్'—use 'సలహాదారు' instead).

VIDEO TOPIC: {title_topic.strip()}
{kw_line}
{ref_line}

STRICTLY FOLLOW THIS STRUCTURE (Translate all headings and explanations into {target_l}):
### 🏆 1. 10 High-CTR Viral Titles (Different Styles + Character Count)
Generate 10 distinct, scroll-stopping titles covering varied proven styles (Curiosity-driven, Numbered List like "5 Mistakes...", Emotional, How-To, Urgent/Warning, Story-based).
For EACH of the 10 titles, strictly format it like this:
1. **[Exact Title Here]** — `(XX characters)` [Add `⚠️ >100 chars` ONLY if the title exceeds 100 characters, otherwise `✅ Search-Safe`]
   - *Why it works:* One clear, practical line explaining the psychological hook behind this title.

### 🖼️ 2. Thumbnail Text Overlays for Top 3 Titles (3 Words Max)
- For Title #1, Title #2, and Title #3 above, provide a bold, punchy **3-word thumbnail text** that complements the title without repeating the exact same words.

### ⚖️ 3. A/B Test Winner Pair
- Pick the **2 strongest titles** from the list (Option A vs. Option B) for YouTube Test & Compare, and explain clearly which one may win for browse/home feed clicks vs. search clicks and why.

### 🏷️ 4. High-Search Tags & Hashtags
- Provide 15 high-volume searchable tags (comma-separated) and 5 trending hashtags tailored to this topic.
"""
            report_box = st.empty()
            full_text = ""
            try:
                for piece in generate_report_stream(title_prompt):
                    if piece == STREAM_RESET:
                        full_text = ""
                        continue
                    full_text += piece
                    report_box.markdown(full_text)
                title_status_slot.empty()
                report_box.empty()
                st.session_state.title_report = full_text
                if not st.session_state.pro_unlocked:
                    increment_free_used(st.session_state.verified_email)
                log_usage_to_sheet(st.session_state.verified_email or "PRO", f"Titles-{title_platform}", title_topic.strip())
                st.rerun()
            except Exception as e:
                title_status_slot.empty()
                st.error(str(e))

    if st.session_state.title_report:
        st.success(ui["done"])
        if st.session_state.title_lang_used:
            st.caption(f"🌐 Language: {st.session_state.title_lang_used}")
        st.download_button(
            ui["download"],
            data=st.session_state.title_report,
            file_name="TrendSutra_Viral_Titles.txt",
            mime="text/plain",
            use_container_width=True
        )
        title_key = re.sub(r"[^a-zA-Z0-9_-]", "_", (title_topic.strip() or "titles")[:30])
        render_feedback_bar(f"title_{title_key}", f"Titles:{title_topic.strip() or 'Topic'}")
        st.markdown(st.session_state.title_report)

elif st.session_state.active_tool_tab == "thumb":
    st.markdown(f'<div class="tab-intro-box">{get_tab_description("thumb", _ui_desc_lang)}</div>', unsafe_allow_html=True)
    tc_col1, tc_col2 = st.columns([2.5, 2.5])
    with tc_col1:
        thumb_file = st.file_uploader(
            "Upload Thumbnail Image (JPG, PNG, WEBP)",
            type=["jpg", "jpeg", "png", "webp"],
            key="thumb_uploader"
        )
    with tc_col2:
        thumb_title = st.text_input(
            "Video Title (Optional)",
            placeholder="Enter Video Title to check Title + Thumbnail synergy..."
        )
        thumb_link = st.text_input(
            "Reference YouTube Link (Optional)",
            placeholder="🔗 Optional: YouTube link - audit language auto-follows that video...",
            key="thumb_ref_link",
            label_visibility="collapsed"
        )
        if "Auto-Detect" in report_lang:
            if thumb_link.strip():
                st.caption("🌐 Auto: audit language will follow the reference video link.")
            else:
                _tl = resolve_target_language(report_lang, "", thumb_title, st.session_state.yt_detected_lang, "the same language as your title (English if unclear)")
                st.caption(f"🌐 Auto: audit will be in {_tl}. For another language, choose it in the sidebar.")
        else:
            st.caption(f"🌐 Audit language: {report_lang}")
        run_thumb = st.button("🖼️ Check Thumbnail CTR & Score", key="btn_thumb", type="primary", use_container_width=True)
        thumb_status_slot = st.empty()

    if thumb_file is not None:
        st.image(thumb_file, caption="Uploaded Thumbnail Preview", width=360)

    if run_thumb:
        if thumb_file is None:
            st.warning("⚠️ Please upload a thumbnail image first.")
        elif can_generate_report():
            thumb_status_slot.markdown(f'<div class="loading-pill">{ui["generating"]}</div>', unsafe_allow_html=True)
            link_lang, link_title = language_from_link(thumb_link)
            effective_title = thumb_title.strip() or link_title
            target_l = resolve_target_language(
                report_lang, link_lang, effective_title, st.session_state.yt_detected_lang, AUTO_FALLBACK_THUMB
            )
            st.session_state.thumb_lang_used = target_l
            img_bytes = thumb_file.getvalue()
            mime_type = thumb_file.type or "image/png"
            image_part = types.Part.from_bytes(data=img_bytes, mime_type=mime_type)

            thumb_prompt = f"""
You are a warm, encouraging, expert YouTube & Social Media CTR & Thumbnail design advisor ("సలహాదారు" / advisor).
Analyze this uploaded thumbnail image in detail and write a clear, actionable audit report in **{target_l}** for a **{audience_scope}** audience.
Use simple, everyday spoken words (if writing in Telugu, NEVER use the word 'మెంటర్'—use 'సలహాదారు' instead).
Video Title Context: {effective_title if effective_title else "Not provided"}

STRICTLY FOLLOW THIS 6-SECTION STRUCTURE (Translate headings into {target_l}):
### 📊 1. Overall CTR Score (Out of 100) & First-Glance Verdict
- Give a realistic CTR Score (e.g., 78/100) and explain what a viewer notices in the first 0.5 seconds on a mobile screen.

### 🎨 2. Visual Contrast, Colors & Mobile Readability Audit
- Evaluate background vs. foreground separation, brightness, clutter, and how clear it looks at small mobile size.

### 🔤 3. Text Overlay & Curiosity Gap Check
- Analyze any text on the thumbnail (font size, word count, emotion) and how well it pairs with the video title without repeating words.

### 😊 4. Face Expression, Emotion & Focal Point Analysis
- Evaluate human faces, eye contact, expressions, or main object focus.

### 🛠️ 5. Top 5 Exact Fixes to Double Your Clicks (CTR)
- Give 5 concrete, easy-to-apply edits (exact color changes, text rewrites, crop/zoom adjustments).

### 💡 6. 3 High-CTR Thumbnail Redesign Concepts
- Describe 3 alternative high-converting thumbnail layouts with exact 3-word text suggestions.
"""
            report_box = st.empty()
            full_text = ""
            try:
                for piece in generate_multimodal_stream([thumb_prompt, image_part]):
                    if piece == STREAM_RESET:
                        full_text = ""
                        continue
                    full_text += piece
                    report_box.markdown(full_text)
                thumb_status_slot.empty()
                report_box.empty()
                st.session_state.thumb_report = full_text
                if not st.session_state.pro_unlocked:
                    increment_free_used(st.session_state.verified_email)
                log_usage_to_sheet(st.session_state.verified_email or "PRO", "Thumbnail-Checker", thumb_title.strip() or thumb_file.name)
                st.rerun()
            except Exception as e:
                thumb_status_slot.empty()
                st.error(str(e))

    if st.session_state.thumb_report:
        st.success(ui["done"])
        if st.session_state.thumb_lang_used:
            st.caption(f"🌐 Language: {st.session_state.thumb_lang_used}")
        st.download_button(
            ui["download"],
            data=st.session_state.thumb_report,
            file_name="TrendSutra_Thumbnail_Audit.txt",
            mime="text/plain",
            use_container_width=True
        )
        thumb_key = re.sub(r"[^a-zA-Z0-9_-]", "_", (thumb_title.strip() or (thumb_file.name if thumb_file else "thumb"))[:30])
        render_feedback_bar(f"thumb_{thumb_key}", f"Thumb:{thumb_title.strip() or (thumb_file.name if thumb_file else 'Image')}")
        st.markdown(st.session_state.thumb_report)

elif st.session_state.active_tool_tab == "hook":
    st.markdown(f'<div class="tab-intro-box">{get_tab_description("hook", _ui_desc_lang)}</div>', unsafe_allow_html=True)
    hk1, hk2 = st.columns([2.4, 1.4])
    with hk1:
        hook_platform = st.selectbox(
            "Hook Platform",
            ["YouTube Shorts", "Instagram Reels", "YouTube Long Video", "TikTok Video"],
            key="hook_platform_select",
            label_visibility="collapsed"
        )
    with hk2:
        hook_link = st.text_input(
            "Hook Ref Link",
            placeholder="🔗 Optional YouTube link...",
            key="hook_ref_link",
            label_visibility="collapsed"
        )
    hook_input = st.text_area(
        "Hook Script or Idea",
        placeholder="Paste your draft script or video idea here to check drop-off risks before shooting...",
        height=115,
        key="hook_script_input",
        label_visibility="collapsed"
    )
    if "Auto-Detect" in report_lang:
        _hl = resolve_target_language(report_lang, "", hook_input, st.session_state.yt_detected_lang, "the same language as your script/idea (English if unclear)")
        st.caption(f"🌐 Auto: headings & report in {_hl}.")
    else:
        st.caption(f"🌐 Language: {report_lang}")

    hkb1, hkb2 = st.columns([1.8, 3.2])
    with hkb1:
        run_hook = st.button("🪝 Predict Drop-Offs", key="btn_hook", type="primary", use_container_width=True)
    with hkb2:
        hook_status_slot = st.empty()

    if run_hook:
        if not hook_input.strip():
            st.warning("⚠️ Please paste your script or video idea first.")
        elif can_generate_report():
            hook_status_slot.markdown(f'<div class="loading-pill">{ui["generating"]}</div>', unsafe_allow_html=True)
            link_lang, link_title = language_from_link(hook_link)
            target_l = resolve_target_language(
                report_lang, link_lang, hook_input, st.session_state.yt_detected_lang, AUTO_FALLBACK_TOPIC
            )
            st.session_state.hook_lang_used = target_l
            hook_prompt = f"""
You are a warm, encouraging human video retention & pacing advisor ("సలహాదారు" / advisor).
Write the ENTIRE response in **{target_l}** for **{hook_platform}** ({audience_scope} audience) using simple everyday spoken words (in Telugu, use 'సలహాదారు', never 'మెంటర్').
IMPORTANT: Write ALL section headings in **{target_l}** (not English headings unless target language is English). Keep headings short and clean.

DRAFT SCRIPT / IDEA:
{hook_input.strip()}
{("REFERENCE VIDEO TITLE: " + link_title) if link_title else ""}

Follow this exact order:
First, write the complete **Hook Score & Options** (score out of 10 + 3 stronger opening hook lines) in full before any other section.
Then write:
- **Drop-Off Spots** (where viewers get bored or swipe away)
- **Fix & Cut Ideas** (exact cut, B-roll, visual, or pacing fixes)
- **Climax Check** (whether the payoff arrives on time)
- **Final Flow** (short ready-to-shoot beat flow)
"""
            report_box = st.empty()
            full_text = ""
            try:
                for piece in generate_report_stream(hook_prompt):
                    if piece == STREAM_RESET:
                        full_text = ""
                        continue
                    full_text += piece
                    report_box.markdown(full_text)
                hook_status_slot.empty()
                report_box.empty()
                st.session_state.hook_report = full_text
                if not st.session_state.pro_unlocked:
                    increment_free_used(st.session_state.verified_email)
                log_usage_to_sheet(st.session_state.verified_email or "PRO", f"Hook-{hook_platform}", hook_input.strip()[:80])
                st.rerun()
            except Exception as e:
                hook_status_slot.empty()
                st.error(str(e))

    if st.session_state.hook_report:
        st.success(ui["done"])
        if st.session_state.hook_lang_used:
            st.caption(f"🌐 Language: {st.session_state.hook_lang_used}")
        st.download_button(
            ui["download"],
            data=st.session_state.hook_report,
            file_name="TrendSutra_Hook_Retention_Report.txt",
            mime="text/plain",
            use_container_width=True
        )
        hook_key = re.sub(r"[^a-zA-Z0-9_-]", "_", (hook_input.strip() or "hook")[:30])
        render_feedback_bar(f"hook_{hook_key}", f"Hook:{hook_input.strip()[:40] or 'Idea'}")
        st.markdown(st.session_state.hook_report)

elif st.session_state.active_tool_tab == "loc":
    st.markdown(f'<div class="tab-intro-box">{get_tab_description("loc", _ui_desc_lang)}</div>', unsafe_allow_html=True)
    st.caption("ℹ️ Text pack only (voiceover script, titles, description, tags) — no audio/video file is generated. Use only for your own content.")
    lc_a, lc_b, lc_c = st.columns([1.5, 1.5, 2.0])
    with lc_a:
        loc_source_lang = st.selectbox(
            "Source Language",
            ["Auto-Detect"] + [x for x in LANGUAGES_A_TO_Z if "Auto-Detect" not in x],
            key="loc_source_lang",
            label_visibility="collapsed"
        )
    with lc_b:
        loc_target_lang = st.selectbox(
            "Target Language",
            [x for x in LANGUAGES_A_TO_Z if "Auto-Detect" not in x],
            index=6,
            key="loc_target_lang",
            label_visibility="collapsed"
        )
    with lc_c:
        loc_link = st.text_input(
            "Loc Ref Link",
            placeholder="🔗 Optional YouTube link...",
            key="loc_ref_link",
            label_visibility="collapsed"
        )
    loc_input = st.text_area(
        "Source Script or Video Details",
        placeholder="Paste your original video script, topic, or title to localize into the target language...",
        height=115,
        key="loc_source_input",
        label_visibility="collapsed"
    )
    st.caption(f"🌐 Headings & localized output in: {loc_target_lang}")

    lcb1, lcb2 = st.columns([1.8, 3.2])
    with lcb1:
        run_loc = st.button("🌐 Build Localization Pack", key="btn_loc", type="primary", use_container_width=True)
    with lcb2:
        loc_status_slot = st.empty()

    if run_loc:
        if not loc_input.strip() and not loc_link.strip():
            st.warning("⚠️ Please paste a script/topic or YouTube link first.")
        elif can_generate_report():
            loc_status_slot.markdown(f'<div class="loading-pill">{ui["generating"]}</div>', unsafe_allow_html=True)
            link_lang, link_title = language_from_link(loc_link)
            src_l = loc_source_lang if loc_source_lang != "Auto-Detect" else (link_lang or detect_language_from_text(loc_input) or "original language")
            st.session_state.loc_lang_used = loc_target_lang
            loc_prompt = f"""
You are a warm, encouraging human content localization advisor ("సలహాదారు" / advisor).
Write the ENTIRE response in **{loc_target_lang}** (adapting from {src_l}) for a **{audience_scope}** audience using natural spoken words (in Telugu, use 'సలహాదారు', never 'మెంటర్').
IMPORTANT: Write ALL section headings in **{loc_target_lang}** (not English headings unless target language is English). Keep headings short and clean.
Note: This is a text-only localization pack (no audio or video file is generated).

SOURCE CONTENT:
{loc_input.strip() if loc_input.strip() else "Not provided"}
{("REFERENCE VIDEO TITLE: " + link_title) if link_title else ""}

Follow this exact order:
First, write the complete **Voiceover Script** (natural spoken script adapted culturally for {loc_target_lang}) in full before any other section.
Then write:
- **Language & Culture Fit** (how idioms/examples were adapted naturally)
- **Titles & Thumbnail Text** (3 localized titles + 3-word thumbnail text)
- **Description & Tags** (short description + 15 tags/hashtags)
- **Usage Note** (remind to use only on own videos + voice/edit tip)
"""
            report_box = st.empty()
            full_text = ""
            try:
                for piece in generate_report_stream(loc_prompt):
                    if piece == STREAM_RESET:
                        full_text = ""
                        continue
                    full_text += piece
                    report_box.markdown(full_text)
                loc_status_slot.empty()
                report_box.empty()
                st.session_state.loc_report = full_text
                if not st.session_state.pro_unlocked:
                    increment_free_used(st.session_state.verified_email)
                log_usage_to_sheet(st.session_state.verified_email or "PRO", f"Localization-{loc_target_lang}", (loc_input.strip() or loc_link.strip())[:80])
                st.rerun()
            except Exception as e:
                loc_status_slot.empty()
                st.error(str(e))

    if st.session_state.loc_report:
        st.success(ui["done"])
        if st.session_state.loc_lang_used:
            st.caption(f"🌐 Language: {st.session_state.loc_lang_used}")
        st.download_button(
            ui["download"],
            data=st.session_state.loc_report,
            file_name="TrendSutra_Localization_Pack.txt",
            mime="text/plain",
            use_container_width=True
        )
        loc_key = re.sub(r"[^a-zA-Z0-9_-]", "_", (loc_input.strip() or loc_link.strip() or "loc")[:30])
        render_feedback_bar(f"loc_{loc_key}", f"Loc:{loc_target_lang}")
        st.markdown(st.session_state.loc_report)

elif st.session_state.active_tool_tab == "battle":
    st.markdown(f'<div class="tab-intro-box">{get_tab_description("battle", _ui_desc_lang)}</div>', unsafe_allow_html=True)
    bt1, bt2 = st.columns([2.5, 2.5])
    with bt1:
        battle_file = st.file_uploader(
            "Upload Thumbnail Image (JPG, PNG, WEBP)",
            type=["jpg", "jpeg", "png", "webp"],
            key="battle_uploader"
        )
    with bt2:
        battle_title_a = st.text_input(
            "Title Option A",
            placeholder="Title Option A (required for battle)...",
            key="battle_title_a",
            label_visibility="collapsed"
        )
        battle_title_b = st.text_input(
            "Title Option B (Optional)",
            placeholder="Optional Title Option B to compare side by side...",
            key="battle_title_b",
            label_visibility="collapsed"
        )
        battle_link = st.text_input(
            "Battle Ref Link",
            placeholder="🔗 Optional YouTube link...",
            key="battle_ref_link",
            label_visibility="collapsed"
        )
        if "Auto-Detect" in report_lang:
            _bl = resolve_target_language(report_lang, "", f"{battle_title_a} {battle_title_b}", st.session_state.yt_detected_lang, AUTO_FALLBACK_THUMB)
            st.caption(f"🌐 Auto: headings & report in {_bl}.")
        else:
            st.caption(f"🌐 Language: {report_lang}")
        run_battle = st.button("⚔️ Run 5-Second Scroll Battle", key="btn_battle", type="primary", use_container_width=True)
        battle_status_slot = st.empty()

    if battle_file is not None:
        st.image(battle_file, caption="Thumbnail in 5-Second Scroll Battle", width=340)

    if run_battle:
        if battle_file is None or not battle_title_a.strip():
            st.warning("⚠️ Please upload a thumbnail image and enter Title Option A.")
        elif can_generate_report():
            battle_status_slot.markdown(f'<div class="loading-pill">{ui["generating"]}</div>', unsafe_allow_html=True)
            link_lang, link_title = language_from_link(battle_link)
            target_l = resolve_target_language(
                report_lang, link_lang, f"{battle_title_a} {battle_title_b} {link_title}", st.session_state.yt_detected_lang, AUTO_FALLBACK_THUMB
            )
            st.session_state.battle_lang_used = target_l
            img_bytes = battle_file.getvalue()
            mime_type = battle_file.type or "image/png"
            image_part = types.Part.from_bytes(data=img_bytes, mime_type=mime_type)

            battle_prompt = f"""
You are a warm, encouraging human CTR & mobile feed advisor ("సలహాదారు" / advisor).
Write the ENTIRE response in **{target_l}** for a **{audience_scope}** audience using simple everyday spoken words (in Telugu, use 'సలహాదారు', never 'మెంటర్').
IMPORTANT: Write ALL section headings in **{target_l}** (not English headings unless target language is English). Keep headings short and clean.

Title Option A: {battle_title_a.strip()}
Title Option B: {battle_title_b.strip() if battle_title_b.strip() else "Not provided"}
{("REFERENCE VIDEO TITLE: " + link_title) if link_title else ""}

Follow this exact order:
First, write the complete **Scroll Verdict** (what happens in the first 5 seconds on a mobile feed and which title + thumbnail combo wins first) in full before any other section.
Then write:
- **Title vs Thumbnail Fit** (whether title and thumbnail repeat words or create curiosity together)
- **Click Friction Points** (what could make viewers scroll past)
- **Quick Pairing Fix** (one clean tweak to title or thumbnail text)
"""
            report_box = st.empty()
            full_text = ""
            try:
                for piece in generate_multimodal_stream([battle_prompt, image_part]):
                    if piece == STREAM_RESET:
                        full_text = ""
                        continue
                    full_text += piece
                    report_box.markdown(full_text)
                battle_status_slot.empty()
                report_box.empty()
                st.session_state.battle_report = full_text
                if not st.session_state.pro_unlocked:
                    increment_free_used(st.session_state.verified_email)
                log_usage_to_sheet(st.session_state.verified_email or "PRO", "Scroll-Battle", battle_title_a.strip()[:80])
                st.rerun()
            except Exception as e:
                battle_status_slot.empty()
                st.error(str(e))

    if st.session_state.battle_report:
        st.success(ui["done"])
        if st.session_state.battle_lang_used:
            st.caption(f"🌐 Language: {st.session_state.battle_lang_used}")
        st.download_button(
            ui["download"],
            data=st.session_state.battle_report,
            file_name="TrendSutra_5Sec_Scroll_Battle.txt",
            mime="text/plain",
            use_container_width=True
        )
        battle_key = re.sub(r"[^a-zA-Z0-9_-]", "_", (battle_title_a.strip() or "battle")[:30])
        render_feedback_bar(f"battle_{battle_key}", f"Battle:{battle_title_a.strip()[:40]}")
        st.markdown(st.session_state.battle_report)

elif st.session_state.active_tool_tab == "gap":
    st.markdown(f'<div class="tab-intro-box">{get_tab_description("gap", _ui_desc_lang)}</div>', unsafe_allow_html=True)
    gp1, gp2 = st.columns([2.4, 1.4])
    with gp1:
        gap_niche = st.text_input(
            "Niche or Channel Topic",
            placeholder="Enter your Niche / Channel Topic (e.g., Health tips, Tech reviews, Cooking)...",
            key="gap_niche_input",
            label_visibility="collapsed"
        )
    with gp2:
        gap_link = st.text_input(
            "Gap Ref Link",
            placeholder="🔗 Optional YouTube link...",
            key="gap_ref_link",
            label_visibility="collapsed"
        )
    if "Auto-Detect" in report_lang:
        _gl = resolve_target_language(report_lang, "", gap_niche, st.session_state.yt_detected_lang, "the same language as your niche text (English if unclear)")
        st.caption(f"🌐 Auto: headings & report in {_gl}.")
    else:
        st.caption(f"🌐 Language: {report_lang}")

    gpb1, gpb2 = st.columns([1.8, 3.2])
    with gpb1:
        run_gap = st.button("💡 Find 5 Content Gaps", key="btn_gap", type="primary", use_container_width=True)
    with gpb2:
        gap_status_slot = st.empty()

    if run_gap:
        if not gap_niche.strip() and not gap_link.strip():
            st.warning("⚠️ Please enter your niche/topic or a YouTube link first.")
        elif can_generate_report():
            gap_status_slot.markdown(f'<div class="loading-pill">{ui["generating"]}</div>', unsafe_allow_html=True)
            link_lang, link_title = language_from_link(gap_link)
            target_l = resolve_target_language(
                report_lang, link_lang, gap_niche, st.session_state.yt_detected_lang, AUTO_FALLBACK_TOPIC
            )
            st.session_state.gap_lang_used = target_l
            gap_prompt = f"""
You are a warm, encouraging human niche research & content gap advisor ("సలహాదారు" / advisor).
Write the ENTIRE response in **{target_l}** for a **{audience_scope}** audience using simple everyday spoken words (in Telugu, use 'సలహాదారు', never 'మెంటర్').
IMPORTANT: Write ALL section headings in **{target_l}** (not English headings unless target language is English). Keep headings short and clean.

NICHE / TOPIC: {gap_niche.strip() if gap_niche.strip() else "Not provided"}
{("REFERENCE VIDEO TITLE: " + link_title) if link_title else ""}

Follow this exact order:
First, write the complete **Top 5 Untapped Video Ideas** (5 high-demand questions/angles viewers search for where competition is weak, each with a clickable title and 5-second opening hook) in full before any other section.
Then write:
- **Audience Pain Points** (what viewers are frustrated about in existing videos)
- **Quick Proof & Angle** (how to stand out in the first 15 seconds)
- **Search Keywords** (10 high-intent search phrases)
"""
            report_box = st.empty()
            full_text = ""
            try:
                for piece in generate_report_stream(gap_prompt):
                    if piece == STREAM_RESET:
                        full_text = ""
                        continue
                    full_text += piece
                    report_box.markdown(full_text)
                gap_status_slot.empty()
                report_box.empty()
                st.session_state.gap_report = full_text
                if not st.session_state.pro_unlocked:
                    increment_free_used(st.session_state.verified_email)
                log_usage_to_sheet(st.session_state.verified_email or "PRO", "Content-Gap", (gap_niche.strip() or gap_link.strip())[:80])
                st.rerun()
            except Exception as e:
                gap_status_slot.empty()
                st.error(str(e))

    if st.session_state.gap_report:
        st.success(ui["done"])
        if st.session_state.gap_lang_used:
            st.caption(f"🌐 Language: {st.session_state.gap_lang_used}")
        st.download_button(
            ui["download"],
            data=st.session_state.gap_report,
            file_name="TrendSutra_Content_Gap_Ideas.txt",
            mime="text/plain",
            use_container_width=True
        )
        gap_key = re.sub(r"[^a-zA-Z0-9_-]", "_", (gap_niche.strip() or gap_link.strip() or "gap")[:30])
        render_feedback_bar(f"gap_{gap_key}", f"Gap:{(gap_niche.strip() or 'Niche')[:40]}")
        st.markdown(st.session_state.gap_report)
