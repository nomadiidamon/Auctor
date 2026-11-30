"""
@example fences_02_tilde_and_indent.py
Tilde fences, indented fences, and info strings are all recognized.
"""

from Auctor.Scriptor.Fences import find_fences

samples = {
    "tilde": "~~~env\nA=1\n~~~\n",
    "indented two spaces": "  ```ini\n  [s]\n  k = v\n  ```\n",
    "four spaces is code, not a fence": "    ```json\n    {}\n    ```\n",
    "no language": "```\nplain\n```\n",
    "extra info words": '```yaml title="a.yml" {1,3}\na: 1\n```\n',
    "backtick in a backtick info string is not an opener": "```py`thon\nx\n",
    "longer closing fence": "```text\nbody\n`````\n",
    "shorter closing fence does not close": "````text\nbody\n```\nstill body\n````\n",
}

for label, text in samples.items():
    fences = find_fences(text)
    if not fences:
        print(f"{label}: no fence found")
        continue
    fence = fences[0]
    print(f"{label}: language={fence.language!r} indent={fence.indent} content={fence.content!r}")
