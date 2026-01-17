#!/bin/bash

set -e

echo "========================================="
echo "  AutoCoder V2.0 Installation Script"
echo "========================================="
echo ""

INSTALL_DIR="${HOME}/.autocoder"
BIN_DIR="${HOME}/.local/bin"

echo "Installing AutoCoder to ${INSTALL_DIR}..."

if [ -d "${INSTALL_DIR}" ]; then
    echo "Removing existing installation..."
    rm -rf "${INSTALL_DIR}"
fi

mkdir -p "${INSTALL_DIR}"
mkdir -p "${BIN_DIR}"

if command -v python3 &> /dev/null; then
    PYTHON_CMD=python3
elif command -v python &> /dev/null; then
    PYTHON_CMD=python
else
    echo "Error: Python 3 is not installed"
    exit 1
fi

echo "Using Python: ${PYTHON_CMD}"

PYTHON_VERSION=$(${PYTHON_CMD} --version 2>&1 | awk '{print $2}')
echo "Python version: ${PYTHON_VERSION}"

REQUIRED_VERSION="3.9"
if ! ${PYTHON_CMD} -c "import sys; exit(0 if sys.version_info >= (3, 9) else 1)"; then
    echo "Error: Python 3.9 or higher is required"
    exit 1
fi

echo "Creating virtual environment..."
${PYTHON_CMD} -m venv "${INSTALL_DIR}/venv"

source "${INSTALL_DIR}/venv/bin/activate"

echo "Upgrading pip..."
pip install --upgrade pip setuptools wheel

echo "Installing AutoCoder..."
if [ -f "pyproject.toml" ]; then
    pip install -e .
else
    pip install autocoder
fi

echo "Installing Playwright browsers..."
playwright install chromium

echo "Creating launcher script..."
cat > "${BIN_DIR}/autocoder" << 'EOF'
#!/bin/bash
source "${HOME}/.autocoder/venv/bin/activate"
exec python -m autocoder.cli.main "$@"
EOF

chmod +x "${BIN_DIR}/autocoder"

cat > "${BIN_DIR}/autocoder-server" << 'EOF'
#!/bin/bash
source "${HOME}/.autocoder/venv/bin/activate"
exec python -m autocoder.server.main "$@"
EOF

chmod +x "${BIN_DIR}/autocoder-server"

if [[ ":$PATH:" != *":${BIN_DIR}:"* ]]; then
    echo ""
    echo "========================================="
    echo "  Add to your PATH"
    echo "========================================="
    echo ""
    echo "Add the following line to your ~/.bashrc or ~/.zshrc:"
    echo ""
    echo "  export PATH=\"\${HOME}/.local/bin:\${PATH}\""
    echo ""
fi

echo ""
echo "========================================="
echo "  Installation Complete!"
echo "========================================="
echo ""
echo "AutoCoder has been installed successfully!"
echo ""
echo "Next steps:"
echo "  1. Install Ollama: https://ollama.ai"
echo "  2. Pull a model: ollama pull qwen2.5-coder:7b"
echo "  3. Run setup: autocoder setup"
echo "  4. Start coding: autocoder generate 'your task'"
echo ""
echo "For more information, visit: https://docs.autocoder.dev"
echo ""
