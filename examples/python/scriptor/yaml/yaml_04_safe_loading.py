"""
@example yaml_04_safe_loading.py
Parsing uses the safe loader, so YAML tags that would build Python objects are refused.
"""

from Auctor.Scriptor.YAML import parse_yaml

hostile = {
    "python object tag": "!!python/object/apply:os.system ['echo unsafe']",
    "python name tag": "!!python/name:os.getcwd",
    "unknown custom tag": "!custom {a: 1}",
}

for label, content in hostile.items():
    try:
        parse_yaml(content)
    except ValueError:
        print(f"{label}: refused")
    else:
        print(f"{label}: parsed")

# Standard tags are fine.
print("standard tags:", parse_yaml("a: !!str 123\nb: !!float 1"))
