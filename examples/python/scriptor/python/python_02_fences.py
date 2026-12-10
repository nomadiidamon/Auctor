"""
@example python_02_fences.py
Find and detect Python fences by tag and by content.
"""

from Auctor.Scriptor.Fences import detect_fence_format, find_fences

document = """\
```py
print("tagged")
```

```
import json

def load(text):
    return json.loads(text)
```

```
x = 1
```
"""

for fence in find_fences(document):
    detected = detect_fence_format(fence)
    print(f"tag={fence.language!r}: {detected.value if detected else None}")

# Tagged blocks are trusted even when the content is not valid Python.
(fence,) = find_fences("```python3\nthis is not python\n```\n")
print("tag beats content:", detect_fence_format(fence).value)
