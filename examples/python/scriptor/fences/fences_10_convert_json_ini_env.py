"""
@example fences_10_convert_json_ini_env.py
Convert content between JSON, INI, and ENV; INI and ENV carry only strings, so values become text.
"""

from Auctor.Scriptor.Fences import FenceFormat, convert_content

data = '{"a": {"b": 1}, "top": true}'

ini = convert_content(data, FenceFormat.INI)
print("JSON -> INI (top-level scalars go in DEFAULT):")
print(ini, end="")

print("INI -> JSON (values are now strings):")
print(convert_content(ini, FenceFormat.JSON, source=FenceFormat.INI), end="")

env = convert_content('{"a": {"b": "x y"}, "c": 2}', FenceFormat.ENV)
print("JSON -> ENV (nesting flattened with '__', quoting added when needed):")
print(env, end="")

print("ENV -> JSON:")
print(convert_content(env, FenceFormat.JSON, source="env"), end="")

# Comments and export prefixes in ENV are understood when reading.
source = "# note\nexport A=1\nB='x y' # trailing\n"
print("ENV with comments -> JSON:")
print(convert_content(source, "json", source="env"), end="")
