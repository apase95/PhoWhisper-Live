#!/bin/sh
set -eu
: "${PHOWHISPER_LIVE_ARTIFACT_SHA256:?Supply the pinned CT2 directory digest}"
python - <<'PY'
import os
from phowhisper.pipeline import model_path
from phowhisper.live_artifact import digest
if digest(model_path()) != os.environ['PHOWHISPER_LIVE_ARTIFACT_SHA256']:
    raise SystemExit('CT2 artifact digest mismatch')
PY
exec python -m phowhisper.streaming_server --local "$@"
