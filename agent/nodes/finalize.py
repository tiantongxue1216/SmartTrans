"""收尾节点 - 生成翻译报告"""

from agent.state import TranslationState
from datetime import datetime


def finalize_node(state: TranslationState) -> dict:
    """收尾节点入口

    汇总翻译结果，生成翻译报告。

    Args:
        state: 全局共享状态

    Returns:
        更新后的状态字段（summary）
    """
    completed = state["completed"]
    failed = state["failed"]
    project_context = state["project_context"]
    total_files = len(state["plan"])

    print(f"\n{'='*60}")
    print(f"[Finalize] 翻译任务完成")
    print(f"{'='*60}")

    # 构建报告
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    lines = [
        "=" * 60,
        "   SmartTrans 翻译报告",
        "=" * 60,
        f"  完成时间: {now}",
        f"  源目录:   {state['root_folder']}",
        f"  输出目录: {state['output_folder']}",
        "-" * 60,
        f"  项目类型: {state['project_type']}",
        f"  领域关键词: {state['domain_keywords']}",
        "-" * 60,
        f"  文件总数: {total_files}",
        f"  成功翻译: {len(completed)}",
        f"  翻译失败: {len(failed)}",
    ]

    if completed:
        lines.append("-" * 60)
        lines.append("  已完成的文件:")
        for f in completed:
            lines.append(f"    [OK]  {f}")

    if failed:
        lines.append("-" * 60)
        lines.append("  失败的文件:")
        for f in failed:
            lines.append(f"    [FAIL] {f['file_path']}")
            lines.append(f"           原因: {f['reason']}")

    if state["terminology_glossary"]:
        lines.append("-" * 60)
        lines.append("  术语对照表:")
        for term_line in state["terminology_glossary"].split("\n"):
            if term_line.strip():
                lines.append(f"    {term_line.strip()}")

    lines.append("=" * 60)

    summary = "\n".join(lines)
    print(summary)

    return {"summary": summary}
