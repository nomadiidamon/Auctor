"""
@example lua_02_not_lua.py
Content without a strong Lua marker is not claimed.
"""

from Auctor.Scriptor.Lua import looks_like

samples = {
    "global assignment only": "x = 1\n",
    "print call": "print('hello')\n",
    "table literal": "t = { a = 1 }\n",
    "the word local in prose": "the local pub is open\n",
    "Python": "def run():\n    pass\n",
    "empty": "",
    "function keyword without a name": "x = function() end\n",
}

for label, content in samples.items():
    print(f"{label}: {looks_like(content)}")
