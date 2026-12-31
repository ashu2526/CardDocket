#!/usr/bin/env bash
# Starts an emulator, installs the app and runs its tests. Used by the android workflow.
# usage: emulator.sh <system image> <folder with the two apk files> <folder for screenshots>
set -euo pipefail
image=$1 apks=$2 shots=$3
export PATH="$ANDROID_HOME/cmdline-tools/latest/bin:$ANDROID_HOME/platform-tools:$ANDROID_HOME/emulator:$PATH"
mkdir -p "$shots"
set +o pipefail
yes | sdkmanager "platform-tools" "emulator" "$image" >/dev/null
set -o pipefail
echo no | avdmanager create avd -n phone -k "$image" -d pixel_7 --force >/dev/null
emulator -avd phone -no-window -gpu swiftshader_indirect -noaudio -no-boot-anim -no-snapshot -camera-back none >/tmp/emulator.log 2>&1 &
timeout 420 sh -c 'adb wait-for-device; until [ "$(adb shell getprop sys.boot_completed 2>/dev/null | tr -d "\r")" = 1 ]; do sleep 3; done'
adb shell settings put secure show_ime_with_hard_keyboard 1
echo "Android $(adb shell getprop ro.build.version.release), API $(adb shell getprop ro.build.version.sdk), page size $(adb shell getconf PAGE_SIZE)"
adb install -r "$apks/app-release.apk"
adb install -r "$apks/app-release-androidTest.apk"
bad=0
try() {
  out=$(timeout 900 adb shell am instrument -w -e class "app.carddocket.PhoneTest#$1" -e mode "$2" app.carddocket.test/androidx.test.runner.AndroidJUnitRunner 2>&1) || true
  echo "$out"
  grep -q '^OK (1 test)' <<<"$out" || { echo "::error::$1 ($2) did not pass"; bad=1; }
}
try checks light
adb shell pm clear app.carddocket >/dev/null
try screens light
adb shell cmd uimode night yes
adb shell am force-stop app.carddocket
try screens dark
adb pull /sdcard/Android/data/app.carddocket/files/. "$shots" || true

# the lock: with a PIN on the phone and the lock on, the cards stay covered
adb shell locksettings set-pin 1234 || true
adb shell am force-stop app.carddocket
adb logcat -d -v brief '*:E' | grep -iE "carddocket|python|chromium" | tail -40 || true
ls -l "$shots"
exit $bad
