import fitz  # pymupdf
from typing import List, Tuple


def extract_text_from_pdf(pdf_file) -> List[Tuple[int, str]]:
    """从 PDF 提取每页文本，返回 [(页码, 文本), ...]"""
    pdf_bytes = pdf_file.read()
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")

    pages = []
    for page_num in range(len(doc)):
        page = doc[page_num]
        text = page.get_text("text")
        text = _clean_text(text)
        if text:
            pages.append((page_num + 1, text))

    doc.close()
    return pages


def _clean_text(text: str) -> str:
    """清理 PDF 提取的文本"""
    lines = text.split("\n")
    cleaned = []
    for line in lines:
        line = line.strip()
        # 跳过页眉页脚（极短行）和纯数字页码
        if len(line) <= 2:
            continue
        cleaned.append(line)
    return "\n".join(cleaned).strip()


def chunk_text(text: str, max_chars: int = 3000) -> List[str]:
    """将长文本按段落切分，避免超过 API token 限制"""
    if len(text) <= max_chars:
        return [text]

    chunks = []
    paragraphs = text.split("\n\n")
    current_chunk = ""

    for para in paragraphs:
        if len(current_chunk) + len(para) + 2 <= max_chars:
            current_chunk += ("\n\n" if current_chunk else "") + para
        else:
            if current_chunk:
                chunks.append(current_chunk)
            # 单段落本身超长，强制按字符切分
            if len(para) > max_chars:
                for i in range(0, len(para), max_chars):
                    chunks.append(para[i:i + max_chars])
            else:
                current_chunk = para

    if current_chunk:
        chunks.append(current_chunk)

    return chunks
