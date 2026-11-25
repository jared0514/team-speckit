"""Start the classroom on the local computer."""
import argparse
from pathlib import Path
import sys

import uvicorn

ROOT = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    sys.path.insert(0, str(ROOT / "src"))
    print(f"課堂搶答  http://127.0.0.1:{args.port}/", flush=True)
    print("老師金鑰預設存放於專案的 .secrets/teacher-key.txt。", flush=True)
    uvicorn.run("classroom.main:create_app", factory=True, host="127.0.0.1", port=args.port)


if __name__ == "__main__":
    main()
