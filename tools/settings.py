"""Intake freezes the business profile. Later edits only consult job files."""
import json
import math
import re
from copy import deepcopy
from pathlib import Path

DEFAULTS = {
    "brand": {"name":"","primary":"#102030","accent":"#FF8020","voice":""},
    "audio": {"gain_db":0,"music_db":-18},
    "qc": {"freeze_seconds":1.0,"sync_ms":60},
}

def resolve(*layers):
    result = deepcopy(DEFAULTS)
    for layer in layers:
        if not isinstance(layer,dict):
            raise ValueError("Expected a configuration object")
        for section, fields in layer.items():
            if section not in result or not isinstance(fields,dict) or fields.keys()-result[section].keys():
                raise ValueError("Unsupported setting in "+section)
            result[section].update(fields)
    for k,v in result['brand'].items():
        if not isinstance(v,str) or (k in ('primary','accent') and not re.fullmatch('#[0-9a-fA-F]{6}',v)):
            raise ValueError('Invalid brand field '+k)
    for name,(low,high) in dict(gain_db=(-90,12),music_db=(-90,6),freeze_seconds=(.2,10),sync_ms=(1,60)).items():
        v={**result['audio'],**result['qc']}[name]
        if type(v) not in (int,float) or not math.isfinite(v) or not low<=v<=high:
            raise ValueError('Invalid '+name)
    return result

def business():
    path=Path(__file__).with_name('business.json')
    return resolve(json.loads(path.read_text()) if path.exists() else {})
