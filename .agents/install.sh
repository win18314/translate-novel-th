#!/usr/bin/env bash
set -euo pipefail

CALIBRE_VERSION="9.21.0"

install_linux() {
  local sudo_cmd=""
  if [ "$(id -u)" -ne 0 ]; then
    sudo_cmd="sudo"
  fi

  local packages=(
    python3
    pandoc
    fonts-thai-tlwg
    python3-bs4
    poppler-utils
    xz-utils
    curl
    libasound2t64
    libdrm2
    libegl1
    libfontconfig1
    libfreetype6
    libgbm1
    libglx0
    libnspr4
    libnss3
    libopengl0
    libx11-xcb1
    libxcb-cursor0
    libxcb-dri3-0
    libxcb-icccm4
    libxcb-image0
    libxcb-keysyms1
    libxcb-randr0
    libxcb-render-util0
    libxcb-shape0
    libxcb-shm0
    libxcb-sync1
    libxcb-xfixes0
    libxcb-xinerama0
    libxcb-xkb1
    libxcomposite1
    libxdamage1
    libxkbcommon0
    libxkbcommon-x11-0
    libxkbfile1
    libxrandr2
    libxtst6
  )

  local missing=()
  for pkg in "${packages[@]}"; do
    if ! dpkg-query -W -f='${Status}' "$pkg" 2>/dev/null | grep -qx 'install ok installed'; then
      missing+=("$pkg")
    fi
  done

  if [ "${#missing[@]}" -gt 0 ]; then
    $sudo_cmd apt-get update
    $sudo_cmd env DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends "${missing[@]}"
  fi

  # Install official Calibre binary into ~/.local/opt/calibre rather than
  # Ubuntu 24.04's apt calibre 7.6.0 package, which fails EPUB 3 export on
  # Python 3.12 with a TypeError in calibre/ebooks/oeb/polish/container.py.
  local calibre_dir="$HOME/.local/opt/calibre"
  local calibre_bin="$HOME/.local/bin/ebook-convert"
  mkdir -p "$HOME/.local/bin"

  if ! [ -x "$calibre_bin" ] || ! "$calibre_bin" --version 2>/dev/null | grep -Fq "calibre ${CALIBRE_VERSION}"; then
    local arch
    case "$(uname -m)" in
      x86_64|amd64) arch="x86_64" ;;
      aarch64|arm64) arch="arm64" ;;
      *)
        echo "Unsupported Linux architecture for official Calibre binary: $(uname -m)" >&2
        exit 1
        ;;
    esac

    local tmpdir
    tmpdir="$(mktemp -d)"
    local archive="calibre-${CALIBRE_VERSION}-${arch}.txz"
    local url="https://github.com/kovidgoyal/calibre/releases/download/v${CALIBRE_VERSION}/${archive}"
    if ! curl -fsSL "$url" -o "$tmpdir/$archive"; then
      rm -rf "$tmpdir"
      exit 1
    fi

    rm -rf "$calibre_dir"
    mkdir -p "$calibre_dir"
    tar -xJf "$tmpdir/$archive" -C "$calibre_dir"
    rm -rf "$tmpdir"
    ln -sfn "$calibre_dir/ebook-convert" "$calibre_bin"
  fi

  # Persist ~/.local/bin in ~/.bashrc for non-interactive bash shells too.
  if [ -f "$HOME/.bashrc" ]; then
    sed -i '/case \$- in/,/esac/d' "$HOME/.bashrc" 2>/dev/null || true
  fi
  local path_line='export PATH="$HOME/.local/bin:$PATH"'
  grep -qxF "$path_line" "$HOME/.bashrc" 2>/dev/null || echo "$path_line" >> "$HOME/.bashrc"
  export PATH="$HOME/.local/bin:$PATH"
}

install_macos() {
  if ! command -v pandoc >/dev/null 2>&1; then
    brew install pandoc
  fi
  if ! command -v ebook-convert >/dev/null 2>&1 && [ ! -x "/Applications/calibre.app/Contents/MacOS/ebook-convert" ]; then
    brew install --cask calibre
  fi
}

case "$(uname -s)" in
  Linux)
    install_linux
    ;;
  Darwin)
    install_macos
    ;;
  *)
    echo "Unsupported OS: $(uname -s). translate-novel-th supports macOS and Linux (or WSL)." >&2
    exit 1
    ;;
esac

python3 --version
pandoc --version | head -n 1
ebook-convert --version
