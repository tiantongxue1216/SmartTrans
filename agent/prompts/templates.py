"""Prompt 模板模块 - 定义所有 LLM 交互阶段的提示词模板"""

# =============================================================================
# 系统角色定义
# =============================================================================

SYSTEM_ROLE_TRANSLATOR = """你是一位资深的技术文档翻译专家，精通英文和中文，在以下领域拥有 10 年以上经验：
- 软件工程与架构设计
- 云计算与 DevOps
- 人工智能与机器学习
- 网络与安全
- 数据库与存储

你的翻译风格：准确、专业、流畅、保持技术术语的一致性。"""

SYSTEM_ROLE_ANALYZER = """你是一位技术文档分析专家，擅长快速扫描项目文件结构和内容，准确识别项目的技术领域、
核心技术栈和关键术语。你需要从文档中提取领域专属名词并给出中文对照。"""

SYSTEM_ROLE_REVIEWER = """你是一位翻译质量审查专家，专注于技术文档翻译的准确性审查。你的审查标准：
1. 技术术语翻译是否准确一致
2. 代码块、URL、文件路径是否被错误翻译
3. 技术概念的表达是否正确
4. 文档格式（Markdown、表格、列表等）是否完整保留"""

# =============================================================================
# 项目分析 Prompt
# =============================================================================

ANALYZE_PROJECT_PROMPT = """请分析以下技术文档目录的文件结构和内容采样，完成以下任务：

【文件结构】
{file_tree}

【内容采样】
{sample_contents}

请输出：

## 1. 项目类型
用一句话描述这个项目的技术领域和文档类型（例如："Kubernetes 集群运维部署文档"）。

## 2. 领域关键词
列出 5-10 个该项目的核心领域关键词（英文），用逗号分隔。

## 3. 术语对照表
提取文档中出现的 10-20 个关键英文技术术语，给出准确的中文翻译对照。
格式：英文术语 -> 中文翻译
注意：
- 保留通用技术术语的标准行业译法
- 专有名词（如产品名、品牌名）保留英文
- 缩写词首次出现时保留英文并在括号内标注中文"""

# =============================================================================
# 翻译 Prompt
# =============================================================================

TRANSLATE_SYSTEM_PROMPT = """{system_role}

## 翻译规则（必须严格遵守）

1. **不翻译的内容（原样保留）**：
   - 代码块（```...```）、行内代码（`...`）
   - URL 链接、文件路径
   - 命令示例（命令行指令）
   - YAML/JSON/XML 等配置代码
   - 版本号、数字、日期

2. **术语一致性**：
   - 严格使用下方术语对照表中的译法
   - 同一术语在全文中翻译一致
   - 未在术语表中的术语，参考业界标准译法

3. **格式保留**：
   - 保留 Markdown 标题层级、列表、表格、引用块等格式
   - 保留原文档的段落结构和空行
   - 不增删任何内容，不做总结或扩写

4. **翻译风格**：
   - 专业、准确、简洁
   - 中文表达自然流畅，符合技术文档阅读习惯
   - 被动语态转换为主动语态（中文习惯）

## 项目上下文
{project_context}

## 术语对照表
{terminology_glossary}

请将以下英文技术文档翻译为中文："""

TRANSLATE_USER_PROMPT = """{content}"""

TRANSLATE_CHUNK_SYSTEM_PROMPT = """{base_system_prompt}

注意：这是一篇长文档的第 {chunk_num} 部分（共 {total_chunks} 部分）。
请保持与前后部分的术语一致性和内容连贯性。
前一部分的结尾是：{previous_context}"""

# =============================================================================
# 反思审查 Prompt
# =============================================================================

REFLECT_SYSTEM_PROMPT = """{system_role}

请审查以下翻译的质量，逐项检查并输出审查报告。

## 原文
{original_content}

## 译文
{translated_content}

## 审查维度

请从以下四个维度逐一检查：

### 1. 术语一致性
- 术语表中的术语是否使用了正确的译法？
- 同一术语在文中是否翻译一致？
- 是否有术语翻译错误或不当？

### 2. 格式完整性
- Markdown 格式标记是否完整保留？
- 列表、表格、引用块等结构是否正确？
- 代码块是否被原样保留且未被翻译？

### 3. 内容保护
- URL 链接是否保持不变？
- 文件路径是否被修改？
- 命令示例、配置代码是否被翻译？

### 4. 技术准确性
- 技术概念表达是否准确？
- 是否存在歧义或误导性翻译？
- 中文表达是否自然流畅？

## 审查结论

最后请给出明确结论：**PASS**（翻译质量合格）或 **REVISE**（需要修订）。

如果是 REVISE，请列出具体需要修改的地方及其修改建议。"""

