import os

from .config import load_settings
from .pipeline import build_run_url, run_pipeline


def main() -> None:
    settings = load_settings()
    run_pipeline(settings, run_url=build_run_url(os.environ))


if __name__ == "__main__":
    main()
