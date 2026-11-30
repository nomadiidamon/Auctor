"""
@example cpp_02_not_cpp.py
Content without a strong C++ marker is not claimed, even if it resembles C-family code.
"""

from Auctor.Scriptor.CPP import looks_like

samples = {
    "plain C function": "int add(int a, int b) { return a + b; }\n",
    "JavaScript": "const x = 1;\nfunction f() { return x; }\n",
    "Python": "import os\n",
    "prose": "the standard library is large\n",
    "pound sign comment": "# include this note\n",
    "empty": "",
    "include inside a word": "reinclude <x>\n",
    "std without colons": "std is a prefix\n",
}

for label, content in samples.items():
    print(f"{label}: {looks_like(content)}")
