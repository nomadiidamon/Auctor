"""
@example python_01_looks_like.py
Python source is recognized only when it parses and defines or imports something.
"""

from Auctor.Scriptor.Python import TAGS, looks_like

print("fence tags:", sorted(TAGS))

samples = {
    "function": "def run():\n    return 1\n",
    "async function": "async def run():\n    await other()\n",
    "class": "class Box:\n    pass\n",
    "import": "import os\n",
    "from-import": "from pathlib import Path\n",
    "bare expression": "1 + 2\n",
    "assignment only": "x = 1\n",
    "print call": "print('hi')\n",
    "syntax error": "def broken(:\n",
    "empty": "",
    "null byte": "import os\x00\n",
    "prose": "this is just a sentence\n",
}

for label, content in samples.items():
    print(f"{label}: {looks_like(content)}")
