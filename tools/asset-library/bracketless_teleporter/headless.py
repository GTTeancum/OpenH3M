"""Headless two-way teleporter (user 2026-12-19, Beaver Creek: replace the two-way teleporters that have the head
bracket with ones without).

objects\\multi\\bracketless_teleporter\\teleporter_2way_headless.crate = the stock two-way crate
(objects\\multi\\teleporter_2way\\teleporter_2way.crate: type teleporter 2way, its effects and boundary) with the stock
receiver's model (objects\\multi\\teleporter_reciever\\teleporter_reciever.model: glowing portal on the small base
plate, no frame). No new geometry or shaders: one new crate tag of stock parts.

Run:  python -B C:\\Programming\\GitHub\\OpenH3M\\tools\\asset-library\\bracketless_teleporter\\headless.py
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import kit

SRC = r'objects\multi\teleporter_2way\teleporter_2way.crate'
DST = r'objects\multi\bracketless_teleporter\teleporter_2way_headless.crate'
MODEL = r'objects\multi\teleporter_reciever\teleporter_reciever.model'

kit.edit([{'op': 'copy', 'from': SRC, 'to': DST, 'overwrite': True},
          {'op': 'set', 'tag': DST, 'field': 'Struct:object[0]/model', 'value': MODEL}], name='headless')
print(kit.dump(DST))
