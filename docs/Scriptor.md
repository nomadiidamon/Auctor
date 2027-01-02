@addtogroup python_scriptor
@anchor scriptor

Scriptor interprets and transforms content in memory. Its name comes from the
Latin for "writer" or "scribe", reflecting its work with structured content.
It is independent of Carmen and does not read or write files; Carmen or another
caller owns filesystem access and decides whether to persist returned content.

@addtogroup python_scriptor_contract

## Shared content contract

The package-level Scriptor contract defines `ContentFormat` (`JSON`, `INI`,
`ENV`), `DetectionStatus` (`DETECTED`, `UNKNOWN`, `AMBIGUOUS`), and the immutable
`FormatDetection` result. An unknown result has no format or candidates; an
ambiguous result lists multiple candidates instead of guessing. The
`Auctor.Scriptor.Parsing.detect_format` function uses an explicit format hint
first, then a recognized filename extension, then content inspection. It never
reads the named file. Assignment-only INI/ENV content is ambiguous unless a
hint or recognized extension resolves it; unknown extensions do not prevent
content inspection.

`ScriptorError` is the base for Scriptor-specific failures, and
`UnsupportedOperationError` identifies operations a helper does not support.
Format helpers return transformed in-memory content; preservation limitations
must be documented by the operation that has them. Scriptor does not select
paths, read files, or persist results.

@addtogroup python_scriptor_json

## JSON

`Auctor.Scriptor.JSON` helps applications work with JSON data in memory. It can
read JSON text into Python values, inspect and edit objects, work with nested
objects and lists, apply a group of changes, and turn the result back into
JSON text. It does not read or write files; Carmen owns that responsibility.

Illustrative JSON operations; see @ref json_01_parse_serialize.py "json_01_parse_serialize.py" for a runnable example:

```python
from Auctor.Scriptor.JSON import (
	get_key,
	get_pair,
	get_pointer,
	get_value,
	merge_patch,
	parse_json,
	serialize_json,
)

value = parse_json('{"name": "Auctor"}')
content = serialize_json(value, indent=2, sort_keys=True)
name = get_value(value, "name")
pair = get_pair(value, "name")
key = get_key({"name": "Auctor"}, "Auctor")
nested = get_pointer({"settings": {"enabled": True}}, "/settings/enabled")
```

`parse_json` turns JSON text into Python values such as dictionaries, lists,
strings, numbers, booleans, and `None`. `serialize_json` turns those values
back into JSON text. Optional formatting settings make output easier to read
or keep object keys in a consistent order.

The lookup helpers find a value by its key, return a key together with its
value, or find the first key that has a requested value. A caller may provide a
fallback for a missing lookup. This is useful for checking optional settings
without manually looping over an object.

The object-editing helpers can change a value, rename a key, add one or more
entries, or remove one or more entries. They edit the object in place. Adding
an entry that already exists is treated as an error rather than silently
replacing data. Batch edits check the requested keys before making changes, and
repeating a key in a removal request removes it only once.

### Nested edits and grouped changes

The pointer helpers navigate into nested objects and lists using a slash path,
for example `/settings/enabled` or `/items/0`. They can read, replace, add, or
remove a value at that location. Adding to a list inserts at the chosen
position; using `-` appends to the end. Missing locations and malformed paths
raise an error instead of being silently ignored. An empty path refers to the
whole value: replacing it returns the new value for the caller to keep, while
removing the whole value is not allowed.

`merge_patch(target, changes)` applies a group of changes and returns an updated
copy, leaving the original untouched. Nested objects can be changed without
replacing their siblings; a field set to `None` is removed, while lists are
replaced as a whole. This is convenient for applying partial configuration
updates.

@addtogroup python_scriptor

## JSON configuration content

`Auctor.Scriptor.Config.JSON` reads and edits top-level entries in standard
JSON object content. `get_value` reads a value; `set_value`, `add_entry`, and
`remove_entry` return updated content strings and never mutate the input.
Missing keys and duplicate additions raise `KeyError`; malformed JSON keeps
the standard decoder error, and non-object JSON raises `TypeError`.

Edits preserve unrelated source text, including whitespace, ordering, and
nested value formatting. Replaced or added values use standard compact JSON
serialization. New entries follow the existing compact or multiline layout;
an empty multiline object uses two-space indentation. Removing the sole entry
returns a compact empty object. Only standard JSON is accepted, not JSONC, and
the config helper currently addresses top-level keys rather than JSON Pointer
paths.

