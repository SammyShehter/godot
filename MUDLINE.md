# Mudline export templates

This unofficial branch builds on [Godot 4.7.2-stable](https://github.com/godotengine/godot/tree/4.7.2-stable)
(`ed1daf0bf001b61586d9930840f2f1394092c079`). It contains the engine changes for Mudline.
The game, assets and prebuilt binaries are distributed separately.

Keep using the standard Godot 4.7.2 editor. The changes are off by default.
Build with `mudline=yes` for a release template with GDScript and threads enabled.
No additional patch script is needed. Select the resulting template in the
platform's **Custom Template → Release** field before exporting a release build.

## macOS

Run from the repository root on macOS with Xcode and SCons installed.
Set `MOLTENVK` to the path of the static `MoltenVK.xcframework` for the Intel build.

```sh
scons platform=macos target=template_release arch=arm64 vulkan=no lto=none debug_symbols=no mudline=yes
scons platform=macos target=template_release arch=x86_64 vulkan_sdk_path="$MOLTENVK" lto=none debug_symbols=no mudline=yes
lipo -create bin/godot.macos.template_release.arm64 bin/godot.macos.template_release.x86_64 \
    -output bin/godot_macos_release.universal
```

Copy the installed 4.7.2 macOS template archive and replace its universal release
executable. Keep the bundle structure, file modes and other archive entries intact.

```sh
python3 - <<'PY'
from pathlib import Path
from zipfile import ZipFile

original = Path.home() / "Library/Application Support/Godot/export_templates/4.7.2.stable/macos.zip"
slot = "macos_template.app/Contents/MacOS/godot_macos_release.universal"
binary = Path("bin/godot_macos_release.universal").read_bytes()
with ZipFile(original) as src:
    src.getinfo(slot)
    with ZipFile("bin/macos-mudline.zip", "w") as dst:
        for entry in src.infolist():
            dst.writestr(entry, binary if entry.filename == slot else src.read(entry))
PY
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

For an unmodified comparison, rebuild from the same source with `mudline=no`.
Keep the upstream tag as the baseline when reviewing or porting the changes.
