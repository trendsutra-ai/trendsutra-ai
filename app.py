import streamlit as st
import google.generativeai as genai
import requests
import re
from PIL import Image

# --- 1. PAGE CONFIGURATION ---
st.set_page_config(
    page_title="TrendSutra AI - Global Creator Growth & Viral Studio",
    page_icon="🚀",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# --- 2. CUSTOM CSS (4-SIDED GREEN BORDER & CLEAN UI) ---
st.markdown("""
    <style>
    /* 4-Sided Green Border Header */
    .main-header-box {
        border: 2px solid #10b981;
        border-radius: 12px;
        padding: 22px;
        margin-bottom: 24px;
        background: linear-gradient(135deg, rgba(16, 185, 129, 0.08) 0%, rgba(5, 150, 105, 0.02) 100%);
        text-align: center;
        box-shadow: 0 4px 12px rgba(16, 185, 129, 0.1);
    }
    .main-header-title {
        font-size: 2.2rem;
        font-weight: 800;
        color: #10b981;
        margin: 0;
        padding-bottom: 6px;
    }
    .main-header-subtitle {
        font-size: 1.05rem;
        opacity: 0.9;
        margin: 0;
    }
    /* Button Styling */
    .stButton>button {
        border-radius: 8px;
        font-weight: 600;
        border: 1px solid #10b981;
    }
    </style>
""", unsafe_allow_html=True)

# --- 3. HEADER DISPLAY ---
st.markdown("""
    <div class="main-header-box">
        <div class="main-header-title">🚀 TrendSutra AI</div>
        <div class="main-header-subtitle">Global Link-to-Growth Analyzer • Viral Script Generator • AI Thumbnail Scorer</div>
    </div>
""", unsafe_allow_html=True)

# --- 4. API KEYS & GEMINI AUTO-ROTATION SETUP ---
def get_gemini_keys():
    keys = []
    if "GEMINI_API_KEY" in st.secrets:
        keys.append(st.secrets["GEMINI_API_KEY"])
    if "GEMINI_API_KEY_2" in st.secrets:
        keys.append(st.secrets["GEMINI_API_KEY_2"])
    return keys

YOUTUBE_API_KEY = st.secrets.get("YOUTUBE_API_KEY", "")
RAPIDAPI_KEY = st.secrets.get("RAPIDAPI_API_KEY", "")

def call_gemini_with_rotation(prompt, image=None):
    keys = get_gemini_keys()
    if not keys:
        return "❌ Error: Gemini API Key is missing in Streamlit Secrets!"
    
    last_error = ""
    for api_key in keys:
        try:
            genai.configure(api_key=api_key)
            model = genai.GenerativeModel("gemini-2.5-flash")
            if image:
                response = model.generate_content([prompt, image])
            else:
                response = model.generate_content(prompt)
            return response.text
        except Exception as e:
            last_error = str(e)
            continue
    return f"⚠️ All API keys reached rate limits or failed. Last error: {last_error}"

# --- 5. HELPER FUNCTIONS FOR VIDEO DATA ---
def extract_youtube_id(url):
    patterns = [
        r"(?:v=|\/)([0-9A-Za-z_-]{11}).*",
        r"(?:youtu\.be\/)([0-9A-Za-z_-]{11})",
        r"(?:shorts\/)([0-9A-Za-z_-]{11})"
    ]
    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            return match.group(1)
    return None

def get_youtube_data(video_id):
    if not YOUTUBE_API_KEY:
        return None, "YouTube API Key missing in Secrets."
    try:
        vid_url = f"https://www.googleapis.com/youtube/v3/videos?part=snippet,statistics&id={video_id}&key={YOUTUBE_API_KEY}"
        vid_res = requests.get(vid_url, timeout=15).json()
        items = vid_res.get("items", [])
        if not items:
            return None, "Video not found or private."
        
        first_item = items[0]
        snippet = first_item.get("snippet", {})
        stats = first_item.get("statistics", {})
        
        # Fetch Top Comments
        comm_url = f"https://www.googleapis.com/youtube/v3/commentThreads?part=snippet&videoId={video_id}&maxResults=25&order=relevance&key={YOUTUBE_API_KEY}"
        comm_res = requests.get(comm_url, timeout=15).json()
        comments = []
        for item in comm_res.get("items", []):
            text = item.get("snippet", {}).get("topLevelComment", {}).get("snippet", {}).get("textDisplay", "")
            if text:
                comments.append(text)
            
        data = {
            "title": snippet.get("title", ""),
            "description": snippet.get("description", "")[:1000],
            "channel": snippet.get("channelTitle", ""),
            "views": stats.get("viewCount", "N/A"),
            "likes": stats.get("likeCount", "N/A"),
            "comments_sample": "\n".join(comments[:20])
        }
        return data, None
    except Exception as e:
        return None, str(e)

def get_rapidapi_social_data(platform, url):
    if not RAPIDAPI_KEY:
        return None, "RapidAPI Key missing in Secrets."
    try:
        if platform == "Instagram":
            api_url = "https://instagram-scraper-stable-api.p.rapidapi.com/get_media_data.php"
            headers = {
                "x-rapidapi-key": RAPIDAPI_KEY,
                "x-rapidapi-host": "instagram-scraper-stable-api.p.rapidapi.com"
            }
            params = {"reel_post_code_or_url": url}
            res = requests.get(api_url, headers=headers, params=params, timeout=15).json()
            return str(res)[:3500], None
            
        elif platform == "TikTok":
            api_url = "https://tiktok-scraper7.p.rapidapi.com/"
            headers = {
                "x-rapidapi-key": RAPIDAPI_KEY,
                "x-rapidapi-host": "tiktok-scraper7.p.rapidapi.com"
            }
            params = {"url": url, "hd": "0"}
            res = requests.get(api_url, headers=headers, params=params, timeout=15).json()
            return str(res)[:3500], None
    except Exception as e:
        return None, str(e)

# --- 6. GLOBAL LANGUAGE SELECTOR ---
col_lang, col_space = st.columns([1, 2])
with col_lang:
    output_language = st.selectbox(
        "🌐 Select Report & Output Language:",
        [
            "Auto-Detect (Match Video/Input Language)",
            "English",
            "Telugu (తెలుగు)",
            "Hindi (हिन्दी)",
            "Tamil (தமிழ்)",
            "Spanish (Español)",
            "Arabic (العربية)"
        ]
    )

st.divider()

# --- 7. MAIN NAVIGATION TABS (ORIGINAL 3 + 2 NEW FEATURES) ---
tab_yt, tab_ig, tab_tt, tab_script, tab_thumb = st.tabs([
    "📺 YouTube A-Z Analyzer",
    "📸 Instagram Reels Analyzer",
    "🎵 TikTok Viral Analyzer",
    "✍️ Viral Script Generator",
    "🖼️ AI Thumbnail Checker"
])

# ==========================================
# TAB 1: YOUTUBE ANALYZER
# ==========================================
with tab_yt:
    st.subheader("📺 YouTube Video & Shorts Link-to-Growth Analyzer")
    yt_url = st.text_input("Paste YouTube Video or Shorts URL:", placeholder="https://www.youtube.com/watch?v=...")
    
    if st.button("🚀 Analyze YouTube Video", key="btn_yt"):
        if not yt_url.strip():
            st.warning("Please enter a valid YouTube URL.")
        else:
            vid_id = extract_youtube_id(yt_url)
            if not vid_id:
                st.error("Invalid YouTube link. Please check the URL.")
            else:
                with st.spinner("Fetching video details, audience comments & generating A-to-Z growth report..."):
                    yt_data, err = get_youtube_data(vid_id)
                    if err:
                        st.error(f"Error fetching YouTube data: {err}")
                    else:
                        lang_instruction = (
                            "Detect the language of the video title/comments and write the entire report in that exact language."
                            if "Auto-Detect" in output_language
                            else f"Write the entire report strictly in {output_language}."
                        )
                        prompt = f"""
                        You are an expert YouTube Growth Strategist. Analyze this video data and provide a comprehensive, human-like A-to-Z Growth Report.
                        {lang_instruction}

                        Video Title: {yt_data['title']}
                        Channel: {yt_data['channel']}
                        Views: {yt_data['views']} | Likes: {yt_data['likes']}
                        Description: {yt_data['description']}
                        Audience Comments:
                        {yt_data['comments_sample']}

                        Provide the report in these clear sections:
                        1. 🎯 **Why This Video Worked (Hook & Retention Breakdown)**
                        2. 💬 **Audience Pain Points & Desires (From Comments)**
                        3. 💡 **5 Next Viral Video Ideas (With Click-Worthy Titles)**
                        4. 💰 **Monetization & Digital Product Opportunities**
                        5. 🔍 **SEO Keywords & Hashtags to Copy**
                        """
                        report = call_gemini_with_rotation(prompt)
                        st.markdown(report)

# ==========================================
# TAB 2: INSTAGRAM REELS ANALYZER
# ==========================================
with tab_ig:
    st.subheader("📸 Instagram Reels Link-to-Growth Analyzer")
    ig_url = st.text_input("Paste Instagram Reel URL:", placeholder="https://www.instagram.com/reel/...")
    
    if st.button("🚀 Analyze Instagram Reel", key="btn_ig"):
        if not ig_url.strip():
            st.warning("Please enter an Instagram Reel link.")
        else:
            with st.spinner("Extracting Reel insights & building growth strategy..."):
                raw_data, err = get_rapidapi_social_data("Instagram", ig_url)
                lang_instruction = (
                    "Detect the language of the Reel caption/data and write the entire report in that exact language."
                    if "Auto-Detect" in output_language
                    else f"Write the entire report strictly in {output_language}."
                )
                context_data = raw_data if not err else f"URL provided: {ig_url} (API fallback mode)"
                prompt = f"""
                You are an Instagram Viral Growth Expert. Analyze this Instagram Reel data and create an A-to-Z Growth Report.
                {lang_instruction}

                Reel Data:
                {context_data}

                Provide the report in these sections:
                1. 🪝 **Hook & Visual Pacing Analysis**
                2. 🧠 **Audience Psychology & Engagement Triggers**
                3. 🎬 **5 Follow-Up Reel Ideas (With Opening Hooks)**
                4. ✍️ **High-Converting Caption & CTA Formula**
                5. #️⃣ **Targeted Hashtag Strategy**
                """
                report = call_gemini_with_rotation(prompt)
                st.markdown(report)

# ==========================================
# TAB 3: TIKTOK ANALYZER
# ==========================================
with tab_tt:
    st.subheader("🎵 TikTok Video Link-to-Growth Analyzer")
    tt_url = st.text_input("Paste TikTok Video URL:", placeholder="https://www.tiktok.com/@user/video/...")
    
    if st.button("🚀 Analyze TikTok Video", key="btn_tt"):
        if not tt_url.strip():
            st.warning("Please enter a TikTok video link.")
        else:
            with st.spinner("Analyzing TikTok trends, engagement & generating report..."):
                raw_data, err = get_rapidapi_social_data("TikTok", tt_url)
                lang_instruction = (
                    "Detect the language of the TikTok video data and write the entire report in that exact language."
                    if "Auto-Detect" in output_language
                    else f"Write the entire report strictly in {output_language}."
                )
                context_data = raw_data if not err else f"URL provided: {tt_url} (API fallback mode)"
                prompt = f"""
                You are a TikTok Virality Specialist. Analyze this TikTok video data and generate an A-to-Z Growth Report.
                {lang_instruction}

                TikTok Data:
                {context_data}

                Provide the report in these sections:
                1. ⚡ **First 3-Second Scroll-Stopper Breakdown**
                2. 📈 **Trend & Algorithm Signals**
                3. 🎯 **5 Next Viral TikTok Concepts**
                4. 🗣️ **Comment-Bait & Community Engagement Strategy**
                5. 🏷️ **SEO Caption & Hashtags**
                """
                report = call_gemini_with_rotation(prompt)
                st.markdown(report)

# ==========================================
# TAB 4: VIRAL SCRIPT GENERATOR
# ==========================================
with tab_script:
    st.subheader("✍️ AI Viral Script Generator")
    st.caption("Generate high-retention scripts tailored for YouTube Shorts, Reels, TikTok, or Long-Form Videos.")
    
    col1, col2 = st.columns(2)
    with col1:
        script_topic = st.text_input("Video Topic or Idea:", placeholder="e.g., 3 Free AI Tools That Save 5 Hours a Week")
        script_platform = st.selectbox("Target Platform:", ["YouTube Shorts / Reels / TikTok (60 Sec)", "YouTube Long-Form Video (5-8 Mins)", "Instagram Carousel / Storytelling"])
    with col2:
        script_tone = st.selectbox("Script Tone:", ["Energetic & Fast-Paced", "Educational & Clear", "Storytelling & Emotional", "Curiosity & Mystery"])
        target_audience = st.text_input("Target Audience (Optional):", placeholder="e.g., Students, Content Creators, Small Business Owners")

    if st.button("✨ Generate Viral Script", key="btn_script"):
        if not script_topic.strip():
            st.warning("Please enter a video topic first!")
        else:
            with st.spinner("Writing a high-retention viral script..."):
                lang_instruction = (
                    "Write the script in the same language as the Video Topic entered above."
                    if "Auto-Detect" in output_language
                    else f"Write the entire script strictly in {output_language}."
                )
                script_prompt = f"""
                You are a top-tier viral scriptwriter. Write a complete, ready-to-record video script.
                {lang_instruction}

                Topic: {script_topic}
                Platform & Format: {script_platform}
                Tone: {script_tone}
                Target Audience: {target_audience if target_audience else "General Audience"}

                Structure the output clearly:
                1. 🔥 **3 Scroll-Stopping Hook Options (0-3 Seconds)**
                2. 🎬 **Full Scene-by-Scene Script (Include [Visual/B-Roll Cues] + Spoken Dialogue)**
                3. 🔁 **Retention Re-Hook (Mid-video pattern interrupt)**
                4. 📣 **Strong Call-To-Action (CTA) Ending**
                5. 🏷️ **Suggested Title & Caption**
                """
                script_result = call_gemini_with_rotation(script_prompt)
                st.markdown(script_result)

# ==========================================
# TAB 5: AI THUMBNAIL CHECKER & SCORER
# ==========================================
with tab_thumb:
    st.subheader("🖼️ AI Thumbnail Checker & CTR Scorer")
    st.caption("Upload your thumbnail image to get an instant CTR score, mobile readability check, and improvement tips.")
    
    uploaded_thumb = st.file_uploader("Upload Thumbnail Image (JPG, PNG, WEBP):", type=["jpg", "jpeg", "png", "webp"])
    thumb_title = st.text_input("Video Title (Optional - helps check Title + Thumbnail synergy):", placeholder="e.g., I Tested 100 AI Tools So You Don't Have To")
    
    if uploaded_thumb is not None:
        img = Image.open(uploaded_thumb)
        st.image(img, caption="Uploaded Thumbnail Preview", width=450)
        
        if st.button("🔍 Score & Analyze Thumbnail", key="btn_thumb"):
            with st.spinner("Scanning visual contrast, facial emotion, text readability & CTR potential..."):
                lang_instruction = (
                    "Write the feedback in English (or match the language of the Video Title if provided)."
                    if "Auto-Detect" in output_language
                    else f"Write the entire evaluation strictly in {output_language}."
                )
                thumb_prompt = f"""
                You are a YouTube Thumbnail & CTR Optimization Expert (like MrBeast's thumbnail team). Analyze this thumbnail image critically and constructively.
                {lang_instruction}
                Video Title Context: {thumb_title if thumb_title else "Not provided"}

                Provide a detailed evaluation:
                1. 🏆 **Overall CTR Score: [X / 100]**
                2. 📱 **Mobile Screen Readability Check** (Is the text/subject clear on a small phone screen?)
                3. 🎨 **Color Contrast & Visual Hierarchy** (What does the eye look at first?)
                4. 😊 **Curiosity Gap & Emotional Pull** (Does it make people want to click?)
                5. 🛠️ **3 Actionable Fixes to Boost Clicks Immediately**
                """
                thumb_report = call_gemini_with_rotation(thumb_prompt, image=img)
                st.markdown(thumb_report)

# --- FOOTER ---
st.markdown("---")
st.caption("Powered by TrendSutra AI • Built for Global Creators")
