#!/bin/bash
# One deploy entry point for circle.
# The MacBook is the host for every path. A Tufty is a USB badge, not a Linux computer.
# An iPhone install is a development install. Signing and trust can still need the user.

set -u

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
TARGET="${1:-auto}"

uname_s="${CIRCLE_UNAME:-$(uname -s)}"
detected_os="$uname_s"
detected_badge="no"
detected_badge_volume=""
detected_badge_usb="no"
detected_iphone="no"
detected_iphone_name=""
notes=()

say() { printf '%s\n' "$*"; }

print_detection() {
  say "Detected environment:"
  say "  os: $detected_os"
  say "  tufty badge volume: ${detected_badge_volume:-none}"
  say "  tufty badge usb: $detected_badge_usb"
  say "  iphone: ${detected_iphone_name:-none}"
  if [ "${#notes[@]}" -gt 0 ]; then
    local note
    for note in "${notes[@]}"; do
      say "  note: $note"
    done
  fi
}

refuse() {
  print_detection
  say "Refusing to deploy: $*"
  exit 2
}

find_badge_volume() {
  if [ -n "${CIRCLE_BADGE_VOLUME:-}" ]; then
    if [ -d "$CIRCLE_BADGE_VOLUME" ]; then
      detected_badge="yes"
      detected_badge_volume="$CIRCLE_BADGE_VOLUME"
    fi
    return
  fi
  local candidate
  for candidate in /Volumes/Tufty2350 /Volumes/TUFTY /Volumes/Tufty /Volumes/BADGEWARE; do
    if [ -d "$candidate/apps" ] || [ -d "$candidate" ]; then
      detected_badge="yes"
      detected_badge_volume="$candidate"
      return
    fi
  done
}

find_badge_usb() {
  if [ -n "${CIRCLE_USB_TEXT:-}" ]; then
    case "$CIRCLE_USB_TEXT" in
      *Tufty*|*TUFTY*|*RP2350*|*Badgeware*) detected_badge_usb="yes"; detected_badge="yes" ;;
    esac
    return
  fi
  if command -v system_profiler >/dev/null 2>&1; then
    local usb
    usb="$(system_profiler SPUSBDataType 2>/dev/null || true)"
    case "$usb" in
      *Tufty*|*TUFTY*|*RP2350*|*Badgeware*) detected_badge_usb="yes"; detected_badge="yes" ;;
    esac
  fi
}

find_iphone() {
  if [ -n "${CIRCLE_IPHONE_NAME:-}" ]; then
    detected_iphone="yes"
    detected_iphone_name="$CIRCLE_IPHONE_NAME"
    return
  fi
  if command -v xcrun >/dev/null 2>&1; then
    local listing line ident
    listing="$(xcrun devicectl list devices 2>/dev/null || true)"
    case "$listing" in
      *iPhone*)
        detected_iphone="yes"
        detected_iphone_name="iPhone"
        while IFS= read -r line; do
          case "$line" in
            *iPhone*)
              ident="$(printf '%s\n' "$line" | awk '{print $NF}')"
              if [ -n "$ident" ]; then
                detected_iphone_name="$ident"
              fi
              return
              ;;
          esac
        done <<EOF
$listing
EOF
        return
        ;;
    esac
  fi
  if command -v system_profiler >/dev/null 2>&1; then
    local usb
    usb="$(system_profiler SPUSBDataType 2>/dev/null || true)"
    case "$usb" in
      *iPhone*)
        detected_iphone="yes"
        detected_iphone_name="iPhone"
        ;;
    esac
  fi
}

choose_target() {
  if [ "$TARGET" != "auto" ]; then
    printf '%s\n' "$TARGET"
    return
  fi
  if [ "$detected_badge" = "yes" ] && [ "$detected_iphone" = "yes" ]; then
    printf '%s\n' "ambiguous"
    return
  fi
  if [ "$detected_badge" = "yes" ]; then
    printf '%s\n' "badge"
    return
  fi
  if [ "$detected_iphone" = "yes" ]; then
    printf '%s\n' "iphone"
    return
  fi
  printf '%s\n' "mac"
}

mac_dependencies_ready() {
  if ! command -v xcodebuild >/dev/null 2>&1; then
    return 1
  fi
  if ! xcodebuild -version >/dev/null 2>&1; then
    return 1
  fi
  return 0
}

install_mac() {
  say "Mac path: install dependencies, build CircleMac, and start the user launch agent."
  if ! mac_dependencies_ready; then
    print_detection
    say "Stopped. One manual step: install Xcode and its command-line tools, then run this script again."
    exit 3
  fi
  local derived="$ROOT/macos/build"
  local app_src=""
  xcodebuild -project "$ROOT/macos/CircleMac.xcodeproj" -scheme CircleMac -configuration Release -derivedDataPath "$derived" build
  app_src="$(find "$derived" -name CircleMac.app -type d | head -n 1)"
  if [ -z "$app_src" ]; then
    refuse "CircleMac.app was not produced"
  fi
  mkdir -p "$HOME/Applications"
  rm -rf "$HOME/Applications/CircleMac.app"
  cp -R "$app_src" "$HOME/Applications/CircleMac.app"
  mkdir -p "$HOME/Library/LaunchAgents"
  local plist="$HOME/Library/LaunchAgents/com.circle.mac.plist"
  sed "s#/Applications/CircleMac.app/Contents/MacOS/CircleMac#$HOME/Applications/CircleMac.app/Contents/MacOS/CircleMac#" \
    "$ROOT/macos/launchd/com.circle.mac.plist" > "$plist"
  local uid
  uid="$(id -u)"
  launchctl bootout "gui/$uid/com.circle.mac" >/dev/null 2>&1 || true
  launchctl bootstrap "gui/$uid" "$plist"
  launchctl kickstart -k "gui/$uid/com.circle.mac"
  say "Mac circle service is installed at $HOME/Applications/CircleMac.app and started."
  say "The Mac must stay logged in. Grant Bluetooth if macOS asks."
}

