#!/usr/bin/env bash
set -euo pipefail

# ============================================================
# tbcalc install script
# ============================================================
# - Detects macOS or Linux
# - Installs Homebrew on macOS (if missing), used for pipx
# - Installs pipx (if missing)
# - PDFs use the bundled Typst package and font: no TeX or font install
# - Installs tbcalc globally so `tbcalc` works anywhere
# ============================================================

GITHUB_REPO="zachbanks/tbweightcalc"   # ← your GitHub repo
PACKAGE_NAME="tbweightcalc"            # must match [project.name] in pyproject.toml

echo "==> Detecting operating system..."
OS="$(uname -s)"
case "$OS" in
  Darwin)
    PLATFORM="macos"
    echo "   ✔ macOS detected"
    ;;
  Linux)
    PLATFORM="linux"
    echo "   ✔ Linux detected"
    ;;
  *)
    echo "❌ ERROR: Unsupported OS: $OS"
    echo "   This installer supports macOS and Debian/Ubuntu Linux."
    exit 1
    ;;
esac

command_exists() {
  command -v "$1" >/dev/null 2>&1
}

# ------------------------------------------------------------
# macOS: ensure Homebrew
# ------------------------------------------------------------
if [ "$PLATFORM" = "macos" ]; then
  if ! command_exists brew; then
    echo "==> Homebrew not found. Installing..."
    /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
    echo "==> Homebrew installed. You may need to restart your terminal after this script."
  else
    echo "==> ✔ Homebrew already installed."
  fi
fi

# ------------------------------------------------------------
# Install pipx if missing
# ------------------------------------------------------------
if ! command_exists pipx; then
  echo "==> pipx not found. Installing..."

  if [ "$PLATFORM" = "macos" ] && command_exists brew; then
    brew install pipx
    pipx ensurepath || true
  else
    if command_exists python3; then
      python3 -m pip install --user pipx
      python3 -m pipx ensurepath || true
    else
      echo "❌ ERROR: python3 not found. Please install Python 3.10+ first."
      exit 1
    fi
  fi
else
  echo "==> ✔ pipx already installed."
fi

echo "==> pipx version: $(pipx --version)"

# ------------------------------------------------------------
# Install or upgrade tbcalc via pipx
# ------------------------------------------------------------
echo "==> Installing tbcalc from GitHub: ${GITHUB_REPO}"
PIPX_URL="git+https://github.com/${GITHUB_REPO}.git"

if pipx list 2>/dev/null | grep -q "${PACKAGE_NAME}"; then
  echo "==> Package already installed — upgrading..."
  pipx install --force "${PIPX_URL}"
else
  pipx install "${PIPX_URL}"
fi

echo ""
echo "============================================================"
echo "🎉 Installation complete!"
echo ""
echo "Run tbcalc with:"
echo "    tbcalc -h"
echo ""
echo "If 'tbcalc' is not found, restart your terminal or run:"
echo "    python3 -m pipx ensurepath"
echo "============================================================"
