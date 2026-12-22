"""Repository-level checks for the email template feature: the bundled default stays identical in
every place it is kept, the docs match the code, and CI measures the renderer.

The renderer itself is tested in examples/client/tests/, which clients copy.
"""

import importlib.util
import re
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parent.parent
CLIENT = ROOT / "examples" / "client"
SCRIPT = CLIENT / ".github" / "scripts" / "render-email.py"
BUNDLED = ROOT / "templates" / "EMAIL.template.md"
EXAMPLE_TEMPLATE = CLIENT / "EMAIL.template.md"
EXAMPLE_WORKFLOW = CLIENT / ".github" / "workflows" / "analyze-job-fit.yml"
GUIDE = ROOT / "docs" / "email-template.md"
README = ROOT / "README.md"

# Files that belong to the email feature and are published with the tool.
EMAIL_FILES = [BUNDLED, EXAMPLE_TEMPLATE, SCRIPT, EXAMPLE_WORKFLOW, GUIDE,
               CLIENT / "tests" / "test_render_email.py", CLIENT / "tests" / "test_email_setup.py",
               CLIENT / ".github" / "workflows" / "tests.yml", CLIENT / "requirements-test.txt", Path(__file__)]


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("render_email", SCRIPT)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def section(markdown: str, heading: str) -> str:
    """The text under `heading` (an exact heading line) up to the next heading of the same or higher level."""
    lines = markdown.splitlines()
    start = lines.index(heading)
    level = len(heading) - len(heading.lstrip("#"))
    out = []
    for line in lines[start + 1:]:
        match = re.match(r"(#+) ", line)
        if match and len(match.group(1)) <= level:
            break
        out.append(line)
    return "\n".join(out)


class TestBundledDefault:
    def test_the_three_copies_are_identical(self, mod):
        assert read(EXAMPLE_TEMPLATE) == read(BUNDLED)
        assert mod.DEFAULT_TEMPLATE == read(BUNDLED)

    def test_the_default_is_parsed_as_documented(self, mod):
        subject, css, body = mod.parse_template(read(BUNDLED))
        assert subject == mod.DEFAULT_SUBJECT == "Job fit analysis: {{RUN_URL}}"
        assert css == mod.DEFAULT_STYLE
        assert "{{REPORT}}" in body and "{{JOB}}" in body and "{{RUN_URL}}" in body

    def test_header_comment_lists_every_supported_placeholder_and_no_others(self, mod):
        header = re.search(r"<!--(.*?)-->", read(BUNDLED), re.S).group(1)
        listed = set(re.findall(r"\{\{([A-Z_]+)\}\}", header)) - {"NAME"}  # {{NAME}} is the generic example
        assert listed == set(mod.build_values({}, ""))

    def test_the_template_has_no_literal_unknown_placeholders(self, mod):
        text = re.sub(r"<!--.*?-->", "", read(BUNDLED), flags=re.S)
        assert set(re.findall(r"\{\{\s*([A-Z_]+)\s*\}\}", text)) <= set(mod.build_values({}, ""))


class TestDocumentation:
    def test_guide_and_readme_document_every_placeholder(self, mod):
        names = set(mod.build_values({}, ""))
        guide_table = section(read(GUIDE), "## Placeholders")
        readme_table = section(read(README), "### Email layout")
        for name in names:
            assert f"`{{{{{name}}}}}`" in guide_table, f"{name} missing from docs/email-template.md"
            assert f"`{{{{{name}}}}}`" in readme_table, f"{name} missing from README"

    def test_documented_limits_match_the_code(self, mod):
        guide = read(GUIDE)
        assert f"at most {mod.JOB_SHORT_MAX} characters" in guide
        assert f"cut to {mod.SUBJECT_MAX} characters" in guide
        assert mod.DEFAULT_SUBJECT in guide

    def test_documented_default_css_matches_the_code(self, mod):
        assert mod.DEFAULT_STYLE in read(GUIDE)

    def test_the_guides_default_layout_is_the_bundled_template(self):
        blocks = re.findall(r"```markdown\n(.*?)```", section(read(GUIDE), "### The default"), re.S)
        body = re.sub(r"<!--.*?-->\n", "", read(BUNDLED), flags=re.S)
        assert blocks == [body]

    def test_guide_examples_all_render_cleanly(self, mod):
        examples = re.findall(r"```markdown\n(.*?)```", section(read(GUIDE), "## Examples"), re.S)
        assert len(examples) >= 3
        values = mod.build_values({"JOB": "https://example.com/job", "RUN_URL": "u", "RUN_ID": "1", "REPOSITORY": "o/r"}, "R")
        for example in examples:
            *_, unknown = mod.render(example, values, lambda md: md)
            assert not unknown, example

    def test_every_error_message_in_the_troubleshooting_table_exists_in_the_script(self):
        script = read(SCRIPT)
        table = section(read(GUIDE), "## Troubleshooting")
        assert "using the built-in default layout" in table and "using the built-in default layout" in script
        assert "Unknown placeholder" in table and "Unknown placeholder" in script
        assert "::error::" in table and "::error::Could not convert" in script and "::error::REPORT must be" in script

    def test_relative_links_in_the_guide_resolve(self):
        prose = re.sub(r"```.*?```", "", read(GUIDE), flags=re.S)  # links inside examples are template text
        for target in re.findall(r"\]\(([^)#\s]+)(?:#[^)]*)?\)", prose):
            if "://" in target:
                continue
            assert (GUIDE.parent / target).exists(), f"broken link in docs/email-template.md: {target}"

    def test_readme_links_to_the_guide_and_example_files(self):
        readme = read(README)
        for target in ("docs/email-template.md", "examples/client/EMAIL.template.md",
                       "examples/client/.github/scripts/render-email.py", "templates/EMAIL.template.md"):
            assert f"]({target})" in readme and (ROOT / target).exists()

    def test_guide_anchors_exist(self):
        guide = read(GUIDE)
        headings = {re.sub(r"[^a-z0-9 -]", "", h.lower()).strip().replace(" ", "-")
                    for h in re.findall(r"^#+ (.+)$", guide, re.M)}
        for anchor in re.findall(r"\]\(#([^)]+)\)", guide):
            assert anchor in headings, f"missing heading for #{anchor}"


