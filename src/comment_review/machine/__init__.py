"""What the machine says: the checkout, the filesystem, and text read off disk.

    repo         git, reading and writing exact bytes, and byte SHA-256 digests
    json_object  text as a JSON object, or why it is not one

The exception tuples are not here: `exceptions`, like `constants` and
`differences`, is a leaf at the package root.

! The name is provisional. `io` was the obvious word and collides: an `io`
package would shadow the stdlib name ambiguously for any reader.
"""

from comment_review.machine.repo import sha256_hex

__all__ = ["sha256_hex"]
