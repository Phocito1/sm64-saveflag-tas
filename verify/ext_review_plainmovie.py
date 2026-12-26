import json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import m64lib
# the published US 1 Key movie without our headset menu, as a json for ext_review_route.py
(ROOT / 'runs/ext_review/us1key_plain.json').write_text(json.dumps(dict(rom_sha1='', input=[f'{v:08x}' for v in m64lib.load()])))
