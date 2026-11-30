"""
@example json_12_merge_patch.py
Apply a group of changes as an RFC 7396 merge patch; the original is left untouched.
"""

from Auctor.Scriptor.JSON import merge_patch

target = {
    "name": "Auctor",
    "settings": {"theme": "dark", "retries": 3, "tags": ["a", "b"]},
    "legacy": True,
}
patch = {
    "settings": {"retries": 5, "tags": ["c"], "theme": None},  # None removes a field
    "legacy": None,
    "version": 2,
}

result = merge_patch(target, patch)
print("result:", result)
print("original unchanged:", target["settings"]["retries"] == 3 and "legacy" in target)

# Nested siblings survive; lists are replaced as a whole.
print("theme removed, tags replaced:", result["settings"])

# A non-object patch replaces the target entirely.
print("scalar patch:", merge_patch(target, 7))
print("patch onto a non-object:", merge_patch("text", {"a": 1}))

# The result is a deep copy, so editing it does not touch the patch.
result["settings"]["tags"].append("z")
print("patch tags still:", patch["settings"]["tags"])

try:
    merge_patch({}, {1: "bad"})
except TypeError as error:
    print("non-string key:", error)
