"""
@example fences_21_document_typed_round_trip.py
Convert a whole document to ENV with types preserved, then back to JSON.
"""

from Auctor.Scriptor import UnsupportedOperationError
from Auctor.Scriptor.Fences import FenceFormat, convert_fences

document = '```json\n{"count": 3, "debug": false, "name": "app", "tags": ["a", "b"]}\n```\n'

as_env = convert_fences(document, FenceFormat.ENV, typed=True)
print("typed ENV document:")
print(as_env, end="")

back = convert_fences(as_env, FenceFormat.JSON, typed=True)
print("back to JSON:")
print(back, end="")

# The same trip without typed=True turns every value into a string and rejects the list.
try:
    convert_fences(document, FenceFormat.ENV)
except UnsupportedOperationError as error:
    print("untyped:", error)
