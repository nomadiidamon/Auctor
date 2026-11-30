"""
@example fences_16_source_and_target.py
Choose the source explicitly or let it be detected; format names are case-insensitive.
"""

from Auctor.Scriptor import FormatDetectionError
from Auctor.Scriptor.Fences import FenceFormat, convert_content

# The source is detected when it can be.
print("detected JSON -> YAML:", repr(convert_content('{"a": 1}', "yaml")))

# Names may be strings in any case, or FenceFormat members.
print("'YAML' target:", repr(convert_content('{"a": 1}', "YAML")))
print("'Json' target from 'YAML' source:", repr(convert_content("a: 1\n", "Json", source="YAML")))
print("enum arguments:", repr(convert_content('{"a": 1}', FenceFormat.YAML, source=FenceFormat.JSON)))

# Content that cannot be identified needs an explicit source.
try:
    convert_content("K=v\n", "json")
except FormatDetectionError as error:
    print("undetectable source:", error)
print("with source='env':", repr(convert_content("K=v\n", "json", source="env")))

# Converting to the same format returns the content untouched, without validating it.
print("same format:", repr(convert_content("not even json", "json", source="json")))

# A name that is not a format is rejected.
try:
    convert_content("{}", "toml")
except ValueError as error:
    print("unknown target:", error)
