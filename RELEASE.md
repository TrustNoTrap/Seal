# Building a release APK

This document describes how to produce a signed, minified release build of this fork.

## Prerequisites

- **JDK 21** (the build uses `jvmToolchain(21)`).
- **Android SDK** with:
  - `platforms;android-35`
  - `build-tools;35.0.0`
  - `platform-tools`
- The SDK location must be available either through `ANDROID_HOME`/`ANDROID_SDK_ROOT` or a
  `local.properties` file in the repository root:

  ```properties
  sdk.dir=C:/Users/<you>/AppData/Local/Android/Sdk
  ```

> **Important:** KSP/Room currently fails when the project path contains spaces. Clone or copy the
> repository to a path without spaces (for example `C:\src\seal`) before building.

## Signing

`app/build.gradle.kts` reads signing settings from `keystore.properties` in the repository root.
The release keystore and its passwords are **not** committed (see `.gitignore`).

`keystore.properties` format:

```properties
storeFile=C:/path/to/release.jks
storePassword=<store password>
keyAlias=seal-release
keyPassword=<key password>
```

> **Back up `release.jks` and `keystore.properties` somewhere safe.** The key is required to ship
> updates to an installed app. If it is lost, users must uninstall and reinstall the app, and
> Play Store/F-Droid update channels cannot be continued.

For CI, provide the same values as repository secrets used by
`.github/workflows/release.yml`:

| Secret               | Value                                                        |
| -------------------- | ------------------------------------------------------------ |
| `SIGNING_KEY`        | Base64 encoding of `release.jks`                             |
| `ALIAS`              | `seal-release`                                               |
| `KEY_STORE_PASSWORD` | keystore password                                            |
| `KEY_PASSWORD`       | key password                                                 |

Generate the Base64 value locally with:

```powershell
[Convert]::ToBase64String([IO.File]::ReadAllBytes("release.jks"))
```

## Automated releases

`.github/workflows/release.yml` builds, verifies and publishes signed releases automatically.

- **Version bump on `main`** — when `currentVersion` changes and the matching `v<version>` tag does
  not exist yet, the workflow builds the APKs, creates the tag and publishes the release. Push the
  version bump to `main`; no manual tagging is required.
- **Tag push** — pushing an existing `v*` tag checks that it matches `Version.kt` and publishes
  that tag.
- **Manual run** — open **Actions → Release → Run workflow**. Enable `force` to re-publish a tag
  that already exists.

The workflow only publishes when the version is new, so ordinary commits to `main` do not create
duplicate releases. Versions containing `-alpha`, `-beta` or `-rc` are published as pre-releases;
stable versions are marked as the latest release.

It runs the unit tests and lint, builds all five APKs, verifies the v2 signature and 16 KB page
alignment, and embeds the SHA-256 hash of every APK in the release notes. There is no separate
checksum file.

The required repository secrets are listed in the table above. Never commit `release.jks` or
`keystore.properties`.

## Build

From the repository root:

```powershell
$env:JAVA_HOME = "C:\path\to\jdk-21"
$env:ANDROID_HOME = "C:\Users\<you>\AppData\Local\Android\Sdk"

# Unit tests
.\gradlew.bat :app:testGenericReleaseUnitTest

# Lint (should report 0 errors)
.\gradlew.bat :app:lintGenericRelease

# Signed, minified release APKs (all ABIs + universal)
.\gradlew.bat :app:assembleGenericRelease
```

On Linux/macOS use `./gradlew` instead of `.\gradlew.bat`.

## Output

APKs are written to:

```text
app/build/outputs/apk/generic/release/
```

| File                                                | Use                                      |
| --------------------------------------------------- | ---------------------------------------- |
| `Seal-<version>-generic-arm64-v8a-release.apk`    | Recommended for most modern devices      |
| `Seal-<version>-generic-armeabi-v7a-release.apk`  | 32-bit ARM devices                       |
| `Seal-<version>-generic-x86_64-release.apk`       | x86_64 emulators / ChromeOS              |
| `Seal-<version>-generic-x86-release.apk`          | 32-bit x86 emulators                     |
| `Seal-<version>-generic-universal-release.apk`    | Works on all ABIs (larger download)      |

To build a single-ABI APK without splits, set `ABI_FILTERS` in `gradle.properties` and add
`-PnoSplits`, for example:

```powershell
.\gradlew.bat :app:assembleGenericRelease -PnoSplits
```

## Verify the build

```powershell
$apk = "app/build/outputs/apk/generic/release/Seal-<version>-generic-arm64-v8a-release.apk"
& "$env:ANDROID_HOME\build-tools\35.0.0\apksigner.bat" verify --verbose --print-certs $apk
& "$env:ANDROID_HOME\build-tools\35.0.0\zipalign.exe" -c -v 4 $apk
& "$env:ANDROID_HOME\build-tools\35.0.0\aapt2.exe" dump badging $apk
```

A production build must report `Verifies` for at least the v2 signature scheme, the expected
`versionName`/`versionCode`, and must not be debuggable.

## Versioning

- `buildSrc/src/main/kotlin/Version.kt` defines `currentVersion`.
- `app/build.gradle.kts` checks that `defaultConfig.versionCode` equals
  `currentVersion.code`. Update both together when releasing.
- ABI-specific version codes are offset automatically (`arm64-v8a` = `+2`,
  `armeabi-v7a` = `+1`, etc.).

## Release checklist

1. Bump `currentVersion` and `defaultConfig.versionCode` together.
2. Update `CHANGELOG.md`.
3. Run unit tests and lint (both must pass).
4. Build `:app:assembleGenericRelease`.
5. Verify the APK signature, package name, version code and ABI.
6. Install and smoke-test on a physical device (QR scanner, a normal download, background
   download and notification actions).
7. Back up the signing key.
8. Attach the `arm64-v8a` (and, if needed, `universal`) APK to the release.

## Publishing caveats

- The upstream README states that derivatives may not use the **Seal** name for a downloader app.
  Rename the app and package (`applicationId`) before distributing it publicly.
- `applicationId` is `com.junkfood.seal`, which collides with the official Seal app. A fork
  cannot be installed alongside it and cannot be published to Google Play under that ID.
- The manifest requests `MANAGE_EXTERNAL_STORAGE` and `REQUEST_INSTALL_PACKAGES`. These are
  acceptable for F-Droid/sideloading, but Google Play requires a declared, approved use case.
