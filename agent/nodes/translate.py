"""翻译节点 - 上下文感知的专业技术文档翻译"""

from agent.state import TranslationState
from agent.prompts.templates import (
    build_translate_messages,
    build_translate_chunk_messages,
)
from utils.llm_client import llm_client
from utils.file_utils import needs_translation


def translate_node(state: TranslationState) -> dict:
    """翻译节点入口

    结合项目上下文和术语表，将英文文档翻译为中文。

    Args:
        state: 全局共享状态

    Returns:
        更新后的状态字段（translated_content）
    """
    original_content = state["original_content"]
    content_chunks = state["content_chunks"]
    current_file = state.get("current_file", "")
    project_context = state["project_context"]
    terminology_glossary = state["terminology_glossary"]

    file_name = current_file.split("\\")[-1] if current_file else "未知"
    print(f"\n[Translate] 翻译文件: {file_name}")

    # 检查是否需要翻译
    if original_content.startswith("__EXTRACTION_ERROR__"):
        print(f"  [Translate] 文本提取失败，跳过翻译")
        return {"translated_content": original_content}

    if not needs_translation(original_content):
        print(f"  [Translate] 文本中英文占比过低，跳过翻译")
        return {"translated_content": original_content}

    # 分块翻译
    if len(content_chunks) <= 1:
        return _translate_single(original_content, project_context, terminology_glossary)
    else:
        return _translate_chunked(
            content_chunks, project_context, terminology_glossary
        )


def _translate_single(
    content: str,
    project_context: str,
    terminology_glossary: str,
) -> dict:
    """单块翻译（短文档）

    Args:
        content: 原文
        project_context: 项目上下文
        terminology_glossary: 术语对照表

    Returns:
        翻译结果
    """
    print(f"  [Translate] 单块翻译，字符数: {len(content)}")
    messages = build_translate_messages(content, project_context, terminology_glossary)
    translated = llm_client.chat(messages, temperature=0.2, max_tokens=4096)
    print(f"  [Translate] 翻译完成，译文长度: {len(translated)}")
    return {"translated_content": translated}


def _translate_chunked(
    chunks: list[str],
    project_context: str,
    terminology_glossary: str,
) -> dict:
    """分块翻译（长文档）

    Args:
        chunks: 文本块列表
        project_context: 项目上下文
        terminology_glossary: 术语对照表

    Returns:
        翻译结果（拼接所有块）
    """
    total = len(chunks)
    print(f"  [Translate] 分块翻译: 共 {total} 块")
    translated_chunks = []
    previous_context = ""

    for i, chunk in enumerate(chunks):
        chunk_num = i + 1
        print(f"  [Translate] 翻译第 {chunk_num}/{total} 块 ({len(chunk)} 字符)...")
        messages = build_translate_chunk_messages(
            content=chunk,
            project_context=project_context,
            terminology_glossary=terminology_glossary,
            chunk_num=chunk_num,
            total_chunks=total,
            previous_context=previous_context,
        )
        translated = llm_client.chat(messages, temperature=0.2, max_tokens=4096)
        translated_chunks.append(translated)
        # 保留当前块末尾作为下一块的上下文
        previous_context = translated[-200:] if len(translated) > 200 else translated

    full_translated = "\n\n".join(translated_chunks)
    print(f"  [Translate] 分块翻译完成，总译文长度: {len(full_translated)}")
    return {"translated_content": full_translated}
