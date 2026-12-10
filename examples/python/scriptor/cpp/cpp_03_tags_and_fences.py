"""
@example cpp_03_tags_and_fences.py
Source, header, and template file extensions all work as fence tags.
"""

from Auctor.Scriptor.CPP import TAGS
from Auctor.Scriptor.Fences import detect_fence_format, find_fences

print("tags:", sorted(TAGS))

for tag in sorted(TAGS):
    (fence,) = find_fences(f"```{tag}\nx\n```\n")
    assert detect_fence_format(fence).value == "cpp", tag
print("every tag detects as cpp")

# Without a tag, a marker in the content is enough.
(fence,) = find_fences("```\n#include <vector>\nstd::vector<int> values;\n```\n")
print("by content:", detect_fence_format(fence).value)