install_badge() {
  say "Badge path: copy the Badgeware app onto a Tufty in disk mode."
  if [ -z "$detected_badge_volume" ] || [ ! -d "$detected_badge_volume" ]; then
    print_detection
    if [ "$detected_badge_usb" = "yes" ]; then
      say "Stopped. One manual step: double-tap RESET on the badge so it mounts as a USB disk, then run this script again."
    else
      say "Stopped. One manual step: connect the Tufty 2350 over USB-C, double-tap RESET, then run this script again."
    fi
    exit 3
  fi
  if [ ! -d "$detected_badge_volume/apps" ]; then
    refuse "the mounted volume does not look like a Badgeware disk (no apps folder)"
  fi
  rm -rf "$detected_badge_volume/apps/circle"
  mkdir -p "$detected_badge_volume/apps/circle"
  cp "$ROOT/badge/apps/circle/"* "$detected_badge_volume/apps/circle/"
  say "Copied the circle app to $detected_badge_volume/apps/circle."
  say "Eject the disk, tap RESET, and open Circle from the badge menu. The script does not start the app."
}

signing_available() {
  if [ -n "${DEVELOPMENT_TEAM:-}" ]; then
    return 0
  fi
  if command -v security >/dev/null 2>&1; then
    if security find-identity -v -p codesigning 2>/dev/null | grep -q "Apple Development"; then
      return 0
    fi
  fi
  return 1
}

install_iphone() {
  say "iPhone path: build and install the development app when signing is available."
  if [ "$detected_iphone" != "yes" ]; then
    print_detection
    say "Stopped. One manual step: connect the iPhone Air over USB-C, unlock it, and tap Trust if asked."
    exit 3
  fi
  if ! mac_dependencies_ready; then
    print_detection
    say "Stopped. One manual step: install Xcode, then run this script again."
    exit 3
  fi
  if ! signing_available; then
    print_detection
    say "Stopped. One manual step: open ios/Circle.xcodeproj in Xcode, choose your development team, and run the app on the phone once."
    exit 3
  fi
  local derived="$ROOT/ios/build"
  local build_ok=0
  if [ -n "${DEVELOPMENT_TEAM:-}" ]; then
    if xcodebuild -project "$ROOT/ios/Circle.xcodeproj" -scheme Circle -configuration Debug -destination 'generic/platform=iOS' -derivedDataPath "$derived" -allowProvisioningUpdates DEVELOPMENT_TEAM="$DEVELOPMENT_TEAM" build; then
      build_ok=1
    fi
  else
    if xcodebuild -project "$ROOT/ios/Circle.xcodeproj" -scheme Circle -configuration Debug -destination 'generic/platform=iOS' -derivedDataPath "$derived" -allowProvisioningUpdates build; then
      build_ok=1
    fi
  fi
  if [ "$build_ok" -ne 1 ]; then
    print_detection
    say "Stopped. One manual step: open ios/Circle.xcodeproj in Xcode, choose your development team, and run the app on the phone once."
    exit 3
  fi
  local app
  app="$(find "$derived" -name Circle.app -type d | head -n 1)"
  if [ -z "$app" ]; then
    refuse "Circle.app was not produced"
  fi
  if ! xcrun devicectl device install app --device "$detected_iphone_name" "$app" >/dev/null 2>&1; then
    print_detection
    say "Stopped. One manual step: on the iPhone, trust this developer in Settings, then run this script again. This is not a silent install."
    exit 3
  fi
  say "The development app was copied to the phone."
  say "If iOS asks you to trust the developer, that step is still yours. The script does not claim a silent install."
}

if [ "$uname_s" != "Darwin" ]; then
  notes+=("circle deploy runs on the MacBook. This host is not macOS.")
  refuse "unknown environment"
fi

find_badge_volume
find_badge_usb
find_iphone

case "$TARGET" in
  auto|mac|badge|iphone) ;;
  *)
    refuse "unknown target '$TARGET'. Use mac, badge, iphone, or no argument."
    ;;
esac

chosen="$(choose_target)"
print_detection
say "Chosen path: $chosen"

case "$chosen" in
  mac) install_mac ;;
  badge) install_badge ;;
  iphone) install_iphone ;;
  ambiguous)
    say "Refusing to deploy: a Tufty and an iPhone are both attached. Run scripts/deploy.sh badge or scripts/deploy.sh iphone."
    exit 2
    ;;
  *)
    refuse "unknown environment"
    ;;
esac
