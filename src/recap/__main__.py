import os
import sys

from .config import load_settings
from .pipeline import build_run_url, run_pipeline


def main() -> None:
    settings = load_settings()
    # Uso: `python -m recap`            → modo programado (find_vod por canal/fecha)
    #      `python -m recap <url>`      → corre el pipeline sobre ese episodio puntual
    video_url = sys.argv[1] if len(sys.argv) > 1 else None
    run_pipeline(
        settings,
        run_url=build_run_url(os.environ),
        video_url=video_url,
    )


if __name__ == "__main__":
    main()
