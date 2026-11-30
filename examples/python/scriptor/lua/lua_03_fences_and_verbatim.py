"""
@example lua_03_fences_and_verbatim.py
Detect Lua fences, then carry Lua through conversions unchanged.
"""

from Auctor.Scriptor import UnsupportedOperationError
from Auctor.Scriptor.Fences import FenceFormat, convert_content, convert_fences, detect_fence_format, find_fences

source = 'local json = require("json")\n\nlocal function load(text)\n  return json.decode(text)\nend\n'

(tagged,) = find_fences(f"```lua\n{source}```\n")
print("by tag:", detect_fence_format(tagged).value)
print("by content:", detect_fence_format(source).value)

print("to TEXT verbatim:", convert_content(source, FenceFormat.TEXT) == source)

try:
    convert_content(source, FenceFormat.YAML, source=FenceFormat.LUA)
except UnsupportedOperationError as error:
    print("Lua to YAML:", error)

# A document converts around its Lua fence without touching it.
document = f'```lua\n{source}```\n\n```json\n{{"a": 1}}\n```\n'
converted = convert_fences(document, FenceFormat.YAML)
print("lua fence untouched:", converted.startswith(f"```lua\n{source}```"))
print("json fence converted:", "```yaml\na: 1\n```" in converted)
