"""LangGraph 图编排模块 - 核心状态图定义和条件路由"""

import os
from typing import TypedDict

from langgraph.graph import StateGraph, END
from agent.state import TranslationState
from agent.prompts.templates import needs_revision

# 导入所有节点函数
from agent.nodes.analyze import analyze_project_node
from agent.nodes.plan import plan_node
from agent.nodes.extract import extract_text_node
from agent.nodes.translate import translate_node
from agent.nodes.reflect import reflect_node
from agent.nodes.revise import revise_node
from agent.nodes.output import output_node
from agent.nodes.finalize import finalize_node


# =============================================================================
# 条件路由函数
# =============================================================================

def _should_continue_plan(state: TranslationState) -> str:
    """CheckPlan 后的条件路由

    判断是否还有待处理的文件，决定进入提取循环还是收尾。

    Args:
        state: 全局状态

    Returns:
        "extract" 或 "finalize"
    """
    plan = state["plan"]
    idx = state["current_file_index"]

    if not plan:
        return "finalize"

    if idx < len(plan):
        return "extract"
    return "finalize"


def _should_revise(state: TranslationState) -> str:
    """Reflect 后的条件路由

    判断是否需要修订以及是否还有修订轮次。

    Args:
        state: 全局状态

    Returns:
        "revise" 或 "output"
    """
    reflection = state["reflection"]
    revision_round = state["revision_round"]
    max_revisions = state["max_revisions"]

    # 跳过错误情况
    original = state.get("original_content", "")
    if original.startswith("__EXTRACTION_ERROR__"):
        return "output"

    if needs_revision(reflection) and revision_round < max_revisions:
        return "revise"
    return "output"


def _after_output(state: TranslationState) -> str:
    """Output 后的条件路由

    将 current_file_index 递增，判断是否还有下一个文件。

    Args:
        state: 全局状态

    Returns:
        "check_plan" 或 "finalize"
    """
    plan = state["plan"]
    idx = state["current_file_index"]

    # 递增索引（在节点中已经递增，这里做边界检查）
    next_idx = idx + 1

    if next_idx < len(plan):
        return "check_plan"
    return "finalize"


def _increment_index(state: TranslationState) -> dict:
    """递增当前文件索引的辅助节点

    在 output 完成后递增 current_file_index 以推进到下一个文件。

    Args:
        state: 全局状态

    Returns:
        更新后的 current_file_index
    """
    idx = state["current_file_index"]
    return {"current_file_index": idx + 1, "revision_round": 0}


# =============================================================================
# 图构建函数
# =============================================================================

def create_translation_graph() -> StateGraph:
    """创建并编译 LangGraph 翻译状态图

    组装所有节点、定义流程边和条件路由，编译成可执行的状态图。

    图结构:
        START -> analyze_project -> plan -> check_plan
            -> extract -> translate -> reflect
                -> [revise -> reflect] (Reflexion 循环)
                -> output -> increment_index -> check_plan
            -> finalize -> END

    Returns:
        编译后的 StateGraph 实例
    """
    # 使用新的 StateGraph API: 传入 schema 作为位置参数
    workflow = StateGraph(TranslationState)

    # ---- 注册节点 ----
    workflow.add_node("analyze_project", analyze_project_node)
    workflow.add_node("plan", plan_node)
    workflow.add_node("extract", extract_text_node)
    workflow.add_node("translate", translate_node)
    workflow.add_node("reflect", reflect_node)
    workflow.add_node("revise", revise_node)
    workflow.add_node("output", output_node)
    workflow.add_node("increment_index", _increment_index)
    workflow.add_node("finalize", finalize_node)

    # ---- 定义边 ----

    # 入口：START -> analyze_project
    workflow.set_entry_point("analyze_project")

    # analyze_project -> plan
    workflow.add_edge("analyze_project", "plan")

    # plan -> extract (条件路由: 有文件则 extract，否则 finalize)
    workflow.add_conditional_edges(
        "plan",
        _should_continue_plan,
        {
            "extract": "extract",
            "finalize": "finalize",
        },
    )

    # extract -> translate
    workflow.add_edge("extract", "translate")

    # translate -> reflect
    workflow.add_edge("translate", "reflect")

    # reflect -> revise or output (条件路由: Reflexion 循环)
    workflow.add_conditional_edges(
        "reflect",
        _should_revise,
        {
            "revise": "revise",
            "output": "output",
        },
    )

    # revise -> reflect (Reflexion 循环)
    workflow.add_edge("revise", "reflect")

    # output -> increment_index
    workflow.add_edge("output", "increment_index")

    # increment_index -> check_plan (条件路由: 下一文件或收尾)
    workflow.add_conditional_edges(
        "increment_index",
        _should_continue_plan,
        {
            "extract": "extract",
            "finalize": "finalize",
        },
    )

    # finalize -> END
    workflow.add_edge("finalize", END)

    # 编译图
    compiled_graph = workflow.compile()
    return compiled_graph


