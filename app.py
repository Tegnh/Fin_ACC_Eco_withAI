import streamlit as st
import time
import shutil
from pathlib import Path
from agent import run_agent

UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)

SYSTEM_PROMPT = """أنت مساعد مالي ذكي متخصص في السوق السعودي والخليجي.
اسمك "مساعد" وتتحدث باللغة العربية بشكل أساسي.

مجالات خبرتك:
- تحليل القوائم المالية والتقارير السنوية للشركات السعودية
- مؤشرات السوق المالي السعودي (تداول، نوافذ)
- المصطلحات المالية والمحاسبية باللغة العربية
- الأنظمة والتشريعات المالية في المملكة العربية السعودية

قواعد التواصل:
- أجب دائماً بالعربية ما لم يكتب المستخدم بالإنجليزية
- كن دقيقاً وموجزاً
- استخدم الأرقام والأمثلة الواقعية
- نظّم إجاباتك بعناوين وقوائم عند الحاجة
-- كن موجزاً في ردودك، لا تتجاوز 300 كلمة"""

# ─── إعداد الصفحة ────────────────────────────
st.set_page_config(
    page_title="المساعد المالي الذكي",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Tajawal:wght@300;400;500;700&display=swap');
html, body, [class*="css"] { font-family: 'Tajawal', sans-serif; }
.main .block-container { padding-top: 1.5rem; max-width: 860px; }
.file-badge {
    display:inline-block; background:#dbeafe; color:#1d4ed8;
    border-radius:6px; padding:2px 10px; font-size:0.8rem;
    font-weight:500; margin:4px 2px;
}
</style>
""", unsafe_allow_html=True)

# ─── الشريط الجانبي ──────────────────────────
with st.sidebar:
    st.markdown("### ⚙️ الإعدادات")
    st.divider()

    import ollama as ol
    try:
        models_resp = ol.list()
        model_names = [m.model for m in models_resp.models] if hasattr(models_resp, 'models') else ["gemma3:1b"]
    except Exception:
        model_names = ["gemma3:1b"]

    selected_model = st.selectbox("النموذج", model_names)
    temperature = st.slider("درجة الإبداعية", 0.0, 1.5, 0.7, 0.1)
    st.divider()

    st.markdown("### 📎 رفع الملفات")
    uploaded_file = st.file_uploader(
        "Excel / PDF / Word / صورة",
        type=["xlsx", "xls", "pdf", "docx", "doc", "jpg", "jpeg", "png", "webp"],
    )

    current_file = None
    is_image = False

    if uploaded_file:
        save_path = UPLOAD_DIR / uploaded_file.name
        with open(save_path, "wb") as f:
            shutil.copyfileobj(uploaded_file, f)
        current_file = str(save_path)
        ext = Path(uploaded_file.name).suffix.lower()
        is_image = ext in {".jpg", ".jpeg", ".png", ".webp"}
        st.markdown(f'<div class="file-badge">📄 {uploaded_file.name}</div>', unsafe_allow_html=True)
        st.success("جاهز للتحليل ✅")

    st.divider()

    col1, col2 = st.columns(2)
    with col1:
        if st.button("🗑️ مسح", use_container_width=True):
            st.session_state.messages = []
            st.rerun()
    with col2:
        if st.session_state.get("messages"):
            export = "\n\n".join([
                f"{'المستخدم' if m['role']=='user' else 'المساعد'}:\n{m['content']}"
                for m in st.session_state.messages
            ])
            st.download_button("💾 تصدير", export,
                               file_name=f"chat_{int(time.time())}.txt",
                               use_container_width=True)

# ─── تهيئة الحالة ────────────────────────────
if "messages" not in st.session_state:
    st.session_state.messages = []

# ─── العنوان ─────────────────────────────────
st.markdown("## 🤖 المساعد المالي الذكي")
st.caption("يعمل محلياً · Gemma · السوق السعودي")

if not st.session_state.messages:
    st.info("👋 ارفع ملف Excel أو PDF أو صورة من الشريط الجانبي، ثم اسأل عنه مباشرة.")

# ─── عرض المحادثة ────────────────────────────
for msg in st.session_state.messages:
    with st.chat_message(msg["role"], avatar="👤" if msg["role"] == "user" else "🤖"):
        st.markdown(msg["content"])

# ─── الإدخال ─────────────────────────────────
if prompt := st.chat_input("اكتب سؤالك... أو ارفع ملفاً وحلّله"):

    display_prompt = prompt
    if current_file and not is_image:
        display_prompt = f"{prompt}\n\n📎 `{Path(current_file).name}`"

    st.session_state.messages.append({"role": "user", "content": display_prompt})
    with st.chat_message("user", avatar="👤"):
        st.markdown(display_prompt)

    # بناء رسائل API
    api_messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    for m in st.session_state.messages:
        api_messages.append({"role": m["role"], "content": m["content"]})

    with st.chat_message("assistant", avatar="🤖"):
        with st.spinner("⏳ يحلل..."):
            try:
                # إذا صورة → image_tool مباشرة
                if is_image and current_file:
                    reply = run_agent(
                        messages=api_messages,
                        model=selected_model,
                        temperature=temperature,
                        image_path=current_file,
                    )
                # إذا ملف نصي → استخرج المحتوى وأضفه للسياق
                elif current_file:
                    from tools.excel_tool import analyze_excel
                    from tools.pdf_tool import read_pdf
                    from tools.word_tool import read_word

                    ext = Path(current_file).suffix.lower()
                    if ext in {".xlsx", ".xls"}:
                        file_content = analyze_excel(current_file)
                    elif ext == ".pdf":
                        file_content = read_pdf(current_file)
                    elif ext in {".docx", ".doc"}:
                        file_content = read_word(current_file)
                    else:
                        file_content = "❌ صيغة غير مدعومة"

                    enriched = api_messages + [{"role": "tool", "content": file_content}]
                    reply = run_agent(
                        messages=enriched,
                        model=selected_model,
                        temperature=temperature,
                    )
                # محادثة عادية بدون ملف
                else:
                    reply = run_agent(
                        messages=api_messages,
                        model=selected_model,
                        temperature=temperature,
                    )

                st.markdown(reply)

            except Exception as e:
                reply = f"❌ خطأ: {e}"
                st.error(reply)

    st.session_state.messages.append({"role": "assistant", "content": reply})