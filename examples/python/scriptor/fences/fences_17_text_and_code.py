"""
@example fences_17_text_and_code.py
TEXT and code formats are carried verbatim; code is never translated into data or other languages.
"""

from Auctor.Scriptor import FormatDetectionError, UnsupportedOperationError
from Auctor.Scriptor.Fences import FenceFormat, convert_content

# Anything converts to TEXT unchanged.
print("JSON -> TEXT:", repr(convert_content('{"a": 1}', FenceFormat.TEXT)))
print("Python -> TEXT:", repr(convert_content("import os\n", FenceFormat.TEXT, source=FenceFormat.PYTHON)))

# TEXT converts to any code format unchanged: the caller says what it is.
print("TEXT -> Lua:", repr(convert_content("local x = 1\n", FenceFormat.LUA, source=FenceFormat.TEXT)))

# TEXT holding data converts to other data formats after detection.
print("TEXT -> JSON:", repr(convert_content("[s]\nk = v\n", FenceFormat.JSON, source=FenceFormat.TEXT)))

try:
    convert_content("plain words\n", FenceFormat.JSON, source=FenceFormat.TEXT)
except FormatDetectionError as error:
    print("TEXT with no data in it:", error)

# Code never becomes data, and data never becomes code.
for label, (content, source, target) in {
    "Python -> JSON": ("import os\n", FenceFormat.PYTHON, FenceFormat.JSON),
    "JSON -> Python": ("{}", FenceFormat.JSON, FenceFormat.PYTHON),
    "Lua -> C++": ("local x = 1\n", FenceFormat.LUA, FenceFormat.CPP),
}.items():
    try:
        convert_content(content, target, source=source)
    except UnsupportedOperationError as error:
        print(f"{label}: {error}")
