"""文本提取节点 - 多格式文档解析（.doc/.docx/.md/.pdf）"""

import os
from agent.state import TranslationState
from utils.config import config
from utils.file_utils import needs_translation


def extract_text_node(state: TranslationState) -> dict:
    """文本提取节点入口

    从当前文件中提取文本内容。

    Args:
        state: 全局共享状态

    Returns:
        更新后的状态字段（original_content）
    """
    plan = state["plan"]
    idx = state["current_file_index"]
    file_info = plan[idx]
    file_path = file_info["file_path"]
    file_type = file_info["file_type"]

    print(f"\n[ExtractText] 提取文本: {file_info['rel_path']}")

    try:
        content = _extract_by_type(file_path, file_type)

        if not content or not content.strip():
            print(f"  [ExtractText] 文件内容为空，跳过: {file_path}")
            return {
                "original_content": "",
                "current_file": file_path,
            }

        print(f"  [ExtractText] 提取完成，共 {len(content)} 字符")

        # 分块处理（用于大文件）
        chunks = _chunk_content(content)

        return {
            "original_content": content,
            "current_file": file_path,
            "content_chunks": chunks,
            "current_chunk_index": 0,
        }
    except Exception as e:
        print(f"  [ExtractText] 提取失败: {e}")
        return {
            "original_content": f"__EXTRACTION_ERROR__: {str(e)}",
            "current_file": file_path,
            "content_chunks": [],
            "current_chunk_index": 0,
        }


def _extract_by_type(file_path: str, file_type: str) -> str:
    """根据文件类型调用对应的解析器

    Args:
        file_path: 文件路径
        file_type: 文件类型

    Returns:
        提取的文本内容
    """
    if file_type == ".md":
        return _extract_markdown(file_path)
    elif file_type in (".doc", ".docx"):
        return _extract_docx(file_path)
    elif file_type == ".pdf":
        return _extract_pdf(file_path)
    else:
        raise ValueError(f"不支持的文件类型: {file_type}")


def _extract_markdown(file_path: str) -> str:
    """提取 Markdown 文件文本"""
    with open(file_path, "r", encoding="utf-8") as f:
        return f.read()


def _extract_docx(file_path: str) -> str:
    """提取 Word 文档文本"""
    from docx import Document
    doc = Document(file_path)
    paragraphs = []
    for para in doc.paragraphs:
        if para.text.strip():
            paragraphs.append(para.text)
    # 也提取表格中的文本
    for table in doc.tables:
        for row in table.rows:
            row_text = []
            for cell in row.cells:
                if cell.text.strip():
                    row_text.append(cell.text.strip())
            if row_text:
                paragraphs.append(" | ".join(row_text))
    return "\n\n".join(paragraphs)


def _extract_pdf(file_path: str) -> str:
    """提取 PDF 文档文本"""
    import fitz  # PyMuPDF
    doc = fitz.open(file_path)
    pages_text = []
    for page_num in range(len(doc)):
        page = doc[page_num]
        text = page.get_text()
        if text.strip():
            pages_text.append(text)
    doc.close()
    return "\n\n".join(pages_text)


def _chunk_content(content: str) -> list[str]:
    """将长文本分块（保留上下文重叠）

    Args:
        content: 完整文本

    Returns:
        文本块列表
    """
    chunk_size = config.CHUNK_SIZE
    chunk_overlap = config.CHUNK_OVERLAP

    if len(content) <= chunk_size:
        return [content]

    chunks = []
    start = 0
    while start < len(content):
        end = min(start + chunk_size, len(content))
        chunk = content[start:end]
        chunks.append(chunk)
        if end >= len(content):
            break
        start = end - chunk_overlap
    return chunks
