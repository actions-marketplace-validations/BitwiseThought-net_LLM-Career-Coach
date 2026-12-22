# Customizing the job-fit email

The email sent by `analyze-job-fit.yml` is laid out by one file, `EMAIL.template.md`, in the root of
your repository. Change the subject, the styling or the wording by editing that file. You do not
need to touch the workflow.

## Contents

- [Set it up](#set-it-up)
- [How the file is read](#how-the-file-is-read)
- [Placeholders](#placeholders)
- [The subject](#the-subject)
- [The style](#the-style)
- [The body](#the-body)
- [Examples](#examples)
- [Try it on your computer](#try-it-on-your-computer)
- [Test your setup](#test-your-setup)
- [Troubleshooting](#troubleshooting)
- [Limits](#limits)
- [Keeping the copies in step](#keeping-the-copies-in-step)

## Set it up

Copy these into your profile repository, at the same paths:

| File | Purpose |
|---|---|
| [`EMAIL.template.md`](../templates/EMAIL.template.md) | The layout. This is the file you edit. |
| [`.github/scripts/render-email.py`](../examples/client/.github/scripts/render-email.py) | Fills in the layout. You should not need to edit it. |
| [`.github/workflows/analyze-job-fit.yml`](../examples/client/.github/workflows/analyze-job-fit.yml) | The workflow. It runs the script and sends the email. |
| [`tests/`](../examples/client/tests), [`requirements-test.txt`](../examples/client/requirements-test.txt), [`.github/workflows/tests.yml`](../examples/client/.github/workflows/tests.yml) | Optional. Tests that catch a broken template or workflow before a real run (see [Test your setup](#test-your-setup)). |

The workflow also needs the email secrets described in the [README](../README.md#email).

If `EMAIL.template.md` is missing, the run still works: a built-in copy of the default layout is
used, and the log says so.

## How the file is read

Each run does these steps, in this order:

1. Everything inside `<!-- ... -->` is removed, including comments that span several lines.
2. Each `<style>...</style>` block is taken out and kept as the email's CSS.
3. If the first remaining line starts with `Subject:`, it becomes the subject. The rest is the body.
4. The `{{PLACEHOLDERS}}` are replaced with this run's values.
5. For the HTML email, GitHub converts the body from Markdown to HTML and the CSS is added. The
   plain-text email is the same body, as written.

## Placeholders

Write a placeholder as `{{NAME}}`. Spaces inside the braces are allowed, so `{{ RUN_URL }}` works
too. Names are capital letters and underscores.

| Placeholder | Value |
|---|---|
| `{{REPORT}}` | The whole job-fit report, as Markdown. |
| `{{JOB}}` | Exactly what you entered as the job: a URL, or the pasted posting (which may be many lines). |
| `{{JOB_SHORT}}` | The first non-blank line of `{{JOB}}`, at most 80 characters, ending in `...` if cut. |
| `{{RUN_URL}}` | Link to this workflow run. |
| `{{RUN_ID}}` | The number of this workflow run. |
| `{{REPOSITORY}}` | `owner/name` of the repository that ran the workflow. |
| `{{DATE}}` | The date of the run in UTC, as `YYYY-MM-DD`. |

Things to know:

- A name that isn't in the table is left as typed, and the run log shows a warning. A typo is
  therefore visible instead of silently blank.
- Values are not searched for more placeholders. A job posting that contains the text
  `{{REPORT}}` stays as it is.
- In the HTML email, `{{JOB}}` has `&`, `<` and `>` escaped, so pasted markup is shown as text.
  The plain-text email gets it as typed.
- Because the body is Markdown, a pasted posting with bullets or headings renders as bullets or
  headings in the HTML email.

## The subject

The first line that is left after steps 1 and 2 above must be `Subject: ...`. The word `Subject` is
not case-sensitive. A `Subject:` line anywhere else is ordinary body text.

- With no subject line, or an empty one, the subject is `Job fit analysis: {{RUN_URL}}`.
- Any placeholder can be used. Multi-line values are joined into one line, so a pasted posting
  cannot add mail headers. `{{JOB_SHORT}}` is the usual choice for the job.
- The subject is cut to 200 characters. Non-ASCII text (for example accents) is encoded for you.

## The style

Put CSS in a `<style>` block anywhere in the file. It applies to the HTML email only, and is not
part of the plain-text email. With several `<style>` blocks, all are used, in order. With none, the
default is used:

```css
body { font-family: Arial, sans-serif; line-height: 1.5; }
table { border-collapse: collapse; }
th, td { border: 1px solid #ccc; padding: 6px 10px; }
```

Your CSS replaces the default, it does not add to it. Keep the `table` rules if you want the
report's tables to have borders.

Mail apps ignore much CSS. Stick to simple rules (fonts, colors, spacing, borders) and send a test
email to see what your own mail app shows.

## The body

Everything else is Markdown, and GitHub's Markdown renderer produces the HTML, so headings, lists,
tables, links, bold and code all work. Bare URLs become links.

`{{REPORT}}` brings in the report's own headings (`# Job Fit Analysis`, `## Summary`, and so on).
You can put text before and after it, or leave it out to send a short notice that links to the run.

## Examples

### The default

This is the bundled layout, and what you get with no `EMAIL.template.md`:

```markdown
Subject: Job fit analysis: {{RUN_URL}}

<style>
body { font-family: Arial, sans-serif; line-height: 1.5; }
table { border-collapse: collapse; }
th, td { border: 1px solid #ccc; padding: 6px 10px; }
</style>

Workflow run: {{RUN_URL}}

**Job:** {{JOB}}

---

{{REPORT}}
```

### The job and the date in the subject, and a calmer look

```markdown
Subject: Job fit ({{DATE}}): {{JOB_SHORT}}

<style>
body { font-family: Georgia, serif; font-size: 16px; line-height: 1.6; color: #222; max-width: 720px; }
h1, h2 { color: #1a4d80; }
table { border-collapse: collapse; }
th, td { border: 1px solid #bbb; padding: 6px 10px; }
</style>

{{REPORT}}

---

Job: {{JOB}}

[Open the workflow run]({{RUN_URL}}) (run {{RUN_ID}} in {{REPOSITORY}})
```

### A short notice that only links to the run

```markdown
Subject: Job fit analysis finished: {{JOB_SHORT}}

The analysis for the job below has finished. Read it here:

{{RUN_URL}}

> {{JOB_SHORT}}
```

### The job shown as a quote

For a URL, a one-line quote keeps it visually apart from the report:

```markdown
> {{JOB}}
```

For a multi-line posting only the first line would be quoted. Put the posting after the report, or
use `{{JOB_SHORT}}`, if that matters to you.

## Try it on your computer

You need Python 3 and the [GitHub CLI](https://cli.github.com/) signed in (or `GH_TOKEN` set). In the
folder that holds `EMAIL.template.md`, with a report saved as `job-fit-analysis.md`:

    REPORT=job-fit-analysis.md \
    JOB="https://example.com/careers/some-job" \
    RUN_URL=https://github.com/you/you/actions/runs/1 RUN_ID=1 REPOSITORY=you/you \
    OUT_DIR=out \
      python3 .github/scripts/render-email.py

It writes three files to `out/`:

| File | Use |
|---|---|
| `email-subject.txt` | The subject line. |
| `email-body.md` | The plain-text part. |
| `email-body.html` | The HTML part. Open it in a browser. |

Browsers show more CSS than mail apps do, so also send a real test run to yourself.

## Test your setup

The optional tests need no secrets, no LLM and no email server. Copy `tests/`,
`requirements-test.txt` and `.github/workflows/tests.yml` from `examples/client/`, then run:

    pip install -r requirements-test.txt
    pytest --cov=.github/scripts --cov-branch --cov-fail-under=100

They check that:

- your `EMAIL.template.md` uses only known placeholders, includes `{{REPORT}}`, and gives a
  one-line subject, so a typo is caught on your computer instead of in a real email;
- the workflow still fetches the template and script, runs the script with the report and job passed
  through `env:` (never pasted into shell code), and sends the subject, plain-text and HTML parts;
- the layout stays out of the workflow, and the permissions stay read-only;
- the renderer script itself works (every line and branch of it is covered).

Edit your template freely. The tests reject only a template the renderer cannot use properly. The
`tests.yml` workflow runs the same command on each pull request and on changes to these files.

## Troubleshooting

| Problem | Cause and fix |
|---|---|
| The log shows `No EMAIL.template.md ... using the built-in default layout` | The file isn't in the repository root, or is misnamed. The name is case-sensitive. |
| The subject is the default, not mine | `Subject:` is not the first thing left after comments and `<style>` blocks are removed. Move it to the top. |
| `Unknown placeholder {{...}}` warning | The name isn't in the [table](#placeholders), or is misspelled. The placeholder is left as typed in the email. (Placeholders inside `<!-- -->` comments never warn, because comments are removed first.) |
| My CSS has no effect | It must be inside a `<style>` block in `EMAIL.template.md`. Your mail app may also ignore it. |
| My table has no borders | A `<style>` block of your own replaces the default CSS. Add the `table` and `th, td` rules back. |
| The plain-text version shows `**` and `#` | That is by design: it is the Markdown as written. Mail apps that show HTML display the formatted version. |
| The email shows `{{JOB}}` literally | The braces don't match, or the name has lower-case letters. Use exactly `{{JOB}}`. |
| The run fails at "Build the email" | The log's `::error::` line says why. Either the report file is missing (the analysis job failed or its artifact is gone), or the GitHub CLI (`gh`) could not convert the Markdown, for example because GitHub's API was unreachable or `GH_TOKEN` was rejected. |

## Limits

- The job's title and company are not placeholders. The workflow receives only what you typed.
- There is no placeholder for the fit score on its own. The score is inside `{{REPORT}}`.
- One body serves both the HTML and the plain-text email. You cannot lay them out differently.
- In a public repository, the pasted job text and the report are visible in the run.

## Keeping the copies in step

The default layout exists in three places that must stay identical:
`templates/EMAIL.template.md`, `examples/client/EMAIL.template.md`, and the `DEFAULT_TEMPLATE`
constant inside `render-email.py`. A test (`tests/test_render_email.py`) fails if they differ. Your
own repository's `EMAIL.template.md` is yours to change freely.
