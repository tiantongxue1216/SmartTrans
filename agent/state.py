"""Agent State 模块 - 定义 LangGraph 全局共享状态类型"""

from typing import TypedDict, Annotated, Sequence
from langgraph.graph.message import add_messages
from langchain_core.messages import BaseMessage


class FilePlan(TypedDict):
    """单个文件的翻译计划"""
    file_path: str       # 文件绝对路径
    rel_path: str        # 相对于根目录的路径
    file_type: str       # 文件类型：.doc/.docx/.md/.pdf
    depth: int           # 目录深度
    file_name: str       # 文件名
    status: str          # 状态：pending/translating/completed/failed


class FailedFile(TypedDict):
    """失败文件信息"""
    file_path: str
    reason: str


class TranslationState(TypedDict):
    """LangGraph 全局共享状态

    贯穿整个翻译流程的状态对象，所有节点共享读写。
    """

    # =========================================================================
    # 输入配置
    # =========================================================================
    root_folder: str             # 源文件根目录
    output_folder: str           # 输出目录
    model_name: str              # LLM 模型名称
    max_revisions: int           # Reflexion 最大修订轮次

    # =========================================================================
    # 项目分析结果
    # =========================================================================
    project_type: str            # 项目类型描述
    domain_keywords: str         # 领域关键词
    terminology_glossary: str    # 术语对照表 (EN -> ZH)
    project_context: str         # 完整的项目上下文描述（供翻译时注入）

    # =========================================================================
    # 执行计划
    # =========================================================================
    plan: list[FilePlan]         # 文件翻译计划列表
    current_file_index: int      # 当前处理的文件索引

    # =========================================================================
    # 当前翻译文件（翻译流水线）
    # =========================================================================
    current_file: str            # 当前文件路径
    original_content: str        # 原始英文文本
    translated_content: str      # 翻译后的中文文本
    content_chunks: list[str]    # 大文件分块后的文本块列表
    current_chunk_index: int     # 当前处理的块索引

    # =========================================================================
    # Reflexion 循环
    # =========================================================================
    reflection: str              # LLM 审查反馈
    revision_round: int          # 当前修订轮次

    # =========================================================================
    # 汇总结果
    # =========================================================================
    completed: list[str]         # 已完成文件列表
    failed: list[FailedFile]     # 失败文件及原因
    summary: str                 # 最终翻译报告

    # =========================================================================
    # 对话历史（供调试和上下文传递）
    # =========================================================================
    messages: Annotated[Sequence[BaseMessage], add_messages]


def create_initial_state(
    root_folder: str,
    output_folder: str,
    model_name: str = "deepseek-chat",
    max_revisions: int = 2,
) -> TranslationState:
    """创建初始状态

    Args:
        root_folder: 源文件根目录
        output_folder: 输出目录
        model_name: LLM 模型名称
        max_revisions: 最大修订轮次

    Returns:
        初始化的 TranslationState
    """
    return {
        "root_folder": root_folder,
        "output_folder": output_folder,
        "model_name": model_name,
        "max_revisions": max_revisions,
        "project_type": "",
        "domain_keywords": "",
        "terminology_glossary": "",
        "project_context": "",
        "plan": [],
        "current_file_index": 0,
        "current_file": "",
        "original_content": "",
        "translated_content": "",
        "content_chunks": [],
        "current_chunk_index": 0,
        "reflection": "",
        "revision_round": 0,
        "completed": [],
        "failed": [],
        "summary": "",
        "messages": [],
    }
