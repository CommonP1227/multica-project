#!/bin/bash
# CS2 AI Coach - 一键启动脚本 (Linux / macOS)
# 自动检查 Python 环境、安装依赖并启动服务

set -e

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# 打印带颜色的消息
print_success() { echo -e "${GREEN}✓ $1${NC}"; }
print_error()   { echo -e "${RED}✗ $1${NC}"; }
print_info()    { echo -e "${YELLOW}→ $1${NC}"; }

echo "========================================="
echo "   CS2 AI Coach 启动脚本"
echo "========================================="
echo ""

# 1. 检查 Python 环境
print_info "检查 Python 环境..."

if command -v python3 &> /dev/null; then
    PYTHON=python3
elif command -v python &> /dev/null; then
    PYTHON=python
else
    print_error "未找到 Python！请安装 Python 3.9+"
    echo "下载地址: https://www.python.org/downloads/"
    exit 1
fi

PYTHON_VERSION=$($PYTHON --version 2>&1 | awk '{print $2}')
PYTHON_MAJOR=$(echo $PYTHON_VERSION | cut -d. -f1)
PYTHON_MINOR=$(echo $PYTHON_VERSION | cut -d. -f2)

if [ "$PYTHON_MAJOR" -lt 3 ] || ([ "$PYTHON_MAJOR" -eq 3 ] && [ "$PYTHON_MINOR" -lt 9 ]); then
    print_error "Python 版本过低: $PYTHON_VERSION (需要 3.9+)"
    exit 1
fi

print_success "Python 版本: $PYTHON_VERSION"

# 2. 检查并创建虚拟环境
VENV_DIR="venv"

if [ ! -d "$VENV_DIR" ]; then
    print_info "创建虚拟环境..."
    $PYTHON -m venv $VENV_DIR
    print_success "虚拟环境创建完成"
else
    print_success "虚拟环境已存在"
fi

# 3. 激活虚拟环境
print_info "激活虚拟环境..."
source $VENV_DIR/bin/activate
print_success "虚拟环境已激活"

# 4. 检查并安装依赖
print_info "检查依赖..."

if [ -f "requirements.txt" ]; then
    # 检查是否需要安装新依赖
    if [ ! -f ".deps_installed" ] || [ "requirements.txt" -nt ".deps_installed" ]; then
        print_info "安装依赖..."
        pip install -r requirements.txt -q
        touch .deps_installed
        print_success "依赖安装完成"
    else
        print_success "依赖已是最新"
    fi
else
    print_info "未找到 requirements.txt，跳过依赖安装"
fi

# 5. 启动服务
echo ""
echo "========================================="
echo "   启动 CS2 AI Coach Backend"
echo "========================================="
echo ""

print_info "启动 FastAPI 服务..."
print_info "访问地址: http://localhost:8000"
print_info "API 文档: http://localhost:8000/docs"
echo ""

if [ -d "backend" ]; then
    python -m backend.main
else
    print_error "未找到 backend 目录"
    echo "请确保项目文件完整"
    exit 1
fi
