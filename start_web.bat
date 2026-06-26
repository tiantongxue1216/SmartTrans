@echo off
chcp 65001 >nul
title SmartTrans Web 服务

echo ============================================================
echo   SmartTrans - 智能文档翻译 Agent
echo ============================================================
echo.

:: 检查 Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [错误] 未找到 Python，请先安装 Python 3.9+
    pause
    exit /b 1
)

:: 检查 .env 文件
if not exist ".env" (
    echo [警告] 未找到 .env 文件！
    echo.
    echo 请复制 .env.example 为 .env 并填入 DeepSeek API Key：
    echo   copy .env.example .env
    echo   然后编辑 .env 文件，设置 DEEPSEEK_API_KEY=你的API密钥
    echo.
    pause
    exit /b 1
)

:: 检查依赖
echo [检查] 验证依赖...
python -c "import flask; import langgraph; import openai" >nul 2>&1
if errorlevel 1 (
    echo [提示] 缺少依赖，正在安装...
    pip install -r requirements.txt -q
    if errorlevel 1 (
        echo [错误] 依赖安装失败
        pause
        exit /b 1
    )
    echo [完成] 依赖安装成功
)

echo.
echo ============================================================
echo   启动 Web 服务...
echo   浏览器将自动打开 http://127.0.0.1:5000
echo   按 Ctrl+C 停止服务
echo ============================================================
echo.

:: 启动服务并打开浏览器
start "" http://127.0.0.1:5000
python server.py

pause
