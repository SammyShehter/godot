# Mudline export templates

This unofficial branch builds on [Godot 4.7.2-stable](https://github.com/godotengine/godot/tree/4.7.2-stable)
(`ed1daf0bf001b61586d9930840f2f1394092c079`). It contains the engine changes for Mudline.
The game, assets and prebuilt binaries are distributed separately.

Projects using ordinary texture imports can keep the standard Godot 4.7.2
editor. For streamed imports, build both the editor and the release template
from the same revision of this fork.
Build with `mudline=yes` for a release template with GDScript and threads enabled.
No additional patch script is needed. Select the resulting template in the
platform's **Custom Template → Release** field before exporting a release build.

See the [performance notes](MUDLINE_PERFORMANCE.md) for comparative measurements,
threading constraints and the checklist for updating this fork.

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

## Streaming and renderer changes

The previous Mudline engine at [4731099c](https://github.com/SammyShehter/godot/commit/4731099ce0b28fd8b3d6cf3288268cabbf3136b9)
is the 4.7.2 baseline. This branch backports
[mip streaming](https://github.com/godotengine/godot/pull/113429) and fixes
for [settings](https://github.com/godotengine/godot/pull/122959),
[buffer bindings](https://github.com/godotengine/godot/pull/123656),
[editor controls](https://github.com/godotengine/godot/pull/122938)
and [custom feedback](https://github.com/godotengine/godot/pull/123662).
Streaming is disabled by default. Existing compressed textures keep their
import settings. To try it on Apple Silicon, build the matching editor.

```sh
scons platform=macos target=editor arch=arm64 vulkan=no lto=none debug_symbols=no
```

1. Open a separate project checkout in that editor. Enable
   `rendering/textures/streaming/enabled` in Project Settings and restart.
2. Select a 3D prop texture, choose **Texture2D Streamed** in the Import
   dock and reimport it. Use this editor for future imports and exports of
   projects containing these resources.
3. Set `rendering/textures/streaming/memory_budget_enabled` and tune
   `rendering/textures/streaming/memory_budget_mb` with representative levels.
   `TextureStreaming.get_memory_budget_bytes_used()` reports streaming usage.
   Track total process memory separately. A small texture can cost more to
   stream than it saves.
4. To return to stock 4.7.2, first reimport all streamed textures as
   ordinary Texture2D assets using the fork and remove dependencies on
   the TextureStreaming singleton.

These backports apply in editor and template builds independently of
`mudline=yes`. They include [moving instance updates](https://github.com/godotengine/godot/pull/126457),
[culling work distribution](https://github.com/godotengine/godot/pull/126477),
[MultiMesh fragment shaders](https://github.com/godotengine/godot/pull/126326)
and [volumetric fog history](https://github.com/godotengine/godot/pull/126338).
The 4.7 implementation of [texture accounting](https://github.com/godotengine/godot/pull/124497)
only subtracts the bytes charged to each texture on allocation. Shared views
and externally owned textures carry no charge.

All RenderingDevice builds release the reflection atlas cubemap and its six
shared views when the atlas is cleared. To check shutdown with a single
ReflectionProbe, run the following on a graphical desktop using a standalone
editor executable or a release template built with `mudline=no`.

```sh
python3 tests/servers/rendering/test_reflection_atlas.py /path/to/godot
```

## Changes and diagnostics

- **Rendering** defaults to a separate thread on macOS and when `SteamDeck=1` on
  Linux. An explicit thread setting takes precedence. Use `--render-thread safe`
  to diagnose rendering issues. Texture updates snapshot image data for threaded
  uploads. The rendering device is rebound during shutdown.
- **Frame pacing** moves the 60 FPS wait ahead of processing in the active
  window. macOS uses a dispatch timer and avoids a second 60 FPS limit in Metal.
  The last wait in microseconds is available as the `_mudline_render_wait_us`
  metadata entry on ProjectSettings.
- **Memory** changes cover GDScript parser pages, startup parser cleanup and
  shader variant storage. The GDScript VM publishes cached
  operators using atomic synchronization.
- **macOS** drains a Metal autorelease pool on the render thread.
- **Linux** shares parsed Vulkan vertex shaders and bounds the Wayland event
  wait during shutdown. On Steam Deck, large Forward+ pipeline builds are
  serialized. The modified bundled SDL HIDAPI driver queues Deck controller
  watchdog and rumble reports on its output worker.
- Set `MUDLINE_PIPELINE_TRACE=1` to log Forward+ pipeline creation times.
  Unset the variable to disable tracing.

Use `mudline=no` to isolate the Mudline-specific release changes.
Keep the upstream tag as the baseline when reviewing or porting the changes.
