"""
@example fences_01_find.py
Locate fenced blocks in a document and inspect what was found.
"""

from Auctor.Scriptor.Fences import find_fences

document = """\
Intro text.

```json
{"a": 1}
```

Between the blocks.

```python title="example.py"
print("hi")
```
"""

for number, fence in enumerate(find_fences(document), start=1):
    print(f"fence {number}: language={fence.language!r} info={fence.info!r}")
    print(f"  marker={fence.marker!r} length={fence.length} closed={fence.closed}")
    print(f"  content={fence.content!r}")
    # start/end are offsets into the source, so the block can be sliced out.
    print(f"  source slice starts with: {document[fence.start : fence.end].splitlines()[0]!r}")

print("no fences:", find_fences("plain text only"))
