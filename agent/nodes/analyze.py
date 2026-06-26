"""项目分析节点 - 扫描目录、识别技术领域、提取术语表"""

from agent.state import TranslationState
from agent.prompts.templates import ANALYZE_PROJECT_PROMPT
from utils.llm_client import llm_client
from utils.file_utils import scan_files
from pathlib import Path


def _build_file_tree(root_folder: str, files: list[dict]) -> str:
    """构建文件树结构的文本表示

    Args:
        root_folder: 根目录
        files: 文件信息列表

    Returns:
        文件树的文本表示
    """
    root = Path(root_folder).resolve()
    tree_lines = [f"{root.name}/"]
    for f in files[:30]:  # 最多显示 30 个文件
        rel = Path(f["rel_path"])
        depth = f["depth"]
        indent = "    " * (depth + 1)
        prefix = "├── " if depth >= 0 else ""
        # 对深层目录做简化
        if depth > 3:
            continue
        tree_lines.append(f"{indent}{prefix}{rel.name}")
    if len(files) > 30:
        tree_lines.append(f"    ... (还有 {len(files) - 30} 个文件)")
    return "\n".join(tree_lines)


def _sample_contents(files: list[dict], max_samples: int = 3) -> str:
    """采样部分文件内容用于项目分析

    Args:
        files: 文件信息列表
        max_samples: 最大采样数

    Returns:
        采样内容的文本表示
    """
    samples = []
    count = 0
    for f in files:
        if count >= max_samples:
            break
        file_path = f["file_path"]
        try:
            if f["file_type"] == ".md":
                with open(file_path, "r", encoding="utf-8") as fh:
                    content = fh.read()
            elif f["file_type"] in (".doc", ".docx"):
                from docx import Document
                doc = Document(file_path)
                content = "\n".join(p.text for p in doc.paragraphs)
            elif f["file_type"] == ".pdf":
                import fitz
                doc = fitz.open(file_path)
                content = ""
                for page in doc[:2]:  # 只读前2页
                    content += page.get_text()
                doc.close()
            else:
                continue

            # 截取前 800 字符
            content = content[:800]
            if content.strip():
                samples.append(
                    f"### 文件: {f['rel_path']}\n```\n{content}\n```"
                )
                count += 1
        except Exception:
            continue
    return "\n\n".join(samples)


def analyze_project_node(state: TranslationState) -> dict:
    """项目分析节点入口

    扫描项目目录结构，采样文件内容，调用 LLM 识别技术领域并提取术语。

    Args:
        state: 全局共享状态

    Returns:
        更新后的状态字段
    """
    root_folder = state["root_folder"]
    print(f"\n{'='*60}")
    print(f"[AnalyzeProject] 分析项目: {root_folder}")
    print(f"{'='*60}")

    # 1. 扫描文件
    files = scan_files(root_folder)
    if not files:
        print("  [AnalyzeProject] 未发现可翻译文件")
        return {
            "project_type": "未知",
            "domain_keywords": "",
            "terminology_glossary": "",
            "project_context": "未发现可翻译的技术文档文件。",
        }

    print(f"  [AnalyzeProject] 发现 {len(files)} 个文件")

    # 2. 构建文件树
    file_tree = _build_file_tree(root_folder, files)

    # 3. 采样文件内容
    sample_contents = _sample_contents(files)

    # 4. 调用 LLM 分析项目
    print(f"  [AnalyzeProject] 调用 LLM 分析项目类型和术语...")
    prompt = ANALYZE_PROJECT_PROMPT.format(
        file_tree=file_tree,
        sample_contents=sample_contents,
    )
    response = llm_client.chat(
        messages=[{"role": "user", "content": prompt}],
        temperature=0.3,
        max_tokens=2048,
    )

    # 5. 解析 LLM 响应
    project_type, domain_keywords, terminology_glossary = _parse_analysis(response)
    print(f"  [AnalyzeProject] 项目类型: {project_type}")
    print(f"  [AnalyzeProject] 领域关键词: {domain_keywords}")

    # 6. 拼接项目上下文
    project_context = f"""项目类型: {project_type}
领域关键词: {domain_keywords}
{terminology_glossary}"""

    return {
        "project_type": project_type,
        "domain_keywords": domain_keywords,
        "terminology_glossary": terminology_glossary,
        "project_context": project_context,
    }


def _parse_analysis(response: str) -> tuple[str, str, str]:
    """解析 LLM 分析响应，提取三个部分

    Args:
        response: LLM 响应文本

    Returns:
        (project_type, domain_keywords, terminology_glossary)
    """
    project_type = ""
    domain_keywords = ""
    terminology_glossary = ""

    current_section = None
    for line in response.split("\n"):
        line = line.strip()
        if not line:
            continue

        if "项目类型" in line or line.startswith("## 1"):
            current_section = "type"
            # 提取冒号后的内容
            if "：" in line:
                project_type = line.split("：", 1)[-1].strip()
            elif ":" in line:
                project_type = line.split(":", 1)[-1].strip()
        elif "领域关键词" in line or "关键词" in line or line.startswith("## 2"):
            current_section = "keywords"
        elif "术语" in line or line.startswith("## 3"):
            current_section = "glossary"
        elif current_section == "type" and not project_type:
            project_type = line.lstrip("- ").strip()
        elif current_section == "keywords":
            domain_keywords += line.lstrip("- ").strip() + " "
        elif current_section == "glossary":
            terminology_glossary += line.lstrip("- ").strip() + "\n"

    return project_type.strip(), domain_keywords.strip(), terminology_glossary.strip()
