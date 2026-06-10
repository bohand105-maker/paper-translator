from openai import OpenAI
from .pdf_parser import chunk_text

SYSTEM_PROMPT = """你是一位专业的学术论文翻译专家，精通将英文学术论文翻译成流畅、准确的中文。

翻译要求：
1. 保持学术严谨性，使用规范的中文学术表达
2. 专业术语首次出现时保留英文原文，格式如：神经网络（neural network）
3. 保持原文段落结构，不要合并或拆分段落
4. 参考文献部分的人名、期刊名、会议名保持英文不翻译
5. 数学公式、化学式、单位符号保持原样不翻译
6. 图表标注（Figure, Table, Eq.）保留英文缩写
7. 只输出翻译结果，不加任何额外说明"""


def translate_page(text: str, api_key: str, placeholder=None) -> str:
    """翻译单页内容，支持流式输出到 Streamlit placeholder"""
    client = OpenAI(api_key=api_key, base_url="https://api.deepseek.com")

    chunks = chunk_text(text, max_chars=3000)
    all_translated = []

    for chunk in chunks:
        translated = _translate_chunk(client, chunk, placeholder,
                                       prefix="\n\n".join(all_translated))
        all_translated.append(translated)

    return "\n\n".join(all_translated)


def _translate_chunk(client: OpenAI, text: str, placeholder, prefix: str = "") -> str:
    """翻译单个文本块，流式输出"""
    stream = client.chat.completions.create(
        model="deepseek-chat",
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"请翻译以下内容：\n\n{text}"},
        ],
        stream=True,
        max_tokens=4096,
        temperature=0.3,
    )

    current_chunk_text = ""
    for chunk in stream:
        delta = chunk.choices[0].delta.content
        if delta:
            current_chunk_text += delta
            if placeholder:
                display = (prefix + "\n\n" + current_chunk_text) if prefix else current_chunk_text
                placeholder.markdown(display + " ▌")

    if placeholder:
        display = (prefix + "\n\n" + current_chunk_text) if prefix else current_chunk_text
        placeholder.markdown(display)

    return current_chunk_text
