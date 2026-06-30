import sys

import recap.__main__ as main_mod


def _patch(monkeypatch):
    captured = {}
    monkeypatch.setattr(main_mod, "load_settings", lambda: "SETTINGS")
    monkeypatch.setattr(
        main_mod, "run_pipeline",
        lambda settings, **kw: captured.update(settings=settings, **kw),
    )
    return captured


def test_main_passes_url_arg(monkeypatch):
    captured = _patch(monkeypatch)
    monkeypatch.setattr(sys, "argv", ["recap", "https://youtu.be/ep123"])
    main_mod.main()
    assert captured["settings"] == "SETTINGS"
    assert captured["video_url"] == "https://youtu.be/ep123"


def test_main_no_url_arg_runs_scheduled(monkeypatch):
    captured = _patch(monkeypatch)
    monkeypatch.setattr(sys, "argv", ["recap"])
    main_mod.main()
    assert captured["video_url"] is None