class TestExampleWorkflow:
    def test_header_comment_points_to_the_template_and_script(self):
        header = "\n".join(l for l in read(EXAMPLE_WORKFLOW).splitlines() if l.startswith("#"))
        assert "EMAIL.template.md" in header and ".github/scripts/render-email.py" in header

    def test_example_workflow_is_valid_yaml_with_both_jobs(self):
        assert list(yaml.safe_load(read(EXAMPLE_WORKFLOW))["jobs"]) == ["analyze", "email"]

    def test_example_files_are_the_ones_the_readme_tells_clients_to_copy(self):
        for path in (EXAMPLE_TEMPLATE, SCRIPT, EXAMPLE_WORKFLOW, CLIENT / "tests" / "test_render_email.py",
                     CLIENT / "tests" / "test_email_setup.py"):
            assert path.is_file(), path


class TestClientTestSetup:
    """What a client gets when it copies the tests."""

    @pytest.fixture
    def workflow(self):
        return yaml.safe_load(read(CLIENT / ".github" / "workflows" / "tests.yml"))

    def test_requirements_cover_what_the_client_tests_import(self):
        lines = {l.split(">")[0].split("=")[0].strip() for l in read(CLIENT / "requirements-test.txt").splitlines() if l.strip()}
        assert lines == {"pytest", "pytest-cov", "pyyaml"}

    def test_every_third_party_import_in_the_client_tests_is_a_requirement(self):
        imported = set()
        for path in (CLIENT / "tests").glob("test_*.py"):
            imported |= set(re.findall(r"^(?:import|from) (\w+)", read(path), re.M))
        assert {"pytest", "yaml"} <= imported
        assert imported - {"pytest", "yaml"} <= set(__import__("sys").stdlib_module_names)

    def test_workflow_pins_actions_by_commit_and_is_read_only(self, workflow):
        assert workflow["permissions"] == {"contents": "read"}
        for step in workflow["jobs"]["pytest"]["steps"]:
            if "uses" in step:
                assert re.fullmatch(r"[\w./-]+@[0-9a-f]{40}", step["uses"]), step["uses"]

    def test_workflow_runs_the_tests_with_full_coverage_required(self, workflow):
        runs = [s["run"] for s in workflow["jobs"]["pytest"]["steps"] if "run" in s]
        assert "pip install -r requirements-test.txt" in runs
        assert any("--cov=.github/scripts" in r and "--cov-branch" in r and "--cov-fail-under=100" in r for r in runs)

    def test_workflow_triggers_cover_every_file_the_tests_look_at(self, workflow):
        # "on" is parsed by YAML as the boolean True.
        paths = workflow[True]["push"]["paths"]
        for needed in ("EMAIL.template.md", ".github/scripts/**", ".github/workflows/analyze-job-fit.yml", "tests/**"):
            assert needed in paths
        assert "pull_request" in workflow[True]


class TestNoClientRepositoryReferences:
    """The tool must not mention any particular user's repository."""

    @pytest.mark.parametrize("path", EMAIL_FILES, ids=lambda p: p.name)
    def test_file_does_not_name_the_client_repository(self, path):
        client_name = "dj" + "dole"  # spelled in two parts so this file does not match itself
        assert client_name not in read(path).lower(), f"{path.relative_to(ROOT)} mentions the client repository"


class TestCoverageInCi:
    @pytest.fixture
    def steps(self):
        return yaml.safe_load(read(ROOT / ".github" / "workflows" / "tests.yml"))["jobs"]["pytest"]["steps"]

    def test_main_run_measures_the_renderer_too(self, steps):
        main_run = next(s["run"] for s in steps if "--cov=generator" in s.get("run", ""))
        assert "--cov=examples/client/.github/scripts" in main_run

    def test_a_strict_step_requires_full_branch_coverage_of_the_renderer(self, steps):
        strict = [s["run"] for s in steps if "--cov-fail-under=100" in s.get("run", "")]
        assert len(strict) == 1
        assert "--cov-branch" in strict[0] and "--cov=examples/client/.github/scripts" in strict[0]
        assert "examples/client/tests" in strict[0]

    def test_strict_step_runs_after_the_main_run_so_the_badge_data_is_unaffected(self, steps):
        runs = [s.get("run", "") for s in steps]
        main_index = next(i for i, r in enumerate(runs) if "--cov=generator" in r)
        strict_index = next(i for i, r in enumerate(runs) if "--cov-fail-under=100" in r)
        assert strict_index > main_index

    def test_test_requirements_include_what_the_tests_import(self):
        requirements = read(ROOT / "requirements-test.txt").lower()
        assert "pyyaml" in requirements
