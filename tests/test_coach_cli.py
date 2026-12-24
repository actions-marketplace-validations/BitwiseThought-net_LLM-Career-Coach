import json
import sys
from pathlib import Path

import pytest

import coach_cli


@pytest.fixture
def folder(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(coach_cli, "ENV_FILE", tmp_path / "tools.env")
    monkeypatch.setenv("LITELLM_BASE_URL", "http://127.0.0.1:1")
    monkeypatch.setenv("LITELLM_API_KEY", "k")
    return tmp_path


@pytest.fixture
def calls(monkeypatch):
    seen = []

    def fake(args, env, capture=False):
        seen.append((args, env))
        if args == ["--generate", "profile"]:
            assert [p.name for p in Path(env["DATA"]).iterdir()] == ["cv.txt"]
            next(Path(env["DATA"]).iterdir()).unlink()  # the real builder deletes its sources
            Path(env["KNOWLEDGE_BASE_DRAFT"]).write_text("{}")
        return "report"

    monkeypatch.setattr(coach_cli, "run_generator", fake)
    return seen


def test_profile_keeps_the_original_documents(folder, calls):
    (folder / "data").mkdir()
    (folder / "data" / "cv.txt").write_text("cv")
    coach_cli.main(["profile"])
    assert (folder / "data" / "cv.txt").read_text() == "cv"
    assert (folder / "profile.draft.json").is_file()


def test_resume_and_cover_letter(folder, calls):
    (folder / "profile.json").write_text("{}")
    coach_cli.main(["resume", "--variants", "SDE, QA"])
    coach_cli.main(["cover-letter"])
    assert calls[0][0] == ["--generate", "resume"]
    assert json.loads(calls[0][1]["VARIANTS"]) == ["SDE", "QA"]
    assert calls[1][0] == ["--generate", "cover_letter"]


def test_analyze_saves_the_report(folder, calls):
    (folder / "profile.json").write_text("{}")
    (folder / "job.txt").write_text("job")
    coach_cli.main(["analyze", "job.txt"])
    assert (folder / "generated" / "job-fit-analysis.md").read_text() == "report"


@pytest.mark.parametrize("job", ["missing.txt", ".env", "../outside.txt"])
def test_analyze_rejects_other_input(folder, calls, job):
    (folder / "profile.json").write_text("{}")
    (folder / ".env").write_text("SECRET=1")
    with pytest.raises(SystemExit):
        coach_cli.main(["analyze", job])
    assert not calls


def test_env_file_does_not_override_the_environment(folder, monkeypatch):
    monkeypatch.delenv("LITELLM_MODEL", raising=False)
    (folder / "tools.env").write_text('LITELLM_API_KEY=file\nMODEL_NAME="m"\n')
    env = coach_cli.load_env()
    assert (env["LITELLM_API_KEY"], env["MODEL_NAME"]) == ("k", "m")


def test_shell_reads_tools_env_also_on_reload(folder, monkeypatch):
    shell_dir = folder / "agentic-shell"
    shell_dir.mkdir()
    (shell_dir / "shell.py").write_text(
        "loaded = []\n"
        "ENV_CONFIG = {}\n"
        "def load_env_config(path='.env'): loaded.append(path)\n"
        "def main(): load_env_config('a'); load_env_config('b')\n")
    (folder / "agents.json").write_text("{}")
    monkeypatch.setattr(coach_cli, "SHELL_DIR", shell_dir)
    monkeypatch.setattr(sys, "path", list(sys.path))
    monkeypatch.setenv("PATH", "x")
    monkeypatch.delitem(sys.modules, "shell", raising=False)
    coach_cli.shell_main([str(folder)])
    assert sys.modules.pop("shell").loaded == [str(coach_cli.ENV_FILE)] * 2


@pytest.mark.parametrize("settings", [
    "LLM_PROVIDER=ollama\nLITELLM_BASE_URL=https://proxy\nMODEL_NAME=phi3\n", "",
])
def test_ollama_backend(folder, calls, monkeypatch, settings):
    for key in ("LITELLM_BASE_URL", "LITELLM_API_KEY", "LITELLM_MODEL", "LLM_PROVIDER"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("OLLAMA_HOST", "0.0.0.0")
    (folder / "tools.env").write_text(settings + "OLLAMA_PORT=9999\nMODEL_NAME=phi3\n")
    (folder / "profile.json").write_text("{}")
    coach_cli.main(["cover-letter"])
    env = calls[0][1]
    assert (env["LITELLM_BASE_URL"], env["LITELLM_MODEL"]) == ("http://localhost:9999", "phi3")


def test_litellm_is_used_when_configured(folder, calls):
    (folder / "profile.json").write_text("{}")
    coach_cli.main(["cover-letter"])
    assert calls[0][1]["LITELLM_BASE_URL"] == "http://127.0.0.1:1"


@pytest.mark.parametrize("settings, litellm, ollama", [
    ("", coach_cli.DEFAULT_MODEL, "llama3"),
    ("MODEL_NAME=m\n", "m", "m"),
    ("MODEL_NAME=m\nLITELLM_MODEL=a\nOLLAMA_MODEL=b\n", "m", "m"),
])
def test_model_name(folder, monkeypatch, settings, litellm, ollama):
    monkeypatch.delenv("MODEL_NAME", raising=False)
    monkeypatch.setenv("LITELLM_MODEL", "stray")
    (folder / "tools.env").write_text(settings)
    config = {}
    coach_cli.shell_model_settings(config)
    assert config == {"LITELLM_MODEL": litellm, "OLLAMA_MODEL": ollama}
    assert coach_cli.load_env()["LITELLM_MODEL"] == litellm
