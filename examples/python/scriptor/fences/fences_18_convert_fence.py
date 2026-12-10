"""
@example fences_18_convert_fence.py
Convert one Fence object: content changes and the language tag is updated, extra info is kept.
"""

from Auctor.Scriptor.Fences import FenceFormat, convert_fence, find_fences

(fence,) = find_fences('```json title="settings.json"\n{"a": 1, "b": {"c": 2}}\n```\n')

converted = convert_fence(fence, FenceFormat.YAML)
print("converted block:")
print(converted.render(), end="")
print("original unchanged:", fence.info)

# The source comes from the tag; pass source= to override it.
(mislabelled,) = find_fences("```text\n[s]\nk = v\n```\n")
print("tagged text, read as INI:")
print(convert_fence(mislabelled, "json", source="ini").render(), end="")

# Converting to TEXT only relabels the block.
print("to text:", repr(convert_fence(fence, "text").render()))
