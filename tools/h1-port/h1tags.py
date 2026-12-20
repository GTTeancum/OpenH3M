"""Read Halo 1 (Halo CE Editing Kit) tags in plain Python with the General-101 Halo Asset Blender Development Toolset's
tag reader (tag_interface + its Halo 1 tag layouts, MIT), outside Blender. Read only.
Usage as a module: h1tags.read(r'levels\test\boardingaction\boardingaction.scenario_structure_bsp') -> dict"""
import os, sys, types
ADDONS = r'C:\Programming\GitHub\OpenH3M\.local\asset-tools\addons'
TAGS = r'C:\Programming\GitHub\OpenH3M\.local\h1ek-source\tags'
OUT = r'C:\Programming\GitHub\OpenH3M\.local\h1port\defs'
for name in ('bpy', 'bpy.props', 'bpy.types', 'bpy_extras', 'mathutils', 'bmesh'):
    sys.modules.setdefault(name, types.ModuleType(name))
sys.path.insert(0, ADDONS)
pkg = types.ModuleType('io_scene_halo'); pkg.__path__ = [os.path.join(ADDONS, 'io_scene_halo')]; sys.modules['io_scene_halo'] = pkg
ft = types.ModuleType('io_scene_halo.file_tag'); ft.__path__ = [os.path.join(ADDONS, 'io_scene_halo', 'file_tag')]; sys.modules['io_scene_halo.file_tag'] = ft
from io_scene_halo.file_tag.tag_interface import tag_interface, tag_common
from io_scene_halo.file_tag.tag_interface.tag_definitions import h1 as _h1
_defs = None


def defs():
    global _defs
    if _defs is None:
        os.makedirs(OUT, exist_ok=True)
        _defs = _h1.generate_defs(tag_common.h1_defs_directory, OUT)
    return _defs


def read(rel):
    return tag_interface.read_file(defs(), TAGS, os.path.join(TAGS, rel), 0, engine_tag=tag_common.EngineTag.H1Latest.value)


if __name__ == '__main__':
    d = read(sys.argv[1]); data = d['Data']
    print(list(data.keys())[:60])