@addtogroup python_scriptor_json

### Strict input and JSON Lines

`strict=True` asks parsing and serialization to reject special numeric values
that some JSON tools accept but other applications may not. The default stays
more permissive for compatibility.

The JSON Lines helpers read or write a series of separate JSON values, one per
line. Blank input lines are ignored, and non-empty output ends with a newline.
This format is useful for logs and batches of independent records.

@addtogroup python_scriptor

## Other implemented areas

`Config.JSON` provides in-memory top-level JSON content edits, and INI and ENV
configuration helpers are also implemented. `Parsing` exposes format detection.
The shared contract is available from `Auctor.Scriptor`.

@addtogroup python_scriptor_fences

## Fences

`Auctor.Scriptor.Fences` finds backtick and tilde fenced blocks in text
(`find_fences`), detects a block's format from its language tag and then its
content (`detect_fence_format`, which returns `None` rather than guessing), and
converts content between JSON, JSON Lines, INI, ENV, YAML, and XML
(`convert_content`, `convert_fence`, `convert_fences`). Format names are case
insensitive. INI and ENV values are strings, so conversions are lossy unless
`typed=True` is used. Conversions raise `UnsupportedOperationError` when data
cannot be represented, including name collisions, unsafe INI names, and text XML
cannot hold. Code fences (Python, C++, Lua) and plain text are carried verbatim
and are never translated; `convert_fences` leaves them unchanged. YAML requires
PyYAML (`auctor-utils[yaml]`).

@addtogroup python_scriptor

INI and ENV edits reject values containing line breaks, because they would
write extra entries. ENV edits write a value bare when it reads back unchanged,
and otherwise wrap it in single (or, failing that, double) quotes: values with
leading whitespace, with whitespace followed by `#` or `;`, or that are
themselves wrapped in matching quotes. A value that cannot be quoted either way
raises `ValueError`. ENV reads treat `#` or `;` inside a quoted value as text.
Config JSON edits accept only standard JSON; with duplicate
keys, `set_value` changes the last occurrence (the one readers see) and
`remove_entry` removes every occurrence.

@addtogroup python_scriptor_lines

## Lines

`Auctor.Scriptor.Lines.LineReader` reads the lines of a string one at a time.
It is built from text that is already in memory, so reading cannot fail: the
end of the text is reported with `None`. A typical flow is a Carmen read that
returns text, then a `LineReader` over it; `Cicero.open_lines` does both steps.

Illustrative line reading; see @ref lines_01_read.py "lines_01_read.py" for a runnable example:

```python
from Auctor.Scriptor.Lines import LineReader

reader = LineReader(text)
while (line := reader.read_next_line()) is not None:
	print(reader.line_number, line)
```

- `read_next_line()` returns the next line and advances; `peek_line()` returns it
  without advancing. Both return `None` at the end, and an empty line is `"\n"`,
  never `None`.
- `line_number` is the number of lines read so far (0 before the first read), and
  `is_exhausted` is true when no line remains.
- `reset()` returns to the start.
- Lines end only at `\n`, `\r\n`, or `\r`. Form feeds and Unicode separators such as
  `U+2028`, which `str.splitlines()` would split on, stay inside their line.
- Endings are kept by default (`keepends=True`), so joining every line rebuilds
  the text exactly. `keepends=False` strips them. Text ending with a line break
  has no trailing empty line.
- The reader holds the text it was given, so memory use equals the text size.
  Streaming very large files is not covered.
- A non-string argument raises `TypeError`.

@addtogroup python_scriptor

## Config facade

`Auctor.Scriptor.Config` exposes `get_value`, `set_value`, `add_entry`, and
`remove_entry` for content strings. Pass `format_hint` or `filename` to resolve
formats when inspection alone is inconclusive; explicit hints take precedence
over filenames. INI calls also require `section`. Reads return values, while
edits return new content strings and leave the input unchanged. Unknown or
ambiguous formats raise `FormatDetectionError`, whose `detection` attribute
retains the full result. The facade never reads paths or persists returned
content; Carmen or the caller owns those decisions.

The facade currently supports simple top-level JSON keys, INI section options,
and ENV assignment names. Nested JSON edits remain available through the JSON
value helpers, not this content facade. ENV values are strings and sectionless
assignment content is ambiguous between INI and ENV unless a hint or recognized
filename resolves it.