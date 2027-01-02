"""
@example fences_03_unclosed.py
An unclosed fence runs to the end of the text, as in Markdown.
"""

from Auctor.Scriptor.Fences import find_fences

text = "before\n```env\nA=1\nB=2\n"
(fence,) = find_fences(text)

print("closed:", fence.closed)
print("content:", repr(fence.content))
print("covers the rest of the text:", text[fence.start : fence.end] == "```env\nA=1\nB=2\n")

# Rendering an unclosed fence does not invent a closing line.
print("render:", repr(fence.render()))

# A fence is only closed by its own marker type.
(only,) = find_fences("```text\nopen\n~~~\nstill inside\n")
print("other marker types do not close it:", repr(only.content))
