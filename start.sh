#!/usr/bin/env bash
set -e

cd "$(dirname "$0")"

echo "================================================"
echo "  Super 3D Pro - One-Click Launcher"
echo "================================================"

# Check for existing setup
if [ ! -d "backend/venv" ]; then
    echo "First time setup detected. Running setup script..."
    bash backend/setup.sh
    exit 0
fi

# Detect OS
OS="$(uname -s)"
case "$OS" in
    MINGW*|MSYS*|CYGWIN*)  ACTIVATE="source backend/venv/Scripts/activate" ;;
    *)                     ACTIVATE="source backend/venv/bin/activate" ;;
esac

cd backend
eval $ACTIVATE
python main.py
