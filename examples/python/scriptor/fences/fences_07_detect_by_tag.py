"""
@example fences_07_detect_by_tag.py
The language tag is trusted first, case-insensitively, and wins over what the content looks like.
"""

from Auctor.Scriptor.Fences import detect_fence_format, find_fences

tags = [
    "json",
    "jsonl",
    "ndjson",
    "ini",
    "cfg",
    "env",
    "dotenv",
    "yaml",
    "yml",
    "xml",
    "text",
    "txt",
    "plain",
    "plaintext",
    "python",
    "py",
    "python3",
    "cpp",
    "c++",
    "h",
    "lua",
    "JSON",
    "Python",
    "unknowntag",
]

for tag in tags:
    (fence,) = find_fences(f"```{tag}\nanything\n```\n")
    detected = detect_fence_format(fence)
    print(f"{tag}: {detected.value if detected else None}")

# The tag overrides content: Python-looking text tagged lua is lua.
(fence,) = find_fences("```lua\nimport os\n```\n")
print("tag beats content:", detect_fence_format(fence).value)
