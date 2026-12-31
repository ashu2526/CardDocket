#!/usr/bin/env bash
# Starts an emulator, installs the app and runs its tests. Used by the android workflow.
# usage: emulator.sh <system image> <folder with the two apk files> <folder for screenshots>
set -euo pipefail
image=$1 apks=$2 shots=$3
export PATH="$ANDROID_HOME/cmdline-tools/latest/bin:$ANDROID_HOME/platform-tools:$ANDROID_HOME/emulator:$PATH"
export ANDROID_AVD_HOME="$HOME/.android/avd"   # avdmanager and emulator look in different places otherwise
mkdir -p "$shots" "$ANDROID_AVD_HOME"
# GitHub shows these lines on the page of the run
note() { local m=${2//%/%25}; echo "::$1::${m//$'\n'/%0A}"; }
set +o pipefail
yes | sdkmanager "platform-tools" "emulator" "$image" >/dev/null
set -o pipefail
echo no | avdmanager create avd -n phone -k "$image" -d pixel_7 --force >/dev/null
emulator -avd phone -no-window -gpu swiftshader_indirect -noaudio -no-boot-anim -no-snapshot -camera-back none >/tmp/emulator.log 2>&1 &
timeout 420 sh -c 'adb wait-for-device; until [ "$(adb shell getprop sys.boot_completed 2>/dev/null | tr -d "\r")" = 1 ]; do sleep 3; done' || {
  note error "The emulator did not start: $(tail -c 2500 /tmp/emulator.log) $(avdmanager list avd | tail -c 400) $(adb devices)"
  exit 1
}
adb shell settings put secure show_ime_with_hard_keyboard 1
what="Android $(adb shell getprop ro.build.version.release | tr -d "\r"), page size $(adb shell getconf PAGE_SIZE | tr -d "\r")"
adb install -r "$apks/app-release.apk"
adb install -r "$apks/app-release-androidTest.apk"
bad=0
try() {
  out=$(timeout 900 adb shell am instrument -w -e class "app.carddocket.PhoneTest#$1" -e mode "$2" app.carddocket.test/androidx.test.runner.AndroidJUnitRunner 2>&1) || true
  echo "$out"
  facts=$(grep -aE '^FACTS|^Ran [0-9]+ tests' <<<"$out" | tr -d '\r') || true
  if grep -q '^OK (1 test)' <<<"$out"; then note notice "$1 ($2) passed on $what
$facts"
  else
    note error "$1 ($2) did not pass on $what
$(tr -d '\r' <<<"$out" | grep -avE '^\s+at (java|android|androidx|org\.junit|com\.android)' | tail -c 3500)
$(adb logcat -d -b crash | tail -30 | tail -c 1500)"
    bad=1
  fi
}
try checks light
adb shell pm clear app.carddocket >/dev/null
try screens light
adb shell cmd uimode night yes
adb shell am force-stop app.carddocket
try screens dark
adb shell locksettings set-pin 1234
adb shell am force-stop app.carddocket
try lock dark
adb pull /sdcard/Android/data/app.carddocket/files/. "$shots" || true
adb logcat -d -v brief '*:E' | grep -iE "carddocket|python|chromium" | tail -40 || true
ls -l "$shots"
exit $bad
