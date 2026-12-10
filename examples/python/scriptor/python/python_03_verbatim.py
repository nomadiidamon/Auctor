"""
@example python_03_verbatim.py
Python is carried through conversions unchanged and is never translated into data formats.
"""

from Auctor.Scriptor import UnsupportedOperationError
from Auctor.Scriptor.Fences import FenceFormat, convert_content, convert_fences

source = "import os\n\ndef run():\n    return os.getcwd()\n"

print("to TEXT is verbatim:", convert_content(source, FenceFormat.TEXT, source=FenceFormat.PYTHON) == source)
print("TEXT to Python is verbatim:", convert_content(source, FenceFormat.PYTHON, source=FenceFormat.TEXT) == source)

try:
    convert_content(source, FenceFormat.JSON, source=FenceFormat.PYTHON)
except UnsupportedOperationError as error:
    print("to JSON:", error)

# In a document, Python fences are skipped while data fences convert.
document = f'```python\n{source}```\n\n```json\n{{"a": 1}}\n```\n'
converted = convert_fences(document, FenceFormat.YAML)
print("python fence untouched:", converted.startswith(f"```python\n{source}```"))
print("json fence converted:", "```yaml\na: 1\n```" in converted)
