"""Tests for examples/client/.github/scripts/render-email.py, which builds the
job-fit email from EMAIL.template.md."""

import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "examples" / "client" / ".github" / "scripts" / "render-email.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("render_email", SCRIPT)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def fake_html(markdown: str) -> str:
    return "<div>" + markdown + "</div>"


VALUES = {
    "REPORT": "# Job Fit Analysis\n\n**Fit score: 80%**",
    "JOB": "Senior SDET",
    "JOB_SHORT": "Senior SDET",
    "RUN_URL": "https://github.com/o/r/actions/runs/1",
    "RUN_ID": "1",
    "REPOSITORY": "o/r",
    "DATE": "2026-12-19",
}


class TestParseTemplate:
    def test_subject_style_and_body_are_separated(self, mod):
        subject, css, body = mod.parse_template(
            "<!-- note -->\nSubject: Hi {{JOB_SHORT}}\n\n<style>p { color: red; }</style>\n\nBody {{REPORT}}\n"
        )
        assert subject == "Hi {{JOB_SHORT}}"
        assert css == "p { color: red; }"
        assert body == "Body {{REPORT}}\n"

    def test_comments_are_removed_even_when_multiline(self, mod):
        _, _, body = mod.parse_template("<!--\nSubject: no\n{{REPORT}}\n-->\nHello\n")
        assert body == "Hello\n"

    def test_missing_subject_uses_default(self, mod):
        subject, _, _ = mod.parse_template("Just a body\n")
        assert subject == mod.DEFAULT_SUBJECT

    def test_subject_must_come_first(self, mod):
        subject, _, body = mod.parse_template("Intro\nSubject: not a header\n")
        assert subject == mod.DEFAULT_SUBJECT
        assert "Subject: not a header" in body

    def test_missing_style_uses_default_css(self, mod):
        _, css, _ = mod.parse_template("Subject: s\n\nbody\n")
        assert css == mod.DEFAULT_STYLE

    def test_crlf_template(self, mod):
        subject, _, body = mod.parse_template("Subject: s\r\n\r\nbody\r\n")
        assert subject == "s" and body == "body\n"


class TestFill:
    def test_replaces_placeholders_with_optional_spaces(self, mod):
        assert mod.fill("{{RUN_ID}} / {{ RUN_ID }}", {"RUN_ID": "7"}) == "7 / 7"

    def test_values_are_not_expanded_again(self, mod):
        # A job posting that happens to contain "{{REPORT}}" must stay literal.
        assert mod.fill("{{JOB}} {{REPORT}}", {"JOB": "{{REPORT}}", "REPORT": "R"}) == "{{REPORT}} R"

    def test_unknown_names_are_kept_and_reported(self, mod):
        unknown = set()
        assert mod.fill("a {{NOPE}} b", {}, unknown) == "a {{NOPE}} b"
        assert unknown == {"NOPE"}


class TestHelpers:
    def test_job_short_takes_first_nonblank_line_and_truncates(self, mod):
        assert mod.job_short("\n\n  Engineer   II \nmore") == "Engineer II"
        short = mod.job_short("x" * 200)
        assert len(short) == mod.JOB_SHORT_MAX and short.endswith("...")

    def test_subject_is_a_single_line(self, mod):
        assert "\n" not in mod.encode_subject("a\r\nBcc: evil@example.com")
        assert mod.encode_subject("a\r\nBcc: evil@example.com") == "a Bcc: evil@example.com"

    def test_non_ascii_subject_is_encoded_on_one_line(self, mod):
        encoded = mod.encode_subject("Ingénieur logiciel " * 6)
        assert "\n" not in encoded and encoded.isascii()
        assert encoded.startswith("=?utf-8?")


