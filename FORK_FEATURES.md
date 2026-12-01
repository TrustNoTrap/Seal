# Fork features

This fork of [Seal](https://github.com/JunkFood02/Seal) adds:

## QR code link scanner

- A **Scan QR code** action is available in the new-task URL sheet, both as a chip and as a
  trailing icon in the link field.
- Scanning uses CameraX and ZXing locally on the device. No network request or Google Play
  Services dependency is involved.
- The first `http(s)` URL found in the QR payload is placed in the link field.
- The camera permission is requested only when the scanner is opened. If it is permanently
  denied, the scanner offers a shortcut to the app settings.

## Higher quality downloads

- **8K (4320p)** is now available in the video-quality picker.
- The **Best quality** option now sorts by resolution first, so the highest-resolution stream
  wins instead of whichever codec happened to be preferred.
- New **Prefer HDR video** and **Prefer high frame rate** options append `hdr:12` and `fps` to
  yt-dlp's format sorter, so HDR/HLG and high-FPS streams win among equal resolutions. They are
  available in both the global format settings and the quick preset editor.
- The preset summary shows the selected HDR/high-frame-rate preferences.

## Build

```sh
./gradlew :app:assembleGenericDebug
```

For a signed, minified release build, see [RELEASE.md](RELEASE.md).

> **Note:** KSP (used by Room) currently rejects project paths that contain spaces. Build from a
> directory whose full path has no spaces.

The QR scanner requires the `CAMERA` permission, which is declared in the manifest and requested
at runtime. The camera feature is optional (`android:required="false"`), so the app still installs
on devices without a camera.

The format sorter is covered by `app/src/test/java/com/junkfood/seal/FormatSorterTest.kt`:

```sh
./gradlew :app:testGenericDebugUnitTest
```
