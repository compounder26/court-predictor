"""Launch the local application; no training or output regeneration."""
import argparse
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    if not 1024 <= args.port <= 65535:
        parser.error("port must be between 1024 and 65535")
    if not (ROOT / "frontend/dist/index.html").is_file():
        parser.error("Build the frontend first: cd frontend; npm ci; npm run build")
    for variable in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
        os.environ.setdefault(variable, "1")
    from scripts.check_runtime import check
    try:
        check()
    except (ValueError, OSError) as error:
        parser.error(str(error))
    import uvicorn
    from backend.main import app
    print(f"Court Predictor: http://127.0.0.1:{args.port} (Ctrl+C to stop)", flush=True)
    uvicorn.run(app, host="127.0.0.1", port=args.port, log_level="info", access_log=False)


if __name__ == "__main__":
    main()
