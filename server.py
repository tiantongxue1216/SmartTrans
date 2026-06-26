"""SmartTrans Web 服务 - 提供翻译 API 和实时进度推送"""

import os
import sys
import json
import subprocess
import threading
import queue
import uuid
from pathlib import Path
from flask import Flask, request, jsonify, Response, send_from_directory
from flask_cors import CORS

app = Flask(__name__, static_folder=".")
CORS(app)

# 存储活动任务的进度队列
_active_tasks: dict[str, dict] = {}


def _generate_output_path(input_path: str) -> str:
    """根据输入路径自动生成带 _zh 后缀的输出路径

    - 文件: readme.md -> readme_zh.md
    - 文件夹: docs -> docs_zh
    """
    p = Path(input_path)
    if p.is_file():
        stem = p.stem
        suffix = p.suffix
        return str(p.parent / f"{stem}_zh{suffix}")
    else:
        return str(p.parent / f"{p.name}_zh")


def _run_translation(task_id: str, input_path: str, output_path: str):
    """在子线程中运行翻译，通过队列推送进度"""
    q = _active_tasks[task_id]["queue"]

    project_dir = Path(__file__).parent.resolve()
    main_script = project_dir / "main.py"

    cmd = [
        sys.executable, str(main_script),
        "--input", input_path,
        "--output", output_path,
    ]

    q.put(json.dumps({"type": "info", "message": f"执行命令: python main.py --input \"{input_path}\" --output \"{output_path}\""}))

    try:
        process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            cwd=str(project_dir),
            env={**os.environ, "PYTHONUNBUFFERED": "1"},
        )

        for line in iter(process.stdout.readline, ""):
            if not line:
                break
            line = line.rstrip()
            if not line:
                continue
            q.put(json.dumps({"type": "log", "message": line}))

        process.wait()
        q.put(json.dumps({
            "type": "complete",
            "message": "翻译完成",
            "exit_code": process.returncode,
            "output_path": output_path,
        }))
    except Exception as e:
        q.put(json.dumps({"type": "error", "message": str(e)}))
    finally:
        q.put(json.dumps({"type": "done"}))


# ==================== API 端点 ====================

@app.route("/")
def index():
    """返回前端页面"""
    return send_from_directory(".", "index.html")


@app.route("/api/generate-output-path", methods=["POST"])
def generate_output_path():
    """根据输入路径生成默认输出路径（带 _zh 后缀）"""
    data = request.get_json()
    input_path = data.get("input_path", "").strip()
    if not input_path:
        return jsonify({"error": "input_path 不能为空"}), 400

    output_path = _generate_output_path(input_path)
    return jsonify({"output_path": output_path})


@app.route("/api/validate-path", methods=["POST"])
def validate_path():
    """验证路径是否存在，返回路径类型"""
    data = request.get_json()
    path_str = data.get("path", "").strip()
    if not path_str:
        return jsonify({"valid": False, "error": "路径不能为空"})

    p = Path(path_str)
    if not p.exists():
        return jsonify({"valid": False, "error": "路径不存在"})

    return jsonify({
        "valid": True,
        "type": "file" if p.is_file() else "directory",
        "name": p.name,
        "exists": True,
    })


@app.route("/api/browse", methods=["GET"])
def browse_directory():
    """浏览目录内容（用于文件选择器）"""
    path_str = request.args.get("path", "").strip()
    if not path_str:
        # 返回盘符列表
        drives = _get_drives()
        return jsonify({"items": drives, "path": ""})

    p = Path(path_str)
    if not p.exists() or not p.is_dir():
        return jsonify({"error": "目录不存在", "items": []}), 404

    # 列出目录内容
    items = []
    try:
        for item in sorted(p.iterdir()):
            if item.name.startswith("."):
                continue
            items.append({
                "name": item.name,
                "path": str(item.resolve()),
                "type": "directory" if item.is_dir() else "file",
            })
    except PermissionError:
        return jsonify({"error": "无权限访问", "items": []}), 403

    # 返回上一级
    parent_path = str(p.parent.resolve()) if p.parent != p else ""
    return jsonify({
        "items": items,
        "path": str(p.resolve()),
        "parent": parent_path,
    })


def _get_drives() -> list[dict]:
    """获取系统盘符列表（Windows）"""
    import string
    drives = []
    for letter in string.ascii_uppercase:
        drive = f"{letter}:\\"
        if os.path.exists(drive):
            drives.append({
                "name": f"{letter}盘 ({drive})",
                "path": drive,
                "type": "directory",
            })
    return drives


@app.route("/api/translate", methods=["POST"])
def start_translation():
    """启动翻译任务，返回 SSE 流"""
    data = request.get_json()
    input_path = data.get("input_path", "").strip()
    output_path = data.get("output_path", "").strip()

    if not input_path:
        return jsonify({"error": "请指定输入路径"}), 400
    if not output_path:
        output_path = _generate_output_path(input_path)

    # 验证输入路径
    p = Path(input_path)
    if not p.exists():
        return jsonify({"error": f"输入路径不存在: {input_path}"}), 400

    task_id = str(uuid.uuid4())[:8]
    q = queue.Queue()
    _active_tasks[task_id] = {
        "queue": q,
        "input_path": input_path,
        "output_path": output_path,
        "status": "running",
    }

    # 在子线程中运行翻译
    thread = threading.Thread(
        target=_run_translation,
        args=(task_id, input_path, output_path),
        daemon=True,
    )
    thread.start()

    def generate():
        """SSE 事件流生成器"""
        yield f"data: {json.dumps({'type': 'start', 'task_id': task_id, 'output_path': output_path})}\n\n"

        while True:
            try:
                msg = q.get(timeout=0.5)
                yield f"data: {msg}\n\n"

                data_obj = json.loads(msg)
                if data_obj.get("type") in ("done", "complete", "error"):
                    if data_obj.get("type") == "complete":
                        _active_tasks[task_id]["status"] = "completed"
                    elif data_obj.get("type") == "error":
                        _active_tasks[task_id]["status"] = "error"
                    break
            except queue.Empty:
                yield f"data: {json.dumps({'type': 'heartbeat'})}\n\n"

        # 清理
        _active_tasks.pop(task_id, None)

    return Response(
        generate(),
        mimetype="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
            "Connection": "keep-alive",
        },
    )


@app.route("/api/cancel", methods=["POST"])
def cancel_translation():
    """取消翻译任务"""
    data = request.get_json()
    task_id = data.get("task_id", "")
    if task_id in _active_tasks:
        _active_tasks[task_id]["status"] = "cancelled"
        _active_tasks[task_id]["queue"].put(
            json.dumps({"type": "cancelled", "message": "翻译已取消"})
        )
        return jsonify({"status": "cancelled"})
    return jsonify({"error": "任务不存在"}), 404


if __name__ == "__main__":
    print("=" * 50)
    print("  SmartTrans Web 服务")
    print("=" * 50)
    print(f"  访问地址: http://localhost:5000")
    print(f"  按 Ctrl+C 停止服务")
    print("=" * 50)
    app.run(host="0.0.0.0", port=5000, debug=False, threaded=True)
