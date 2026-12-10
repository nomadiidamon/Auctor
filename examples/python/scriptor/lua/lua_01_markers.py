"""
@example lua_01_markers.py
Lua is recognized by local declarations, function definitions, and require calls.
"""

from Auctor.Scriptor.Lua import looks_like

markers = {
    "local variable": "local count = 1\n",
    "local function": "local function run()\nend\n",
    "global function": "function run()\nend\n",
    "method function": "function Account:deposit(amount)\nend\n",
    "dotted function": "function util.helper()\nend\n",
    "local anonymous function": "local run = function() end\n",
    "require with parentheses": 'local json = require("json")\n',
    "require without parentheses": "require 'json'\n",
    "indented local": "  local x = 1\n",
}

for label, content in markers.items():
    print(f"{label}: {looks_like(content)}")
