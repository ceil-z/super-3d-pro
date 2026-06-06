#!/usr/bin/env bash
# =============================================
#  Super 3D Pro - Cross-platform setup script
#  Supports: Linux, macOS, Windows (Git Bash)
# =============================================
set -e

RED='\033[0;31m'
GREEN='\033[0;32m'
CYAN='\033[0;36m'
YELLOW='\033[1;33m'
NC='\033[0m'

echo -e "${CYAN}"
echo "==================================================="
echo "     Welcome to Super 3D Pro Setup"
echo "==================================================="
echo -e "${NC}"

# Detect OS
OS="$(uname -s)"
case "$OS" in
    Linux*)   MACHINE=linux;;
    Darwin*)  MACHINE=macos;;
    MINGW*|MSYS*|CYGWIN*)  MACHINE=windows;;
    *)        MACHINE=unknown;;
esac

echo -e "${GREEN}[SYSTEM] Detected OS: $MACHINE${NC}"
echo ""

# Check Python
if command -v python3 &>/dev/null; then
    PYTHON=python3
elif command -v python &>/dev/null; then
    PYTHON=python
else
    echo -e "${RED}[ERROR] Python not found! Please install Python 3.10+${NC}"
    exit 1
fi

PY_VERSION=$($PYTHON --version 2>&1)
echo -e "${GREEN}[SYSTEM] Found: $PY_VERSION${NC}"

# Check for CUDA GPU
if command -v nvidia-smi &>/dev/null; then
    echo -e "${GREEN}[GPU] NVIDIA GPU detected - GPU acceleration available${NC}"
else
    echo -e "${YELLOW}[GPU] No NVIDIA GPU detected. Will use CPU mode (slower).${NC}"
    echo -e "${YELLOW}       For GPU acceleration, install CUDA + PyTorch with CUDA support.${NC}"
fi
echo ""

# Network selection
echo -e "${CYAN}[NETWORK SETUP]${NC}"
echo "[1] Global Network (Default)"
echo "[2] Mainland China (use mirrors)"
read -p "Select your network (1 or 2, then press Enter): " net_choice

PIP_MIRROR=""
if [ "$net_choice" = "2" ]; then
    echo -e "${GREEN}[SYSTEM] Mainland China mode activated. Using Tsinghua PyPI and HF-Mirror...${NC}"
    PIP_MIRROR="-i https://pypi.tuna.tsinghua.edu.cn/simple"
    export HF_ENDPOINT=https://hf-mirror.com
else
    echo -e "${GREEN}[SYSTEM] Global network mode activated...${NC}"
fi

cd "$(dirname "$0")/backend"

# Create virtual environment
if [ ! -d "venv" ]; then
    echo -e "${CYAN}[SYSTEM] Creating Python virtual environment...${NC}"
    $PYTHON -m venv venv
fi

# Activate and install
echo -e "${CYAN}[SYSTEM] Installing dependencies (this may take a while)...${NC}"

if [ "$MACHINE" = "windows" ]; then
    source venv/Scripts/activate 2>/dev/null || . venv/Scripts/activate
else
    source venv/bin/activate
fi

pip install --upgrade pip $PIP_MIRROR
pip install -r requirements.txt $PIP_MIRROR

echo ""
echo -e "${GREEN}===================================================${NC}"
echo -e "${GREEN}  Setup complete! Starting Super 3D Pro...${NC}"
echo -e "${GREEN}===================================================${NC}"
echo ""

# Start the server
$PYTHON main.py