# =============================================================================
# 修订 Prompt
# =============================================================================

REVISE_SYSTEM_PROMPT = """{system_role}

## 项目上下文
{project_context}

## 术语对照表
{terminology_glossary}

## 修订任务

请基于以下审查反馈，对译文进行修订。只修改审查中指出的问题，不要改变其他部分。

## 原文
{original_content}

## 当前译文
{translated_content}

## 审查反馈（需要修改的问题）
{reflection}

请输出修订后的完整译文："""

# =============================================================================
# 辅助函数
# =============================================================================

def build_translate_messages(
    content: str,
    project_context: str,
    terminology_glossary: str,
) -> list[dict]:
    """构建翻译消息列表

    Args:
        content: 待翻译的原文
        project_context: 项目上下文描述
        terminology_glossary: 术语对照表

    Returns:
        消息列表
    """
    system_prompt = TRANSLATE_SYSTEM_PROMPT.format(
        system_role=SYSTEM_ROLE_TRANSLATOR,
        project_context=project_context,
        terminology_glossary=terminology_glossary,
    )
    return [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": TRANSLATE_USER_PROMPT.format(content=content)},
    ]


def build_translate_chunk_messages(
    content: str,
    project_context: str,
    terminology_glossary: str,
    chunk_num: int,
    total_chunks: int,
    previous_context: str = "",
) -> list[dict]:
    """构建分块翻译消息列表

    Args:
        content: 当前块的原文
        project_context: 项目上下文描述
        terminology_glossary: 术语对照表
        chunk_num: 当前块编号
        total_chunks: 总块数
        previous_context: 前一块的结尾文本

    Returns:
        消息列表
    """
    base_system = TRANSLATE_SYSTEM_PROMPT.format(
        system_role=SYSTEM_ROLE_TRANSLATOR,
        project_context=project_context,
        terminology_glossary=terminology_glossary,
    )
    system_prompt = TRANSLATE_CHUNK_SYSTEM_PROMPT.format(
        base_system_prompt=base_system,
        chunk_num=chunk_num,
        total_chunks=total_chunks,
        previous_context=previous_context,
    )
    return [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": TRANSLATE_USER_PROMPT.format(content=content)},
    ]


def build_reflect_messages(
    original_content: str,
    translated_content: str,
) -> list[dict]:
    """构建反思审查消息列表

    Args:
        original_content: 原文
        translated_content: 译文

    Returns:
        消息列表
    """
    system_prompt = REFLECT_SYSTEM_PROMPT.format(
        system_role=SYSTEM_ROLE_REVIEWER,
        original_content=original_content,
        translated_content=translated_content,
    )
    return [{"role": "user", "content": system_prompt}]


def build_revise_messages(
    original_content: str,
    translated_content: str,
    reflection: str,
    project_context: str,
    terminology_glossary: str,
) -> list[dict]:
    """构建修订消息列表

    Args:
        original_content: 原文
        translated_content: 当前译文
        reflection: 审查反馈
        project_context: 项目上下文
        terminology_glossary: 术语对照表

    Returns:
        消息列表
    """
    system_prompt = REVISE_SYSTEM_PROMPT.format(
        system_role=SYSTEM_ROLE_TRANSLATOR,
        project_context=project_context,
        terminology_glossary=terminology_glossary,
        original_content=original_content,
        translated_content=translated_content,
        reflection=reflection,
    )
    return [{"role": "user", "content": system_prompt}]


def needs_revision(reflection: str) -> bool:
    """根据审查结论判断是否需要修订

    Args:
        reflection: LLM 审查结论文本

    Returns:
        是否需要修订
    """
    # 检查是否包含 REVISE 标记
    if "REVISE" in reflection.upper() and "PASS" not in reflection.upper():
        return True
    # 如果没有明确的 PASS 标记但有修改建议，也需要修订
    if "修改" in reflection or "问题" in reflection:
        return True
    return False
