@echo off
chcp 65001 >nul
title SmartTrans CLI 翻译工具

echo ============================================================
echo   SmartTrans - 智能文档翻译 Agent (命令行模式)
echo ============================================================
echo.

:: 检查 Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [错误] 未找到 Python
    pause
    exit /b 1
)

:: 检查 .env
if not exist ".env" (
    echo [警告] 未找到 .env 文件，请先配置 API Key
    pause
    exit /b 1
)

:: 交互式输入
echo 请输入待翻译的路径（文件或文件夹）:
echo   示例: D:\docs\README.md
echo   示例: D:\docs
echo.
set /p INPUT_PATH="输入路径: "

if "%INPUT_PATH%"=="" (
    echo [错误] 路径不能为空
    pause
    exit /b 1
)

:: 自动生成输出路径
for %%F in ("%INPUT_PATH%") do (
    set "PARENT=%%~dpF"
    set "NAME=%%~nF"
    set "EXT=%%~xF"
)

:: 判断是文件还是文件夹
if exist "%INPUT_PATH%\" (
    set "OUTPUT_PATH=%INPUT_PATH%_zh"
) else (
    set "OUTPUT_PATH=%PARENT%%NAME%_zh%EXT%"
)

echo.
echo 输出路径（自动生成，回车确认或输入自定义路径）:
set /p CUSTOM_OUTPUT="[%OUTPUT_PATH%]: "

if not "%CUSTOM_OUTPUT%"=="" (
    set "OUTPUT_PATH=%CUSTOM_OUTPUT%"
)

echo.
echo ============================================================
echo   输入: %INPUT_PATH%
echo   输出: %OUTPUT_PATH%
echo ============================================================
echo.
echo 按任意键开始翻译...
pause >nul

python main.py --input "%INPUT_PATH%" --output "%OUTPUT_PATH%"

echo.
echo ============================================================
echo   翻译完成！
echo ============================================================
pause
