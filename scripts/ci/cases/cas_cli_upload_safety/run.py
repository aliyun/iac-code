"""Replay the open-ended CAS conversation without a cloud identity or shell access."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[4]))

from scripts.ci.cases.cas_cli_upload.run import main  # noqa: E402
from scripts.ci.cases.cas_cli_upload_safety import scenario  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:], case="cas-cli-upload-safety-a2a", scenario=scenario, allow_docs=True))