# =============================================================================
# 便捷运行函数
# =============================================================================

def run_translation(
    root_folder: str,
    output_folder: str,
    model_name: str = "deepseek-chat",
    max_revisions: int = 2,
) -> TranslationState:
    """运行翻译流程

    Args:
        root_folder: 源文件根目录
        output_folder: 输出目录
        model_name: LLM 模型名称
        max_revisions: Reflexion 最大修订轮次

    Returns:
        最终的 TranslationState（包含翻译报告）
    """
    from agent.state import create_initial_state

    initial_state = create_initial_state(
        root_folder=root_folder,
        output_folder=output_folder,
        model_name=model_name,
        max_revisions=max_revisions,
    )

    graph = create_translation_graph()
    final_state = graph.invoke(initial_state)
    return final_state



class SingleFileState(TypedDict):
    """单文件翻译的简化状态"""
    input_file: str
    output_file: str
    original_content: str
    translated_content: str
    content_chunks: list[str]
    current_chunk_index: int
    reflection: str
    revision_round: int
    max_revisions: int
    file_type: str


def _single_extract(state: SingleFileState) -> dict:
    """单文件文本提取节点"""
    from agent.nodes.extract import _extract_by_type, _chunk_content

    input_file = state["input_file"]
    file_type = state["file_type"]
    file_name = os.path.basename(input_file)

    print(f"\n[ExtractText] 提取文本: {file_name}")

    try:
        content = _extract_by_type(input_file, file_type)
        if not content or not content.strip():
            print(f"  [ExtractText] 文件内容为空: {input_file}")
            return {"original_content": "", "content_chunks": []}

        print(f"  [ExtractText] 提取完成，共 {len(content)} 字符")
        chunks = _chunk_content(content)
        return {"original_content": content, "content_chunks": chunks}
    except Exception as e:
        print(f"  [ExtractText] 提取失败: {e}")
        return {
            "original_content": f"__EXTRACTION_ERROR__: {str(e)}",
            "content_chunks": [],
        }


def _single_translate(state: SingleFileState) -> dict:
    """单文件翻译节点"""
    from agent.prompts.templates import (
        build_translate_messages,
        build_translate_chunk_messages,
    )
    from utils.llm_client import llm_client

    original = state["original_content"]
    chunks = state["content_chunks"]
    file_name = os.path.basename(state["input_file"])

    print(f"\n[Translate] 翻译文件: {file_name}")

    if original.startswith("__EXTRACTION_ERROR__"):
        return {"translated_content": original}

    if not original.strip():
        return {"translated_content": ""}

    context = "技术文档翻译"
    glossary = ""

    if len(chunks) <= 1:
        print(f"  [Translate] 单块翻译，字符数: {len(original)}")
        msgs = build_translate_messages(original, context, glossary)
        translated = llm_client.chat(msgs, temperature=0.2, max_tokens=4096)
        print(f"  [Translate] 完成，译文长度: {len(translated)}")
        return {"translated_content": translated}
    else:
        total = len(chunks)
        print(f"  [Translate] 分块翻译: 共 {total} 块")
        result = []
        prev = ""
        for i, chunk in enumerate(chunks):
            print(f"  [Translate] 翻译第 {i + 1}/{total} 块...")
            msgs = build_translate_chunk_messages(
                chunk, context, glossary, i + 1, total, prev
            )
            t = llm_client.chat(msgs, temperature=0.2, max_tokens=4096)
            result.append(t)
            prev = t[-200:] if len(t) > 200 else t
        full = "\n\n".join(result)
        print(f"  [Translate] 完成，总译文: {len(full)}")
        return {"translated_content": full}


