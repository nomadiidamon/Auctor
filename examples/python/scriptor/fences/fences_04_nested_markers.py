"""
@example fences_04_nested_markers.py
A longer outer fence can contain shorter fences; with_content grows the fence when content needs it.
"""

from Auctor.Scriptor.Fences import find_fences

document = "````markdown\nExample:\n```json\n{}\n```\n````\n"
(outer,) = find_fences(document)
print("outer language:", outer.language, "length:", outer.length)
print("inner text kept verbatim:", repr(outer.content))

# The inner block can be found by scanning the outer content.
(inner,) = find_fences(outer.content)
print("inner language:", inner.language)

# Putting backticks into a short fence makes the renderer lengthen it.
(plain,) = find_fences("```text\nplain\n```\n")
widened = plain.with_content("has ``` inside\n")
print("length before/after:", plain.length, widened.length)
print(widened.render(), end="")
print("round trip:", find_fences(widened.render())[0].content == "has ``` inside\n")

# The same applies to tilde fences.
(tilde,) = find_fences("~~~text\nplain\n~~~\n")
print("tilde widened to:", tilde.with_content("has ~~~ inside\n").length)
