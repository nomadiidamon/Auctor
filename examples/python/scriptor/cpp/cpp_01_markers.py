"""
@example cpp_01_markers.py
C++ is recognized by strong markers: includes, std::, namespaces, templates, access specifiers, and more.
"""

from Auctor.Scriptor.CPP import looks_like

markers = {
    "#include": '#include <vector>\n',
    "#include with quotes": '#include "local.h"\n',
    "#pragma once": "#pragma once\n",
    "std:: name": "std::string name;\n",
    "namespace": "namespace app {\n}\n",
    "using namespace": "using namespace std;\n",
    "template": "template <typename T>\nT identity(T value);\n",
    "access specifier": "class A {\npublic:\n  int x;\n};\n",
    "constexpr": "constexpr int size = 3;\n",
    "nullptr": "int* p = nullptr;\n",
}

for label, content in markers.items():
    print(f"{label}: {looks_like(content)}")
