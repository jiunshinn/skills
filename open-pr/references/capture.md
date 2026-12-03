# Capture reference — Android emulator · iOS simulator · web

Generic commands. The project profile (`.agents/open-pr.md`) gives the real module paths, IDs, launch arguments and pitfalls. When the two differ, the profile wins.

## Common rules

- **Capture from the committed branch.** Uncommitted changes appear on screen but not in the PR.
- **Do not trust the first capture of a default debug build.** Check the profile's pitfall table first (login gates, signing, backend URLs).
- For ad screens, capture a **loaded test ad**. Do not upload a "loading" state.
- For platform parity, put two images of similar frame width under one sub-heading.

## Android

```bash
adb devices                                   # pick the emulator serial, e.g. emulator-5554
ANDROID_SERIAL=<serial> ./gradlew :<app-module>:installDebug
adb -s <serial> shell am start -n <applicationId>/<launch activity>
adb -s <serial> exec-out screencap -p > media/android-home.png
adb -s <serial> shell screenrecord --time-limit 15 /sdcard/flow.mp4 && adb -s <serial> pull /sdcard/flow.mp4 media/android-flow.mp4
```

- **Pin every command to the emulator serial** (`adb -s <serial>`, and `ANDROID_SERIAL=<serial>` for Gradle), even when only one device is attached: that one device can be the user's phone. Pass the serial on each command, because agent shells often do not keep exported variables between commands.
- Dark mode: `adb -s <serial> shell "cmd uimode night yes|no"`.
- Navigate with `adb -s <serial> shell input tap <x> <y>`, `input swipe …`, `input text …`. Find coordinates with `adb -s <serial> shell uiautomator dump /sdcard/ui.xml && adb -s <serial> pull /sdcard/ui.xml`.
- Never use a physical device that the user did not name.

## iOS

```bash
xcrun simctl list devices available            # pick a UDID
xcrun simctl boot <udid> 2>/dev/null; xcrun simctl bootstatus <udid> -b
xcodebuild -project <App>.xcodeproj -scheme <Scheme> \
  -destination 'generic/platform=iOS Simulator' -derivedDataPath build build
xcrun simctl install <udid> build/Build/Products/Debug-iphonesimulator/<App>.app
xcrun simctl launch <udid> <bundle id> <launch arguments>
xcrun simctl io <udid> screenshot media/ios-home.png
```

To record a video: `recordVideo` runs until it gets SIGINT (Ctrl+C), and an agent cannot press Ctrl+C. Start it in the background, drive the flow, then send SIGINT. SIGINT lets simctl finish the file; a tool timeout or `kill -9` leaves a broken `.mov`. Keep the PID in a file, because agent shells often do not keep variables between commands. If your shell tool has a background mode, you can use it instead of `&`.

```bash
xcrun simctl io <udid> recordVideo --force media/ios-flow.mov > check/rec.log 2>&1 & echo $! > check/rec.pid
# ... drive the flow ...
kill -INT "$(cat check/rec.pid)"
while kill -0 "$(cat check/rec.pid)" 2>/dev/null; do sleep 0.5; done   # wait until the file is written
```

- Appearance: `xcrun simctl ui <udid> appearance light|dark`.
- If the project uses XcodeGen or Tuist, generate the project first.
- Keep code signing on for simulator builds when the app uses the keychain. `CODE_SIGNING_ALLOWED=NO` breaks keychain access.
- If `simctl launch` hangs, shut down the simulator and boot it again.

## Web

Start the dev server (profile `Web` section), then capture with a headless browser:

```bash
npx --no playwright screenshot --viewport-size=1280,800 --wait-for-timeout=2000 http://localhost:3000/<route> media/web-page.png
```

`--no` makes npx fail when Playwright is missing. Without it, npx installs packages without asking when stdin is not a terminal, as in agent shells. If the command fails, ask the user before you install Playwright and its browsers.

For a flow, write a short Playwright script with `recordVideo` in the browser context. Save the video in `media/`.

## Video frame sheets (for step 5)

You cannot play a video. Extract 10 frames spread over the full video, plus the last frame, and read them:

```bash
dur=$(ffprobe -v error -show_entries format=duration -of csv=p=0 media/flow.mp4)
ffmpeg -loglevel error -y -i media/flow.mp4 -vf "fps=10/$dur,scale=360:-1,tile=5x2" -frames:v 1 check/flow-sheet.png
ffmpeg -loglevel error -y -sseof -0.5 -i media/flow.mp4 -update 1 -frames:v 1 check/flow-last.png
```

`fps=10/$dur` spreads the 10 tiles over the whole video. A fixed `fps=1` fills the 5×2 sheet in the first 10 seconds and never shows the end. `-y` overwrites an old sheet. Without it, ffmpeg asks before it overwrites a file, and in an agent shell it can wait for an answer or stop.

## Layout in the body

- Large device frames shrink to the body width. Crop unrelated status bars and home indicators.
- GitHub accepts `.mov` and `.mp4` attachments. A video renders as a player only when it stands alone on a line.
- Image references inside tables are not always replaced by upload URLs. List images one by one.
