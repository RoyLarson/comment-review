"""Gap rows for files the name corpus cannot parse or harvest.

`flows.gather._name_corpus` reports `no_harvester` rows for tracked files
without a Python parser and `WALKED_TREE_ROW` when git cannot list tracked
files.
"""

from pathlib import Path

from comment_review.reading.language import INSTALLED_REGISTRY

# The two gaps in the name corpus that are not read failures, named so callers
# can report them apart from unreadable or unparseable Python files.
NO_HARVESTER = "no name harvester for"
WALKED_TREE = "name corpus built by WALKING the tree"

#: The gap row for a corpus built without git's list of tracked files.
WALKED_TREE_ROW = (
    f"{WALKED_TREE} (not a git checkout, or git unavailable) -- "
    "untracked or vendored code may mask an obituary"
)


def no_harvester(path: Path) -> str | None:
    """The gap row for a file no harvester reads, or None for a Python file.

    A non-Python file is a known gap, reported as one instead of failing Python
    parsing with a misleading `SyntaxError`.
    """
    definition = INSTALLED_REGISTRY.for_path(path)
    if definition is not None and definition.language == "python":
        return None
    if definition is not None:
        name = definition.language
    elif INSTALLED_REGISTRY.is_freeform(path):
        name = "a freeform file"
    else:
        name = "unknown"
    return f"{path.as_posix()} ({NO_HARVESTER} {name})"
