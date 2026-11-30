"""
@example fences_09_detect_never_guesses.py
When content is ambiguous or unrecognizable, detection returns None rather than picking a format.
"""

from Auctor.Scriptor.Fences import detect_fence_format, find_fences

samples = {
    "assignments (INI or ENV)": "K=v\n",
    "several assignments": "A=1\nB=2\n",
    "plain words": "plain words\n",
    "empty": "",
    "whitespace": "  \n",
    "C++ and Python together": "#include <a>\nimport os\n",
    "scalar YAML is not enough": "just a string",
    "broken XML": "<a><b></a>",
}

for label, content in samples.items():
    detected = detect_fence_format(content)
    print(f"{label}: {detected.value if detected else None}")

# A tag settles the same ambiguous content.
(fence,) = find_fences("```env\nK=v\n```\n")
print("same content with an env tag:", detect_fence_format(fence).value)
