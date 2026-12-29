#!/bin/bash
# Detection tests. These do not install anything and do not need hardware.
set -u
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SCRIPT="$ROOT/scripts/deploy.sh"
fail=0

run_case() {
  local name="$1"
  shift
  local output status
  set +e
  output="$("$@" 2>&1)"
  status=$?
  set -e
  printf '%s\n' "$output" > "/tmp/circle-deploy-$name.txt"
  printf '%s' "$status" > "/tmp/circle-deploy-$name.status"
}

expect_status() {
  local name="$1"
  local want="$2"
  local got
  got="$(cat "/tmp/circle-deploy-$name.status")"
  if [ "$got" != "$want" ]; then
    echo "FAIL $name: status $got, expected $want"
    cat "/tmp/circle-deploy-$name.txt"
    fail=1
  else
    echo "PASS $name status $want"
  fi
}

expect_text() {
  local name="$1"
  local needle="$2"
  if ! grep -F -q "$needle" "/tmp/circle-deploy-$name.txt"; then
    echo "FAIL $name: missing text: $needle"
    cat "/tmp/circle-deploy-$name.txt"
    fail=1
  else
    echo "PASS $name text"
  fi
}

run_case linux env CIRCLE_UNAME=Linux "$SCRIPT"
expect_status linux 2
expect_text linux "os: Linux"
expect_text linux "unknown environment"

run_case unknown_target env CIRCLE_UNAME=Darwin "$SCRIPT" watch
expect_status unknown_target 2
expect_text unknown_target "unknown target"

tmpdir="$(mktemp -d)"
mkdir -p "$tmpdir/apps"
run_case badge_auto env CIRCLE_UNAME=Darwin CIRCLE_BADGE_VOLUME="$tmpdir" CIRCLE_USB_TEXT=Tufty2350 "$SCRIPT"
expect_status badge_auto 0
expect_text badge_auto "Chosen path: badge"
expect_text badge_auto "Copied the circle app"
if [ ! -f "$tmpdir/apps/circle/__init__.py" ]; then
  echo "FAIL badge_auto: app was not copied"
  fail=1
else
  echo "PASS badge_auto copied app"
fi

run_case badge_no_disk env CIRCLE_UNAME=Darwin CIRCLE_USB_TEXT=Tufty2350 "$SCRIPT" badge
expect_status badge_no_disk 3
expect_text badge_no_disk "double-tap RESET"

run_case both env CIRCLE_UNAME=Darwin CIRCLE_BADGE_VOLUME="$tmpdir" CIRCLE_IPHONE_NAME="iPhone Air" "$SCRIPT"
expect_status both 2
expect_text both "both attached"

run_case iphone_unsigned env CIRCLE_UNAME=Darwin CIRCLE_IPHONE_NAME="iPhone Air" "$SCRIPT" iphone
# On this Linux test host xcodebuild is absent, so the script stops before claiming an install.
expect_status iphone_unsigned 3
expect_text iphone_unsigned "One manual step"

rm -rf "$tmpdir"
exit "$fail"
