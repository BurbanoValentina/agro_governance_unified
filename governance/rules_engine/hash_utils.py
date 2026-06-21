import hashlib
import json
from typing import Any


def canonical_hash(payload: Any) -> str:
    """Hash determinístico de cualquier estructura JSON-serializable.

    Se usa tanto para el ``input_hash`` de cada registro como para encadenar
    los eventos de auditoría (``event_hash`` <- hash(... + ``previous_hash``)).
    """
    canonical = json.dumps(payload, ensure_ascii=False, sort_keys=True, default=str, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()
