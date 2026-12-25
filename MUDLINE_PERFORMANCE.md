# Performance notes for the 4.7.2 fork

Last reviewed 2026-12-20 against `fb5713c`. [Build and import instructions](MUDLINE.md).

## Picking a comparison

| Question | Control | Candidate | What changes |
|---|---|---|---|
| What did the original release patch do? | Upstream `ed1daf0` | `4731099` with `mudline=yes` | Release template changes |
| Do the release changes still help? | Current fork with `mudline=no` | Same revision with `mudline=yes` | Opt-in paths on the same renderer |
| Are the renderer backports safe? | `4731099` | `fb5713c` | Streaming support, renderer changes and accounting, even with ordinary imports |
| Does mip streaming help this scene? | Ordinary imports | Selected large textures reimported as streamed | Asset and streaming costs on the same fork revision |

Use identical release flags, renderer, viewport and workload within a pair. The opt-in
template requires threads and GDScript. Keep the editor and template in sync for
streamed assets. For an upstream comparison, first rebuild the asset set with
ordinary imports. Keep a known-good executable and its compatible pack together.

## Reflection atlas cleanup on macOS

Both Metal runs used the same `Runtime.pck`. Each of five cycles created a
`SubViewport` with its own `World3D`, a `ReflectionProbe` and a cube. Each cycle
rendered 22 frames with the probe and another 10 after freeing the viewport.

| Build | Texture RIDs reported as leaked at exit |
|---|---:|
| Stock Godot 4.7.2 `ed1daf0bf` | 35 |
| Fork template `fb5713c63` with `mudline=yes` | 0 |

In the fork template, the texture memory counter read 519,436,928 bytes with
the probe active and returned to 2,947,712 bytes after teardown in every cycle.
The stock count matches one cubemap and six shared face views per atlas.

Commit `55cc454` extends the existing cleanup to editor and `mudline=no` builds.
Those builds still need a runtime check. The [single-probe test](MUDLINE.md#streaming-and-renderer-changes)
checks shutdown separately from this five-cycle measurement.

## A startup experiment that stayed out of the branch

A local instrumented derivative of `fb5713c` reused parsed binary GDScript trees
during main-thread startup. Reuse required matching path and checksum, with a
re-entry guard. Text parsing and editor reloads stayed on the normal path.
This removed a second parse for 634 scripts in the test workload.

| Steam Deck measurement | Control | Reuse |
|---|---:|---:|
| Headless process, first frame through exit, two runs (s) | 5.929 / 5.128 | 4.025 / 3.824 |
| Graphical startup to countdown, internal clock (s) | 12.375 | 12.189 |
| Graphical startup to control (s) | 15.336 | 15.161 |
| Frame time p95 (ms) | 17.715 | 17.429 |
| Process RSS (MiB) | 768.5 | 771.1 |

The graphical comparison used one pair on the same binary, 1280×800 Vulkan,
six vehicles, dummy audio and six seconds of motion. Both runs used matching
shader data. Earlier runs with mismatched shader caches took 52.55 and 19.32 s
and belong in a separate first-use test. The headless totals include shutdown.
Use exclusive times for nested parse, analysis and compilation stages.

The graphical gain to countdown was 186 ms in that pair. Both runs missed
the 16.70 ms p95 target. This is weak evidence for taking on the lifecycle and
invalidation risks of retaining parse trees. Reconsider only after repeated
graphical A/B runs with matched caches, reload and cyclic dependency tests,
and memory measurements after scene changes. There is no release switch for
this experiment.

## Investigating stalls

1. Record process launch externally, then mark entry into the game, scene
   request, resource completion, scene assembly, warmup, first visible frame
   and first accepted input. Keep direct scene launch and normal menu flow
   separate. A new profile can still use a warm OS and driver cache.
2. Record frame intervals, physics catch-up steps and the last limiter wait
   (`ProjectSettings.get_meta("_mudline_render_wait_us", 0)`, microseconds).
   Check window focus, refresh rate, vsync and external caps. Metal already
   avoids a second 60 FPS limit. Engine intervals alone cannot establish
   presentation timing.
3. Separate main-thread submission, render-thread work and GPU completion.
   A long gap outside script and physics timers is unassigned until another
   measurement explains it. Avoid synchronous GPU queries in the timed run.
4. Compare the default threaded path on macOS or Linux with `SteamDeck=1`
   against an explicit `--render-thread safe` run. If the result changes,
   inspect upload lifetimes, blocking calls and shutdown. Texture uploads
   must own a snapshot until consumed. Keep the Metal render-thread
   autorelease pool and shutdown device binding under test.
5. For suspected Forward+ compilation stalls, use `MUDLINE_PIPELINE_TRACE=1`
   once and correlate timestamps. Record whether pipelines were already
   cached. Repeat with tracing unset. Large builds on Deck are serialized,
   so inspect both contention during play and queue length before play.
6. For memory regressions, track peak RSS and steady state after several
   scene changes alongside streaming usage. Shared views and external
   images must only release bytes charged at allocation (`895be36`).
   A counter correction can change reported bytes without freeing memory.
   Check mip transitions in motion, including triplanar surfaces.

## Before updating the engine

- Pin both revisions, compiler options, editor, export template, driver,
  power source and display mode. Alternate run order and retain failed runs.
- Test native resolution with the same physics rate per device. Include first
  launch, cached launch, a sustained drive with audio, rapid scene changes,
  cancellation, controller input and exit with outstanding rendering work.
- Report median and tail frame times, worst frame, sample count, startup,
  peak memory and visual differences separately. Keep instrumented and
  release numbers apart. Recheck on each target device.
- Review backports individually against the new upstream base. Check for
  equivalent upstream fixes before replaying a patch. Verify ordinary imports
  first, then streamed assets, budget accounting and fallback reimport.
- Append the engine revision, paired measurements, decision and remaining
  uncertainty here. Keep application-specific logs in the application project.
