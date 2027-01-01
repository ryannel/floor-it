#!/bin/zsh
set -euo pipefail
cd -P -- "${0:A:h}/.."
export THRUM_OFFLINE=1 THRUM_HOME="$PWD/.thrum"
if [[ "${1:-}" != "--from-export" ]]; then
    ../../thrum-studio/engine/target/debug/thrum export --mac --out export
fi
mkdir -p target
temp="$(mktemp -d "$PWD/target/release.XXXXXX")"
app="$temp/Floor It.app"
ditto 'export/floor-it.app' "$app"
swift tools/icon.swift "$temp/FloorIt.iconset"
iconutil -c icns "$temp/FloorIt.iconset" -o "$app/Contents/Resources/FloorIt.icns"
cp LICENSE ROBOTO-LICENSE.txt THRUM-*-LICENSE.txt README.md "$app/Contents/Resources/"
plist="$app/Contents/Info.plist"
plutil -replace CFBundleDisplayName -string "Floor It" "$plist"
plutil -replace CFBundleName -string "Floor It" "$plist"
version=$(python3 -c 'import tomllib; print(tomllib.load(open("Cargo.toml", "rb"))["package"]["version"])')
plutil -replace CFBundleShortVersionString -string "$version" "$plist"
plutil -replace CFBundleVersion -string "${version#0.}" "$plist"
plutil -insert CFBundleIconFile -string FloorIt.icns "$plist"
codesign --force --sign - "$app"
codesign --verify --deep --strict "$app"
if [[ -d 'Floor It.app' ]]; then
    mv 'Floor It.app' "$temp/previous.app"
fi
mv "$app" .
