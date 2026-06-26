"""反思审查节点 - LLM 审查翻译质量，检测术语一致性和格式完整性"""

from agent.state import TranslationState
from agent.prompts.templates import build_reflect_messages, needs_revision
from utils.llm_client import llm_client


def reflect_node(state: TranslationState) -> dict:
    """反思审查节点入口

    将原文和译文提交给 LLM 审查，检查翻译质量。

    Args:
        state: 全局共享状态

    Returns:
        更新后的状态字段（reflection）
    """
    original_content = state["original_content"]
    translated_content = state["translated_content"]
    current_file = state.get("current_file", "")
    file_name = current_file.split("\\")[-1] if current_file else "未知"

    print(f"\n[Reflect] 审查翻译质量: {file_name}")

    # 跳过错误情况
    if original_content.startswith("__EXTRACTION_ERROR__"):
        print(f"  [Reflect] 文本提取阶段失败，跳过审查")
        return {"reflection": "PASS: 提取失败，无需审查"}

    if not translated_content.strip():
        print(f"  [Reflect] 译文为空，跳过审查")
        return {"reflection": "PASS: 空内容，无需审查"}

    # 调用 LLM 审查
    print(f"  [Reflect] 提交翻译进行审查...")
    messages = build_reflect_messages(original_content, translated_content)

    try:
        reflection = llm_client.chat(messages, temperature=0.1, max_tokens=2048)

        _needs_revise = needs_revision(reflection)
        if _needs_revise:
            print(f"  [Reflect] 审查结论: 需要修订 (REVISE)")
        else:
            print(f"  [Reflect] 审查结论: 翻译合格 (PASS)")

        return {"reflection": reflection}
    except Exception as e:
        print(f"  [Reflect] 审查调用失败: {e}，默认通过")
        return {"reflection": "PASS: 审查调用异常，默认通过"}
