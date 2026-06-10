import streamlit as st
import os
from pathlib import Path
from dotenv import load_dotenv

from utils.pdf_parser import extract_text_from_pdf
from utils.translator import translate_page

load_dotenv()

st.set_page_config(
    page_title="论文翻译工具",
    page_icon="📄",
    layout="wide",
    initial_sidebar_state="expanded",
)


def build_download_text(results, mode):
    lines = []
    for page_num, original, translated in results:
        lines.append(f"## 第 {page_num} 页\n")
        if mode == "双语对照":
            lines.append("**【原文】**\n\n" + original + "\n\n**【译文】**\n\n")
        lines.append(translated)
        lines.append("\n\n---\n")
    return "\n".join(lines)


# ── 侧边栏 ────────────────────────────────────────────────────────────────
with st.sidebar:
    st.title("⚙️ 设置")

    api_key = st.text_input(
        "DeepSeek API Key",
        type="password",
        value=os.getenv("DEEPSEEK_API_KEY", ""),
        placeholder="sk-...",
        help="从 platform.deepseek.com 免费注册获取",
    )

    translation_mode = st.radio("翻译模式", ["仅中文", "双语对照"], index=0)

    start_page = st.number_input(
        "起始页（跳过封面/目录）", min_value=1, value=1, step=1
    )

    st.divider()
    st.markdown(
        "📖 [获取 DeepSeek API Key](https://platform.deepseek.com)\n\n"
        "💰 约 ¥0.14 / 百万 token\n\n"
        "📄 20 页论文 ≈ ¥0.05"
    )


# ── 主界面 ────────────────────────────────────────────────────────────────
st.title("📄 学术论文翻译工具")
st.caption("上传英文 PDF，使用 DeepSeek AI 翻译成专业中文")

if "results" not in st.session_state:
    st.session_state.results = []
if "translated_file" not in st.session_state:
    st.session_state.translated_file = None

uploaded_file = st.file_uploader("上传 PDF 文件", type="pdf")

col1, col2 = st.columns([1, 4])
translate_btn = col1.button(
    "🚀 开始翻译",
    type="primary",
    disabled=not uploaded_file,
)


# ── 翻译逻辑 ──────────────────────────────────────────────────────────────
if translate_btn and uploaded_file:
    if not api_key:
        st.error("请先在左侧栏填写 DeepSeek API Key")
        st.stop()

    if st.session_state.translated_file != uploaded_file.name:
        st.session_state.results = []
        st.session_state.translated_file = uploaded_file.name

    with st.spinner("正在解析 PDF..."):
        try:
            pages = extract_text_from_pdf(uploaded_file)
        except Exception as e:
            st.error(f"PDF 解析失败：{e}")
            st.stop()

    if not pages:
        st.error("未能提取文字，请确认是文字版 PDF（非扫描图片版）")
        st.stop()

    pages = [(p, t) for p, t in pages if p >= start_page]
    st.success(f"解析完成，共 {len(pages)} 页待翻译")

    progress = st.progress(0, text="准备翻译...")
    results = []

    for i, (page_num, original_text) in enumerate(pages):
        progress.progress(i / len(pages), text=f"翻译第 {page_num} 页…（{i+1}/{len(pages)}）")

        with st.expander(f"第 {page_num} 页", expanded=True):
            if translation_mode == "双语对照":
                c_orig, c_trans = st.columns(2)
                with c_orig:
                    st.caption("原文")
                    st.text(original_text[:1500] + ("…" if len(original_text) > 1500 else ""))
                with c_trans:
                    st.caption("中文翻译")
                    placeholder = st.empty()
            else:
                placeholder = st.empty()

            try:
                translated = translate_page(original_text, api_key, placeholder)
            except Exception as e:
                translated = f"[翻译失败：{e}]"
                placeholder.error(translated)

        results.append((page_num, original_text, translated))

    progress.progress(1.0, text="✅ 翻译完成！")
    st.session_state.results = results
    st.balloons()


# ── 下载 + 展示历史结果 ───────────────────────────────────────────────────
if st.session_state.results:
    fname = Path(st.session_state.translated_file or "paper").stem
    st.download_button(
        label="⬇️ 下载翻译结果（Markdown）",
        data=build_download_text(st.session_state.results, translation_mode),
        file_name=f"{fname}_中文.md",
        mime="text/markdown",
    )

    if not translate_btn:
        st.info("上次翻译结果（重新点击「开始翻译」可重新翻译）")
        for page_num, original, translated in st.session_state.results:
            with st.expander(f"第 {page_num} 页"):
                if translation_mode == "双语对照":
                    c1, c2 = st.columns(2)
                    c1.caption("原文")
                    c1.text(original[:1500])
                    c2.caption("中文翻译")
                    c2.markdown(translated)
                else:
                    st.markdown(translated)