class TestRender:
    TEMPLATE = (
        "Subject: Fit for {{JOB_SHORT}}\n\n<style>b { color: blue; }</style>\n\n"
        "Run: {{RUN_URL}}\n\n**Job:** {{JOB}}\n\n{{REPORT}}\n"
    )

    def test_plain_text_part(self, mod):
        subject, plain, _, unknown = mod.render(self.TEMPLATE, VALUES, fake_html)
        assert subject == "Fit for Senior SDET"
        assert plain.startswith("Run: https://github.com/o/r/actions/runs/1\n")
        assert "**Fit score: 80%**" in plain
        assert "<style>" not in plain and not unknown

    def test_html_part_has_style_and_rendered_body(self, mod):
        _, _, doc, _ = mod.render(self.TEMPLATE, VALUES, fake_html)
        assert doc.startswith("<!DOCTYPE html>")
        assert "b { color: blue; }" in doc
        assert "<div>Run: https://github.com/o/r/actions/runs/1" in doc

    def test_job_text_is_escaped_in_html_but_not_in_plain(self, mod):
        values = dict(VALUES, JOB="<script>alert(1)</script> & more")
        _, plain, doc, _ = mod.render(self.TEMPLATE, values, fake_html)
        assert "<script>alert(1)</script> & more" in plain
        assert "<script>" not in doc
        assert "&lt;script&gt;alert(1)&lt;/script&gt; &amp; more" in doc

    def test_multiline_job_does_not_leak_into_subject(self, mod):
        values = dict(VALUES, JOB="Line one\nBcc: x@example.com", JOB_SHORT="Line one")
        subject, _, _, _ = mod.render("Subject: {{JOB}}\n\n{{REPORT}}\n", values, fake_html)
        assert "\n" not in subject

    def test_unknown_placeholder_reported(self, mod):
        *_, unknown = mod.render("Subject: s\n\n{{TYPO}}\n", VALUES, fake_html)
        assert unknown == {"TYPO"}


class TestBundledDefault:
    def test_builtin_default_matches_the_template_files(self, mod):
        templates = ROOT / "templates" / "EMAIL.template.md"
        example = ROOT / "examples" / "client" / "EMAIL.template.md"
        assert mod.DEFAULT_TEMPLATE == templates.read_text(encoding="utf-8")
        assert example.read_text(encoding="utf-8") == templates.read_text(encoding="utf-8")

    def test_every_supported_placeholder_is_documented_and_no_others(self, mod):
        text = (ROOT / "templates" / "EMAIL.template.md").read_text(encoding="utf-8")
        mentioned = set(mod.PLACEHOLDER.findall(text)) - {"NAME"}  # {{NAME}} is the generic example
        assert mentioned == set(VALUES)
        assert set(mod.build_values({}, "")) == set(VALUES)

    def test_default_template_renders_without_unknowns(self, mod):
        subject, plain, doc, unknown = mod.render(mod.DEFAULT_TEMPLATE, VALUES, fake_html)
        assert subject == "Job fit analysis: https://github.com/o/r/actions/runs/1"
        assert "Fit score: 80%" in plain and "Fit score: 80%" in doc and not unknown


class TestMain:
    def env(self, tmp_path, **extra):
        report = tmp_path / "job-fit-analysis.md"
        report.write_text("# Job Fit Analysis\n\nBody\n", encoding="utf-8")
        return {"REPORT": str(report), "JOB": "https://example.com/job", "RUN_URL": "https://x/1",
                "RUN_ID": "1", "REPOSITORY": "o/r", "OUT_DIR": str(tmp_path / "out"),
                "EMAIL_TEMPLATE": str(tmp_path / "EMAIL.template.md"), **extra}

    def test_uses_the_repository_template_when_present(self, mod, tmp_path):
        (tmp_path / "EMAIL.template.md").write_text("Subject: Mine {{RUN_ID}}\n\nHello\n\n{{REPORT}}\n")
        assert mod.main(self.env(tmp_path), fake_html) == 0
        out = tmp_path / "out"
        assert (out / "email-subject.txt").read_text() == "Mine 1\n"
        assert (out / "email-body.md").read_text().startswith("Hello\n")
        assert "<div>Hello" in (out / "email-body.html").read_text()

    def test_falls_back_to_builtin_default(self, mod, tmp_path, capsys):
        assert mod.main(self.env(tmp_path), fake_html) == 0
        assert "built-in default" in capsys.readouterr().out
        assert (tmp_path / "out" / "email-subject.txt").read_text() == "Job fit analysis: https://x/1\n"

    def test_missing_report_fails(self, mod, tmp_path):
        assert mod.main(self.env(tmp_path, REPORT=str(tmp_path / "nope.md")), fake_html) == 1
