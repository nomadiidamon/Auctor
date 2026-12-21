@page glossary Auctor Glossary

**root**  
Optional path context for Carmen. Relative paths are resolved beneath it, but
an absolute path or `..` can replace or leave it. `root` is not authorization
or a sandbox.

**history**  
A bounded, thread-safe `OperationHistory` timeline of attempted Carmen
operations. Records contain paths, outcomes and error text, never file content.

**outcome**  
An `OperationOutcome` that explains why a Carmen attempt succeeded or failed,
such as `NOT_FOUND`, `NO_MATCH`, `LOCKED`, or `INVALID_CONTENT`.

**category**  
A named Livy logging view. A `Livy` instance owns categories and last-failure
state across its direct output and categories.

**snapshot**  
A read-only copy of settings captured by a Runtime, TTY, history or Carmen
instance. Later Runtime updates do not rewrite already-captured snapshots.

**expected failure**  
An environmental or operational failure represented by a normal API return
value, such as `None`, `False`, or an empty collection. It is also recorded in
history and may be logged.

**programming error**  
Invalid arguments or an impossible call state that raises `TypeError`,
`ValueError`, `LookupError`, or another exception instead of recording a
Carmen operation.
