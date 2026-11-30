"""
@example cpp_04_verbatim_and_conflicts.py
C++ is carried verbatim; content that is both C++ and another language is reported as undetectable.
"""

from Auctor.Scriptor import UnsupportedOperationError
from Auctor.Scriptor.Fences import FenceFormat, convert_content, convert_fences, detect_fence_format

source = '#include <vector>\n\nint main() {\n    std::vector<int> v;\n}\n'

print("detected:", detect_fence_format(source).value)
print("to TEXT verbatim:", convert_content(source, FenceFormat.TEXT) == source)

try:
    convert_content(source, FenceFormat.LUA)
except UnsupportedOperationError as error:
    print("C++ to Lua:", error)

# Two languages claiming the same text means no guess is made.
both = "#include <a>\nimport os\n"
print("C++ and Python markers together:", detect_fence_format(both))

document = f"```cpp\n{source}```\n"
print("document unchanged when converting to JSON:", convert_fences(document, FenceFormat.JSON) == document)
