"""规划节点 - 递归发现文件、制定翻译执行计划"""

from agent.state import TranslationState, FilePlan
from utils.file_utils import scan_files


def plan_node(state: TranslationState) -> dict:
    """规划节点入口

    递归扫描根目录，发现所有可翻译文件，生成有序执行计划。

    Args:
        state: 全局共享状态

    Returns:
        更新后的状态字段（plan 列表）
    """
    root_folder = state["root_folder"]
    print(f"\n[Plan] 扫描文件并制定翻译计划...")

    # 递归扫描文件
    files = scan_files(root_folder)

    if not files:
        print("  [Plan] 未发现可翻译文件（.doc/.docx/.md/.pdf）")
        return {"plan": [], "current_file_index": 0}

    # 构建执行计划
    plan: list[FilePlan] = []
    for f in files:
        plan.append({
            "file_path": f["file_path"],
            "rel_path": f["rel_path"],
            "file_type": f["file_type"],
            "depth": f["depth"],
            "file_name": f["file_name"],
            "status": "pending",
        })

    print(f"  [Plan] 制定翻译计划完成，共 {len(plan)} 个文件:")
    for i, p in enumerate(plan):
        indent = "  " * p["depth"]
        print(f"    {i + 1}. {indent}[{p['file_type']}] {p['rel_path']}")

    return {
        "plan": plan,
        "current_file_index": 0,
    }
