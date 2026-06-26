"""SmartTrans - 智能文档翻译 Agent

基于 LangGraph 构建 Plan-and-Execute + Reflexion 架构的多智能体系统，
递归扫描文件夹，结合项目技术上下文将英文技术文档翻译为中文。

用法:
    python main.py --input ./docs --output ./output
    python main.py --input ./docs --output ./output --max-revisions 3
"""

import argparse
import sys
import os


def parse_args() -> argparse.Namespace:
    """解析命令行参数"""
    parser = argparse.ArgumentParser(
        description="SmartTrans - 智能文档翻译 Agent（英译中）",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
    python main.py --input ./docs --output ./output
    python main.py --input /path/to/project --output ./translated --max-revisions 3
        """,
    )

    parser.add_argument(
        "--input", "-i",
        required=True,
        type=str,
        help="源文件夹路径（包含待翻译的 .doc/.docx/.md/.pdf 文件）",
    )

    parser.add_argument(
        "--output", "-o",
        required=True,
        type=str,
        help="输出文件夹路径（翻译结果保存位置）",
    )

    parser.add_argument(
        "--max-revisions",
        type=int,
        default=2,
        help="Reflexion 最大修订轮次（默认: 2）",
    )

    parser.add_argument(
        "--model",
        type=str,
        default="deepseek-chat",
        help="LLM 模型名称（默认: deepseek-chat）",
    )

    return parser.parse_args()


def main():
    """程序入口"""
    args = parse_args()

    # 验证输入（支持文件或目录）
    input_path = os.path.abspath(args.input)
    if not os.path.exists(input_path):
        print(f"错误: 输入路径不存在: {input_path}")
        sys.exit(1)

    is_file = os.path.isfile(input_path)
    is_dir = os.path.isdir(input_path)

    if not is_file and not is_dir:
        print(f"错误: 无效的输入路径: {input_path}")
        sys.exit(1)

    # 验证输出路径
    output_path = os.path.abspath(args.output)

    print("=" * 60)
    print("  SmartTrans - 智能文档翻译 Agent")
    print("=" * 60)
    print(f"  输入:       {input_path}")
    print(f"  输出:       {output_path}")
    print(f"  模型:       {args.model}")
    print(f"  最大修订轮次: {args.max_revisions}")
    print("=" * 60)

    try:
        if is_file:
            _run_file_mode(input_path, output_path, args.max_revisions)
        else:
            _run_dir_mode(input_path, output_path, args.model, args.max_revisions)

    except ValueError as e:
        print(f"\n配置错误: {e}")
        print("请确保已设置 DEEPSEEK_API_KEY 环境变量或在 .env 文件中配置。")
        sys.exit(1)
    except Exception as e:
        print(f"\n运行错误: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


def _run_dir_mode(input_path: str, output_path: str, model: str, max_revisions: int):
    """目录模式翻译"""
    from agent.graph import run_translation

    final_state = run_translation(
        root_folder=input_path,
        output_folder=output_path,
        model_name=model,
        max_revisions=max_revisions,
    )

    summary = final_state.get("summary", "")
    if summary:
        print(f"\n{summary}")

    failed = final_state.get("failed", [])
    if failed:
        print(f"\n警告: {len(failed)} 个文件翻译失败。")
        sys.exit(1)
    else:
        print("\n所有文件翻译完成！")
        sys.exit(0)


def _run_file_mode(input_path: str, output_path: str, max_revisions: int):
    """单文件模式翻译"""
    from agent.graph import run_single_file_translation

    ext = os.path.splitext(input_path)[1].lower()
    if ext not in (".md", ".doc", ".docx", ".pdf"):
        print(f"错误: 不支持的文件类型: {ext}")
        print("支持的类型: .md, .doc, .docx, .pdf")
        sys.exit(1)

    print(f"  模式:       单文件翻译")
    print("=" * 60)

    final_state = run_single_file_translation(
        input_file=input_path,
        output_file=output_path,
        max_revisions=max_revisions,
    )

    translated = final_state.get("translated_content", "")
    if translated.startswith("__EXTRACTION_ERROR__"):
        print("\n翻译失败: 文件内容提取失败")
        sys.exit(1)
    else:
        print(f"\n翻译完成！输出: {output_path}")
        sys.exit(0)


if __name__ == "__main__":
    main()
