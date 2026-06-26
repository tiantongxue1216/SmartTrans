"""输出节点 - 保存翻译结果到输出目录"""

from agent.state import TranslationState
from utils.file_utils import get_output_path, write_file_content


def output_node(state: TranslationState) -> dict:
    """输出节点入口

    将翻译后的内容保存到输出目录，保留源目录结构。
    对于无法翻译的文件（如中文文档），直接复制到输出目录。

    Args:
        state: 全局共享状态

    Returns:
        更新后的状态字段（completed, failed）
    """
    plan = state["plan"]
    idx = state["current_file_index"]
    file_info = plan[idx]
    translated_content = state["translated_content"]
    output_folder = state["output_folder"]
    completed = list(state["completed"])
    failed = list(state["failed"])

    rel_path = file_info["rel_path"]
    print(f"\n[Output] 保存翻译结果: {rel_path}")

    # 检查是否为错误标记
    if translated_content.startswith("__EXTRACTION_ERROR__"):
        print(f"  [Output] 文本提取失败，记录为失败文件")
        failed.append({
            "file_path": file_info["file_path"],
            "reason": translated_content,
        })
        plan[idx]["status"] = "failed"
        return {
            "completed": completed,
            "failed": failed,
            "plan": plan,
        }

    try:
        output_path = get_output_path(
            state["root_folder"], output_folder, rel_path
        )

        # 如果是 .md 文件，保持 markdown 格式写入
        # 如果是 .doc/.docx/.pdf，写入为 .txt 文件（因为提取后是纯文本）
        if file_info["file_type"] == ".md":
            write_file_content(output_path, translated_content)
        else:
            # 非 markdown 文件，保存为同名的 .txt 文件以保持纯文本
            import os
            base = os.path.splitext(output_path)[0]
            txt_output_path = base + ".txt"
            write_file_content(txt_output_path, translated_content)
            output_path = txt_output_path

        print(f"  [Output] 已保存到: {output_path}")

        completed.append(rel_path)
        plan[idx]["status"] = "completed"

        return {
            "completed": completed,
            "failed": failed,
            "plan": plan,
        }
    except Exception as e:
        print(f"  [Output] 保存失败: {e}")
        failed.append({
            "file_path": file_info["file_path"],
            "reason": f"保存失败: {str(e)}",
        })
        plan[idx]["status"] = "failed"
        return {
            "completed": completed,
            "failed": failed,
            "plan": plan,
        }
