# Mudline export templates

This unofficial branch builds on [Godot 4.8-stable](https://github.com/godotengine/godot/tree/4.8-stable)
(`6b1d9928daae3867beddb1110a99468b4b09cf34`). It contains the engine changes for Mudline.
The game, assets and prebuilt binaries are distributed separately.

Keep using the standard Godot 4.8 editor. The Mudline-specific changes are off by default.
Build with `mudline=yes` for a release template with GDScript and threads enabled.
No additional patch script is needed. Select the resulting template in the
platform's **Custom Template → Release** field before exporting a release build.

## macOS

Run from the repository root on macOS with Xcode and SCons installed.
Set `MOLTENVK` to the path of the static `MoltenVK.xcframework` for the Intel build.

```sh
scons platform=macos target=template_release arch=arm64 vulkan=no lto=none debug_symbols=no mudline=yes
scons platform=macos target=template_release arch=x86_64 vulkan_sdk_path="$MOLTENVK" lto=none debug_symbols=no mudline=yes
```

Godot 4.8 packages the two architectures separately. Use the 4.8 macOS
template as a base and preserve both debug executables.

```sh
python3 - <<'PACKAGE'
from pathlib import Path
from zipfile import ZipFile

original = Path.home() / "Library/Application Support/Godot/export_templates/4.8.stable/macos.zip"
binaries = {
    f"macos_template.app/Contents/MacOS/godot_macos_release.{arch}":
        Path(f"bin/godot.macos.template_release.{arch}").read_bytes()
    for arch in ("arm64", "x86_64")
}
with ZipFile(original) as src:
    if not binaries.keys() <= set(src.namelist()):
        raise ValueError("Expected Godot 4.8 macOS templates")
    with ZipFile("bin/macos-mudline.zip", "w") as dst:
        for entry in src.infolist():
            dst.writestr(entry, binaries[entry.filename] if entry.filename in binaries else src.read(entry))
PACKAGE
```

Use `bin/macos-mudline.zip` for macOS export.

## Steam Deck and Linux

Build on x86-64 Linux with glibc, the usual Godot Linux build dependencies and
SCons. Keep the bundled SDL and the Vulkan and Wayland drivers enabled for the
corresponding changes.

```sh
scons platform=linuxbsd target=template_release arch=x86_64 lto=none debug_symbols=no mudline=yes
```

Use `bin/godot.linuxbsd.template_release.x86_64` for Linux export.

## Changes and diagnostics

- **Rendering** defaults to a separate thread on macOS and when `SteamDeck=1` on
  Linux. An explicit thread setting takes precedence. Use `--render-thread safe`
  to diagnose rendering issues. Texture updates snapshot image data for threaded
  uploads. The rendering device is rebound during shutdown.
- **Frame pacing** moves the 60 FPS wait ahead of processing in the active
  window. macOS uses a dispatch timer and avoids a second 60 FPS limit in Metal.
  The last wait in microseconds is available as the `_mudline_render_wait_us`
  metadata entry on ProjectSettings.
- **Memory** changes cover GDScript parser pages, startup parser cleanup, shader
  variant storage and reflection atlas buffers. The GDScript VM publishes cached
  operators using atomic synchronization.
- **macOS** drains a Metal autorelease pool on the render thread.
- **Linux** shares parsed Vulkan vertex shaders and bounds the Wayland event
  wait during shutdown. On Steam Deck, large Forward+ pipeline builds are
  serialized. The modified bundled SDL HIDAPI driver queues Deck controller
  watchdog and rumble reports on its output worker.
- Set `MUDLINE_PIPELINE_TRACE=1` to log Forward+ pipeline creation times.
  Unset the variable to disable tracing.

## Upstream patches

This branch includes four upstream changes after the stable tag in all builds.
They improve [moving instance updates](https://github.com/godotengine/godot/pull/126457),
[culling work distribution](https://github.com/godotengine/godot/pull/126477),
[MultiMesh fragment shaders](https://github.com/godotengine/godot/pull/126326)
and [volumetric fog history](https://github.com/godotengine/godot/pull/126338).
Use the original 4.8-stable tag for a stock comparison.
