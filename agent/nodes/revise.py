"""修订节点 - 基于反思反馈迭代改进翻译"""

from agent.state import TranslationState
from agent.prompts.templates import build_revise_messages
from utils.llm_client import llm_client


def revise_node(state: TranslationState) -> dict:
    """修订节点入口

    基于反思审查的反馈，对译文进行针对性修订。

    Args:
        state: 全局共享状态

    Returns:
        更新后的状态字段（translated_content, revision_round）
    """
    original_content = state["original_content"]
    translated_content = state["translated_content"]
    reflection = state["reflection"]
    project_context = state["project_context"]
    terminology_glossary = state["terminology_glossary"]
    revision_round = state["revision_round"] + 1
    max_revisions = state["max_revisions"]
    current_file = state.get("current_file", "")
    file_name = current_file.split("\\")[-1] if current_file else "未知"

    print(f"\n[Revise] 修订翻译 (第 {revision_round}/{max_revisions} 轮): {file_name}")

    # 构建修订消息
    messages = build_revise_messages(
        original_content=original_content,
        translated_content=translated_content,
        reflection=reflection,
        project_context=project_context,
        terminology_glossary=terminology_glossary,
    )

    try:
        revised = llm_client.chat(messages, temperature=0.2, max_tokens=4096)
        print(f"  [Revise] 修订完成，新译文长度: {len(revised)}")
        return {
            "translated_content": revised,
            "revision_round": revision_round,
        }
    except Exception as e:
        print(f"  [Revise] 修订失败: {e}，保留原译文")
        return {
            "revision_round": revision_round,
        }
