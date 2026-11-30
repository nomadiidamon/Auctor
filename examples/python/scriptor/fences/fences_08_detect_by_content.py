"""
@example fences_08_detect_by_content.py
Without a usable tag, detection inspects the content: data formats first, then code, then YAML.
"""

from Auctor.Scriptor.Fences import detect_fence_format

samples = {
    "json object": '{"a": 1}',
    "ini": "[service]\nenabled = true\n",
    "json lines": '{"a": 1}\n{"a": 2}\n',
    "xml": "<config><key>v</key></config>",
    "python": "import os\n\ndef run():\n    return os.getcwd()\n",
    "cpp": '#include <vector>\nstd::vector<int> values;\n',
    "lua": "local function run()\n  return 1\nend\n",
    "yaml mapping": "name: Auctor\nitems:\n  - a\n  - b\n",
    "yaml list": "- one\n- two\n",
}

for label, content in samples.items():
    detected = detect_fence_format(content)
    print(f"{label}: {detected.value if detected else None}")

# A plain string is accepted as well as a Fence.
print("a Fence is not required:", detect_fence_format("<a/>").value)
