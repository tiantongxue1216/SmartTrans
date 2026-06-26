"""文件工具模块 - 递归文件扫描、目录结构重建、文件类型判断"""

import os
import re
from pathlib import Path
from utils.config import config


def scan_files(root_folder: str) -> list[dict]:
    """递归扫描文件夹，发现所有支持的文件类型

    Args:
        root_folder: 根目录路径

    Returns:
        文件信息列表，每个元素包含:
            - file_path: 文件绝对路径
            - rel_path: 相对于根目录的路径
            - file_type: 文件类型 (.doc/.docx/.md/.pdf)
            - depth: 目录深度
            - file_name: 文件名
    """
    root = Path(root_folder).resolve()
    if not root.exists():
        raise FileNotFoundError(f"目录不存在: {root_folder}")
    if not root.is_dir():
        raise NotADirectoryError(f"路径不是目录: {root_folder}")

    files = []
    for file_path in root.rglob("*"):
        # 跳过隐藏文件和系统文件
        if file_path.name.startswith(".") or file_path.name.startswith("~"):
            continue
        # 跳过 __pycache__ 等缓存目录
        if any(part.startswith(".") or part == "__pycache__" for part in file_path.parts):
            continue
        if file_path.is_file() and file_path.suffix.lower() in config.SUPPORTED_EXTENSIONS:
            rel_path = file_path.relative_to(root)
            depth = len(rel_path.parts) - 1
            files.append({
                "file_path": str(file_path),
                "rel_path": str(rel_path),
                "file_type": file_path.suffix.lower(),
                "depth": depth,
                "file_name": file_path.name,
            })

    # 按目录深度排序，同深度按文件名排序
    files.sort(key=lambda f: (f["depth"], f["file_name"]))
    return files


def get_output_path(root_folder: str, output_folder: str, rel_path: str) -> str:
    """计算输出文件路径，在输出目录中重建源目录结构

    Args:
        root_folder: 源根目录
        output_folder: 输出根目录
        rel_path: 文件相对路径

    Returns:
        输出文件的绝对路径
    """
    root = Path(root_folder).resolve()
    output = Path(output_folder).resolve()
    rel = Path(rel_path)
    target = output / rel

    # 确保输出目录存在
    target.parent.mkdir(parents=True, exist_ok=True)
    return str(target)


def read_file_content(file_path: str) -> str:
    """读取纯文本文件内容（用于 .md 文件）

    Args:
        file_path: 文件路径

    Returns:
        文件文本内容
    """
    with open(file_path, "r", encoding="utf-8") as f:
        return f.read()


def write_file_content(file_path: str, content: str):
    """写入文本内容到文件

    Args:
        file_path: 目标文件路径
        content: 要写入的内容
    """
    with open(file_path, "w", encoding="utf-8") as f:
        f.write(content)


def needs_translation(text: str) -> bool:
    """启发式判断文本是否需要翻译（是否包含足够多的英文内容）

    Args:
        text: 待判断的文本

    Returns:
        是否需要翻译
    """
    if not text or not text.strip():
        return False

    # 统计英文字符占比
    english_chars = len(re.findall(r"[a-zA-Z]", text))
    total_chars = len(re.sub(r"\s", "", text))
    if total_chars == 0:
        return False

    ratio = english_chars / total_chars
    return ratio > 0.3  # 英文字符占比超过 30% 则需要翻译
