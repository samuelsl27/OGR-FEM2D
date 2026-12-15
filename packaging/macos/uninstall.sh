#!/bin/sh
# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
# Uninstall OGR FEM2D from macOS (spec 032 RF-13): the app and the Installer's
# receipt. macOS has no uninstaller for packages; this is it. The user's
# settings (~/Library/Preferences) and projects are not touched.
#
#   sudo "/Applications/OGR FEM2D.app/Contents/Resources/uninstall.sh"
set -e
APP="/Applications/OGR FEM2D.app"
if [ "$(id -u)" -ne 0 ]; then
    echo "Run it with sudo: sudo \"$APP/Contents/Resources/uninstall.sh\"" >&2
    exit 1
fi
# Launch Services forgets the .ogrfem2d association with the app
LSREGISTER=/System/Library/Frameworks/CoreServices.framework/Frameworks/LaunchServices.framework/Support/lsregister
if [ -x "$LSREGISTER" ] && [ -d "$APP" ]; then
    "$LSREGISTER" -u "$APP" || true
fi
rm -rf "$APP"
pkgutil --forget org.opengeorock.fem2d > /dev/null 2>&1 || true
echo "OGR FEM2D uninstalled."
