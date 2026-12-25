"""Run with python3 tests/servers/rendering/test_reflection_atlas.py /path/to/godot.

Use a graphical editor binary or a release template built with mudline=no.
"""

import argparse
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

PROJECT = """config_version=5

[application]
config/name="Reflection Atlas Cleanup Test"
run/main_scene="res://probe.tscn"

[display]
window/size/viewport_width=320
window/size/viewport_height=240

[rendering]
renderer/rendering_method="forward_plus"
reflections/reflection_atlas/reflection_count=1
"""

SCENE = """[gd_scene format=3]

[ext_resource type="Script" path="res://probe.gd" id="1"]

[node name="Camera" type="Camera3D"]
position = Vector3(0, 0, 4)
current = true
script = ExtResource("1")
"""

SCRIPT = """extends Camera3D

func _ready():
	if RenderingServer.get_current_rendering_method() != "forward_plus":
		get_tree().quit(1)
		return
	for i in 8:
		await RenderingServer.frame_post_draw
	var before := RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TEXTURE_MEM_USED)
	var probe := ReflectionProbe.new()
	add_child(probe)
	probe.position = Vector3(0, 0, -4)
	for i in 24:
		await RenderingServer.frame_post_draw
	if RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TEXTURE_MEM_USED) > before:
		print("Reflection probe allocated textures")
	get_tree().quit()
"""


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parent) as tmp:
        project = Path(tmp)
        # Release templates with path overrides disabled look next to the executable.
        binary = project / args.binary.name
        shutil.copy2(args.binary, binary)
        cache = project / ".godot" / "global_script_class_cache.cfg"
        cache.parent.mkdir()
        cache.write_text("list=[]\n", encoding="utf-8")
        (project / "project.godot").write_text(PROJECT, encoding="utf-8")
        (project / "probe.tscn").write_text(SCENE, encoding="utf-8")
        (project / "probe.gd").write_text(SCRIPT, encoding="utf-8")
        result = subprocess.run(
            [str(binary), "--audio-driver", "Dummy", "--quit-after", "120"],
            cwd=project,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            timeout=120,
        )
    print(result.stdout)
    result.check_returncode()
    if "ERROR:" in result.stdout:
        raise SystemExit("Godot reported an error")
    if "Reflection probe allocated textures" not in result.stdout:
        raise SystemExit("Probe allocation was not observed")
    leak = r'RIDs? of type "(Texture|Framebuffer)" (was|were) leaked'
    if re.search(leak, result.stdout) or "Attempted to free invalid ID" in result.stdout:
        raise SystemExit("Reflection atlas cleanup failed")


if __name__ == "__main__":
    main()