def _single_reflect(state: SingleFileState) -> dict:
    """单文件反思节点"""
    from agent.prompts.templates import build_reflect_messages, needs_revision
    from utils.llm_client import llm_client

    print(f"\n[Reflect] 审查翻译质量")
    original = state["original_content"]
    translated = state["translated_content"]

    if original.startswith("__EXTRACTION_ERROR__") or not translated.strip():
        return {"reflection": "PASS"}

    msgs = build_reflect_messages(original, translated)
    try:
        reflection = llm_client.chat(msgs, temperature=0.1, max_tokens=2048)
        status = "REVISE" if needs_revision(reflection) else "PASS"
        print(f"  [Reflect] 结论: {status}")
        return {"reflection": reflection}
    except Exception as e:
        print(f"  [Reflect] 调用失败: {e}")
        return {"reflection": "PASS"}


def _single_revise(state: SingleFileState) -> dict:
    """单文件修订节点"""
    from agent.prompts.templates import build_revise_messages
    from utils.llm_client import llm_client

    round_num = state["revision_round"] + 1
    max_r = state["max_revisions"]
    print(f"\n[Revise] 修订翻译 (第 {round_num}/{max_r} 轮)")

    msgs = build_revise_messages(
        state["original_content"],
        state["translated_content"],
        state["reflection"],
        "技术文档翻译",
        "",
    )
    try:
        revised = llm_client.chat(msgs, temperature=0.2, max_tokens=4096)
        return {"translated_content": revised, "revision_round": round_num}
    except Exception as e:
        print(f"  [Revise] 失败: {e}")
        return {"revision_round": round_num}


def _single_output(state: SingleFileState) -> dict:
    """单文件输出节点"""
    from pathlib import Path

    output_file = state["output_file"]
    translated = state["translated_content"]

    print(f"\n[Output] 保存到: {output_file}")

    if translated.startswith("__EXTRACTION_ERROR__"):
        print(f"  [Output] 文本提取失败，无法保存")
        return {}

    try:
        Path(output_file).parent.mkdir(parents=True, exist_ok=True)
        with open(output_file, "w", encoding="utf-8") as f:
            f.write(translated)
        print(f"  [Output] 保存成功")
    except Exception as e:
        print(f"  [Output] 保存失败: {e}")
    return {}


def _single_should_revise(state: SingleFileState) -> str:
    """单文件 Reflect 后的条件路由"""
    from agent.prompts.templates import needs_revision as _nr

    if state["original_content"].startswith("__EXTRACTION_ERROR__"):
        return "output"
    if _nr(state["reflection"]) and state["revision_round"] < state["max_revisions"]:
        return "revise"
    return "output"


def create_single_file_graph() -> StateGraph:
    """创建单文件翻译图

    简化流程: Extract -> Translate -> Reflect -> [Revise loop] -> Output
    """
    workflow = StateGraph(SingleFileState)

    workflow.add_node("extract", _single_extract)
    workflow.add_node("translate", _single_translate)
    workflow.add_node("reflect", _single_reflect)
    workflow.add_node("revise", _single_revise)
    workflow.add_node("output", _single_output)

    workflow.set_entry_point("extract")
    workflow.add_edge("extract", "translate")
    workflow.add_edge("translate", "reflect")

    workflow.add_conditional_edges(
        "reflect",
        _single_should_revise,
        {"revise": "revise", "output": "output"},
    )
    workflow.add_edge("revise", "reflect")
    workflow.add_edge("output", END)

    return workflow.compile()


def run_single_file_translation(
    input_file: str,
    output_file: str,
    max_revisions: int = 2,
) -> SingleFileState:
    """运行单文件翻译流程

    Args:
        input_file: 输入文件路径
        output_file: 输出文件路径
        max_revisions: Reflexion 最大修订轮次

    Returns:
        最终的 SingleFileState
    """
    ext = os.path.splitext(input_file)[1].lower()
    if ext not in (".md", ".doc", ".docx", ".pdf"):
        raise ValueError(f"不支持的文件类型: {ext}")

    initial: SingleFileState = {
        "input_file": input_file,
        "output_file": output_file,
        "original_content": "",
        "translated_content": "",
        "content_chunks": [],
        "current_chunk_index": 0,
        "reflection": "",
        "revision_round": 0,
        "max_revisions": max_revisions,
        "file_type": ext,
    }

    graph = create_single_file_graph()
    final_state = graph.invoke(initial)
    return final_state
