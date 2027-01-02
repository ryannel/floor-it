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
# A multi-gigabyte export should not leave a second copy in each build
# directory. Keep an unrecognised or locally edited app for inspection.
retire=no
finish_release() {
    if [[ -d "$temp/previous.app" ]]; then
        if [[ ! -e 'Floor It.app' ]]; then
            mv "$temp/previous.app" 'Floor It.app' || return
        elif [[ "$retire" != yes ]]; then
            print -u2 "Previous application kept in $temp"
            return
        fi
    fi
    if [[ "$temp" == "$PWD"/target/release.?????? && ! -L "$temp" ]]; then
        rm -rf -- "$temp"
    fi
}
trap finish_release EXIT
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
    if [[ ! -L 'Floor It.app' && -x 'Floor It.app/Contents/MacOS/floor-it' ]] &&
        [[ "$(plutil -extract CFBundleIdentifier raw 'Floor It.app/Contents/Info.plist')" == 'org.thrum.sdk.floor-it' ]] &&
        codesign --verify --deep --strict 'Floor It.app'; then
        retire=yes
    fi
    mv 'Floor It.app' "$temp/previous.app"
fi
mv "$app" .
