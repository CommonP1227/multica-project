@echo off
REM CS2 AI Coach - 一键启动脚本 (Windows)
REM 自动检查 Python 环境、安装依赖并启动服务

setlocal enabledelayedexpansion

echo =========================================
echo    CS2 AI Coach 启动脚本
echo =========================================
echo.

REM 1. 检查 Python 环境
echo [检查] Python 环境...

where python >nul 2>nul
if %errorlevel% neq 0 (
    echo [错误] 未找到 Python！请安装 Python 3.9+
    echo 下载地址: https://www.python.org/downloads/
    pause
    exit /b 1
)

for /f "tokens=2" %%i in ('python --version 2^>^&1') do set PYTHON_VERSION=%%i
echo [成功] Python 版本: %PYTHON_VERSION%

REM 2. 检查并创建虚拟环境
set VENV_DIR=venv

if not exist "%VENV_DIR%" (
    echo [信息] 创建虚拟环境...
    python -m venv %VENV_DIR%
    echo [成功] 虚拟环境创建完成
) else (
    echo [成功] 虚拟环境已存在
)

REM 3. 激活虚拟环境
echo [信息] 激活虚拟环境...
call %VENV_DIR%\Scripts\activate.bat

REM 4. 检查并安装依赖
echo [信息] 检查依赖...

if exist "requirements.txt" (
    if not exist ".deps_installed" (
        echo [信息] 安装依赖...
        pip install -r requirements.txt -q
        echo. > .deps_installed
        echo [成功] 依赖安装完成
    ) else (
        echo [成功] 依赖已是最新
    )
) else (
    echo [信息] 未找到 requirements.txt，跳过依赖安装
)

REM 5. 启动服务
echo.
echo =========================================
echo    启动 CS2 AI Coach Backend
echo =========================================
echo.

echo [信息] 启动 FastAPI 服务...
echo [信息] 访问地址: http://localhost:8000
echo [信息] API 文档: http://localhost:8000/docs
echo.

if exist "backend" (
    python -m backend.main
) else (
    echo [错误] 未找到 backend 目录
    echo 请确保项目文件完整
    pause
    exit /b 1
)

pause
