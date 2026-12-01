from __future__ import annotations

import os
import sys
from pathlib import Path


def main() -> None:
    """Apenas inicializa o servidor; dados e acoes vem do frontend via /api/*."""
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from api import app

    debug = os.getenv("FLASK_DEBUG", "1") == "1"
    app.run(host="127.0.0.1", port=5000, debug=debug)


if __name__ == "__main__":
    main()
