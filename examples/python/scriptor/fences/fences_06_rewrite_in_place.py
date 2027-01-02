"""
@example fences_06_rewrite_in_place.py
Use a fence's start and end offsets to replace one block and leave the rest of the document alone.
"""

from Auctor.Scriptor.Fences import find_fences

document = "# Title\n\n```text\nold\n```\n\nFooter\n"
(fence,) = find_fences(document)

# with_content returns a new Fence; the original is frozen.
changed = fence.with_content("new text\nsecond line\n")
rewritten = document[: fence.start] + changed.render() + document[fence.end :]

print("original:")
print(document)
print("rewritten:")
print(rewritten)

# Changing the language rewrites only the first word of the info string.
retitled = fence.with_content("x\n", language="ini")
print("language replaced:", retitled.info)
(titled,) = find_fences('```json title="a.json"\n{}\n```\n')
print("extra info kept:", titled.with_content("{}\n", language="yaml").info)
