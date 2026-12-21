## @file python/src/Auctor/Carmen/__init__.py
## @ingroup python_carmen
## @brief Carmen: filesystem interaction (Cicero, Ovid, Herodotus).

"""Carmen: filesystem interaction (Cicero, Ovid, Herodotus).

Cicero reads, Ovid writes and edits, and Herodotus covers discovery, mutation,
and the operation history they share. Carmen moves data to and from files;
Scriptor interprets it in memory. The main classes are re-exported here;
settings classes and result types live in the component packages, for
example `Auctor.Carmen.Herodotus`.
"""

from .Cicero import Cicero
from .Herodotus import Herodotus, OperationHistory
from .Ovid import Ovid

__all__ = ["Cicero", "Ovid", "Herodotus", "OperationHistory"]
