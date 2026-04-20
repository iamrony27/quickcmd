#!/bin/bash
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Quick CMD — .deb Package Builder
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
#
# Usage:   ./build-deb.sh
# Output:  build/quickcmd_1.2.0_all.deb
#
# The resulting .deb can be installed with:
#   sudo dpkg -i quickcmd_1.2.0_all.deb
#
# Or double-click it in the file manager.
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

set -euo pipefail

PACKAGE="quickcmd"
VERSION="2.0.0"
ARCH="all"
MAINTAINER="Quick CMD <quickcmd@example.com>"
DESCRIPTION="Modern one-click system toolkit for Linux Mint"
LONG_DESC=" A beautiful graphical application that provides one-click access\n to common Linux Mint system tasks: update, upgrade, cleanup,\n shutdown, restart, and system information — all with a modern,\n dark-themed interface and inline SVG icons."

# ── Resolve script directory ─────────────────────────────
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
BUILD_DIR="${SCRIPT_DIR}/build"
PKG_DIR="${BUILD_DIR}/${PACKAGE}_${VERSION}_${ARCH}"

echo "╔══════════════════════════════════════════════════╗"
echo "║   Quick CMD .deb Package Builder             ║"
echo "╚══════════════════════════════════════════════════╝"
echo ""

# ── Clean previous build ─────────────────────────────────
echo "→  Cleaning previous build..."
rm -rf "${PKG_DIR}"
rm -f  "${BUILD_DIR}/${PACKAGE}_${VERSION}_${ARCH}.deb"

# ── Create directory structure ────────────────────────────
echo "→  Creating package structure..."
mkdir -p "${PKG_DIR}/DEBIAN"
mkdir -p "${PKG_DIR}/usr/bin"
mkdir -p "${PKG_DIR}/usr/share/${PACKAGE}"
mkdir -p "${PKG_DIR}/usr/share/applications"
mkdir -p "${PKG_DIR}/usr/share/icons/hicolor/scalable/apps"

# ── DEBIAN/control ────────────────────────────────────────
echo "→  Writing control file..."
cat > "${PKG_DIR}/DEBIAN/control" << EOF
Package: ${PACKAGE}
Version: ${VERSION}
Section: admin
Priority: optional
Architecture: ${ARCH}
Depends: python3, python3-gi, gir1.2-gtk-3.0, gir1.2-gdkpixbuf-2.0, python3-gi-cairo
Maintainer: ${MAINTAINER}
Homepage: https://github.com/iamrony27/quickcmd
Description: ${DESCRIPTION}
$(echo -e "${LONG_DESC}")
EOF

# ── DEBIAN/postinst ───────────────────────────────────────
echo "→  Writing post-install script..."
cat > "${PKG_DIR}/DEBIAN/postinst" << 'POSTINST'
#!/bin/bash
set -e
# Make launcher executable
chmod +x /usr/bin/quickcmd
# Update icon cache
if command -v gtk-update-icon-cache >/dev/null 2>&1; then
    gtk-update-icon-cache -f /usr/share/icons/hicolor/ 2>/dev/null || true
fi
# Update desktop database
if command -v update-desktop-database >/dev/null 2>&1; then
    update-desktop-database /usr/share/applications/ 2>/dev/null || true
fi
echo ""
echo "╔══════════════════════════════════════════════════╗"
echo "║  ✓  Quick CMD installed successfully!        ║"
echo "║     Find it in: Menu → System → Quick CMD    ║"
echo "╚══════════════════════════════════════════════════╝"
echo ""
POSTINST
chmod 755 "${PKG_DIR}/DEBIAN/postinst"

# ── DEBIAN/postrm ─────────────────────────────────────────
echo "→  Writing post-remove script..."
cat > "${PKG_DIR}/DEBIAN/postrm" << 'POSTRM'
#!/bin/bash
set -e
if command -v gtk-update-icon-cache >/dev/null 2>&1; then
    gtk-update-icon-cache -f /usr/share/icons/hicolor/ 2>/dev/null || true
fi
if command -v update-desktop-database >/dev/null 2>&1; then
    update-desktop-database /usr/share/applications/ 2>/dev/null || true
fi
POSTRM
chmod 755 "${PKG_DIR}/DEBIAN/postrm"

# ── Copy application files ────────────────────────────────
echo "→  Copying application files..."
cp "${SCRIPT_DIR}/src/app.py"       "${PKG_DIR}/usr/share/${PACKAGE}/"
cp "${SCRIPT_DIR}/src/style.css"    "${PKG_DIR}/usr/share/${PACKAGE}/"

# ── Copy icon ─────────────────────────────────────────────
echo "→  Copying icon..."
cp "${SCRIPT_DIR}/data/quickcmd.svg" \
   "${PKG_DIR}/usr/share/icons/hicolor/scalable/apps/"

# ── Copy desktop entry ────────────────────────────────────
echo "→  Copying desktop entry..."
cp "${SCRIPT_DIR}/data/quickcmd.desktop" \
   "${PKG_DIR}/usr/share/applications/"

# ── Create launcher script ────────────────────────────────
echo "→  Creating launcher..."
cat > "${PKG_DIR}/usr/bin/quickcmd" << 'LAUNCHER'
#!/bin/bash
# Quick CMD Launcher
exec python3 /usr/share/quickcmd/app.py "$@"
LAUNCHER
chmod 755 "${PKG_DIR}/usr/bin/quickcmd"

# ── Set correct permissions ───────────────────────────────
echo "→  Setting permissions..."
find "${PKG_DIR}" -type d -exec chmod 755 {} \;
find "${PKG_DIR}/usr" -type f -exec chmod 644 {} \;
chmod 755 "${PKG_DIR}/usr/bin/quickcmd"
chmod 755 "${PKG_DIR}/DEBIAN/postinst"
chmod 755 "${PKG_DIR}/DEBIAN/postrm"

# ── Calculate installed size ──────────────────────────────
INSTALLED_SIZE=$(du -sk "${PKG_DIR}/usr" | cut -f1)
echo "Installed-Size: ${INSTALLED_SIZE}" >> "${PKG_DIR}/DEBIAN/control"

# ── Build the .deb ────────────────────────────────────────
echo "→  Building .deb package..."
dpkg-deb --root-owner-group --build "${PKG_DIR}"

DEB_FILE="${BUILD_DIR}/${PACKAGE}_${VERSION}_${ARCH}.deb"

echo ""
echo "╔══════════════════════════════════════════════════╗"
echo "║  ✓  Package built successfully!                  ║"
echo "╚══════════════════════════════════════════════════╝"
echo ""
echo "  File:  ${DEB_FILE}"
echo "  Size:  $(du -h "${DEB_FILE}" | cut -f1)"
echo ""
echo "  Install with:"
echo "    sudo dpkg -i ${DEB_FILE}"
echo ""
echo "  Or just double-click the .deb in your file manager!"
echo ""
