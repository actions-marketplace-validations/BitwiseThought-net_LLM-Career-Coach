# LLM-Career-Coach

[![Marketplace](https://img.shields.io/badge/marketplace-LLM%20Career%20Coach-blue?logo=githubactions&logoColor=white)](https://github.com/marketplace/actions/llm-career-coach)
[![Last commit](https://img.shields.io/github/last-commit/BitwiseThought-net/LLM-Career-Coach)](https://github.com/BitwiseThought-net/LLM-Career-Coach/commits/main)
<br>
[![Secret scan](https://github.com/BitwiseThought-net/LLM-Career-Coach/actions/workflows/secret-scan.yml/badge.svg)](https://github.com/BitwiseThought-net/LLM-Career-Coach/actions/workflows/secret-scan.yml)
[![Tests](https://github.com/BitwiseThought-net/LLM-Career-Coach/actions/workflows/tests.yml/badge.svg)](https://github.com/BitwiseThought-net/LLM-Career-Coach/actions/workflows/tests.yml)
[![Coverage](https://raw.githubusercontent.com/BitwiseThought-net/LLM-Career-Coach/main/badges/coverage-badge.svg)](https://github.com/BitwiseThought-net/LLM-Career-Coach/actions/workflows/tests.yml)
[![Tests Passing](https://raw.githubusercontent.com/BitwiseThought-net/LLM-Career-Coach/main/badges/tests-badge.svg)](https://github.com/BitwiseThought-net/LLM-Career-Coach/actions/workflows/tests.yml)
<br>
[![License: CC BY-NC-SA 4.0](https://img.shields.io/badge/license-CC%20BY--NC--SA%204.0-lightgrey)](LICENSE.md)
[![Release](https://img.shields.io/github/v/release/BitwiseThought-net/LLM-Career-Coach)](https://github.com/BitwiseThought-net/LLM-Career-Coach/releases)
[![Sponsor on Ko-fi](https://img.shields.io/badge/sponsor-Ko--fi-ff5e5b?logo=ko-fi&logoColor=white)](https://ko-fi.com/bitwisethought)
[![Buy Me a Coffee](https://img.shields.io/badge/sponsor-Buy%20Me%20a%20Coffee-ffdd00?logo=buymeacoffee&logoColor=black)](https://buymeacoffee.com/bitwisethought)
[![thanks.dev](https://img.shields.io/badge/sponsor-thanks.dev-black)](https://thanks.dev/u/gh/djdole)

Your own AI-powered career coach using your own resumes and completed job descriptions.

Generate a personalized `profile.json` knowledge base from your career history, then use it to create tailored resumes, cover letters, and a GitHub profile README for each opportunity.
Run everything through your own LiteLLM/Ollama server, keeping your career data and LLM usage under your control.
No subscriptions. No usage limits. No per-token costs.

- **Build `profile.json`** from the resumes and other documents you already have.
- **Update resumes and profile automatically** whenever your profile or templates change.
- **Analyze a job description** against your profile: fit score, matched, partial and missing qualifications.
- **Close the gaps**: the analysis tells you what to learn and suggests online resources, preferring free ones.
- **Send results** by email, webhook or Git push, if you want them somewhere else.

**You need your own LiteLLM server** that the workflow runner can reach. No model is included.

## Contents

- [Quick start: from an empty repository](#quick-start-from-an-empty-repository)
- [Analyze a job description](#analyze-a-job-description)
- [Send your results somewhere else](#send-your-results-somewhere-else)
- [Customize your documents](#customize-your-documents)
- [Actions and inputs](#actions-and-inputs)
- [Run on your own computer](#run-on-your-own-computer)
- [Secrets and variables](#secrets-and-variables)
- [Troubleshooting](#troubleshooting)
- [Privacy](#privacy)
- [Development](#development)

## Quick start: from an empty repository

Replace `CLIENT_USERNAME` with your GitHub username everywhere.

### 1. Create your profile repository

[Create a new repository](https://github.com/new) with the same name as your username. Make it
**Public** so that GitHub shows its `README.md` on your profile, and tick **Add a README file** so
that it has a `main` branch.

### 2. Check your model server

Your LiteLLM proxy needs a URL that GitHub's runners can reach, and a key. List the models the key
can use, and note one:

    curl -H "Authorization: Bearer YOUR_KEY" https://YOUR_LITELLM_HOST/v1/models

If the server is only on your home network, you need a self-hosted runner and the
`CAREER_COACH_RUNNER` variable set to `self-hosted`. Do not attach a self-hosted runner to a public
repository without restricting which workflows and contributors can use it.

For a slow or local model, also raise your reverse proxy's timeouts. See
[Troubleshooting](#troubleshooting).

### 3. Create `profile.json`

`profile.json` is your knowledge base. The model is told to use only what is in it, so check it
carefully: mistakes there end up in your documents.

#### Start from this example

Save it as `profile.json` and replace the sample values with your own, including at least one
real job. These are the sections the generators need.

<!-- starter-profile -->
```json
{
  "meta": {
    "output_rules": {
      "never_fabricate": "Do not invent skills, employers, dates, degrees, certifications or metrics.",
      "never_use_em_dash": "Never use the em dash character."
    }
  },
  "personal_info": {
    "full_name": "Jane Doe",
    "email": "jane@example.com"
  },
  "summary_variants": {
    "SDE": "Software engineer with five years of experience building web services."
  },
  "skills": {
    "Languages": ["Python", "TypeScript"],
    "Tools": ["Git", "Docker"]
  },
  "work_experience": [
    {
      "company": "Example Co",
      "title_by_variant": { "SDE": "Software Engineer" },
      "start_date": "2021-03",
      "end_date": "Present",
      "bullets": [
        { "id": "example_api", "text": "Built the billing API used by every product team." }
      ]
    }
  ],
  "education": [
    {
      "degree": "Bachelor of Science in Computer Science",
      "institution": "Example University",
      "graduation date": "2020"
    }
  ],
  "cover_letter_building_blocks": {
    "generic_fallback_template": "Dear Hiring Manager, I am applying for the [ROLE TITLE] role at [COMPANY]."
  }
}
```

`summary_variants.SDE` is required, because it is the fallback for variants without their own
summary. The README generator also uses it.

#### Optional: let the builder add the rest

The profile builder reads your documents (`.pdf`, `.docx`, `.txt`, `.md`, `.json` or `.xml`)
and adds what it finds, following the shape of the file you started. PDFs must contain
selectable text, not scanned images.

**Do this on your own computer**, so your source documents never reach GitHub.
[Set up the local tool](#run-on-your-own-computer), then in a folder holding your `profile.json`:

    mkdir data
    cp ~/Documents/my-old-resume.pdf data/     # use copies: the builder deletes what it reads
    DATA=data KNOWLEDGE_BASE=profile.json KNOWLEDGE_BASE_DRAFT=profile.draft.json \
      python "$CAREER_COACH/generator.py" --generate profile

Compare `profile.draft.json` with `profile.json`. When it is right, replace `profile.json` with
it. Do the same whenever you have new information.

You can run the builder without step 1, but the draft may lack fields listed above, and the
generators stop with an error until you add them.

<details>
<summary>Running the builder as an action (private repositories only)</summary>

Documents committed to a public repository stay in its history, even if deleted later. In a
**private** repository, put them in `data/` and use:

```yaml
name: Build profile
on: workflow_dispatch
permissions:
  contents: read
jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
        with:
          persist-credentials: false
      - uses: BitwiseThought-net/LLM-Career-Coach/generate-profile@v1
        with:
          litellm-base-url: ${{ secrets.LITELLM_BASE_URL }}
          litellm-api-key: ${{ secrets.LITELLM_API_KEY }}
          litellm-model: ${{ vars.LITELLM_MODEL }}
          data-folder: data
          draft-output: profile.draft.json
      - uses: actions/upload-artifact@v6
        with:
          name: profile-draft
          path: profile.draft.json
```

Download the `profile-draft` artifact from the run, review it, and commit it as `profile.json`.
The action removes the files it read from the runner only, not from your repository.

</details>

When it is ready, add it to your repository with **Add file > Create new file**, named `profile.json`.
Your repository is public, so anyone can read it.

### 4. Add your secrets and variables

In your repository, open **Settings > Secrets and variables > Actions**.

| Kind | Name | Value |
|---|---|---|
| Secret | `LITELLM_BASE_URL` | Your proxy's URL, without `/v1` |
| Secret | `LITELLM_API_KEY` | A key for your proxy |
| Variable | `LITELLM_MODEL` | A model from step 2 |

See [Secrets and variables](#secrets-and-variables) for the details.

### 5. Allow pull requests

Under **Settings > Actions > General**, enable **Allow GitHub Actions to create and approve pull
requests**.

### 6. Add the workflow

Create `.github/workflows/auto-generate.yml` with this content:

```yaml
# Regenerates README.md, resumes and cover letters when profile.json or a template changes,
# then opens a pull request. Copy to .github/workflows/auto-generate.yml in your profile repository.
#
# Needs: profile.json, and the secrets LITELLM_BASE_URL and LITELLM_API_KEY.
# Optional variables: LITELLM_MODEL, CAREER_COACH_RUNNER.
# Also enable Settings > Actions > General > "Allow GitHub Actions to create and approve pull requests".
name: Generate files

on:
  push:
    branches: [main]
    # Only regenerate when an input changes, so merging the generated PR
    # does not start another run.
    paths:
      - profile.json
      - README.template.md
      - RESUME.template.md
      - .github/workflows/auto-generate.yml
  workflow_dispatch:

permissions:
  contents: read

concurrency:
  group: generate-files
  cancel-in-progress: true

env:
  VARIANTS: '["GENERIC", "SDE", "SDET"]'   # change to the variants in your profile.json

jobs:
  readme:
    name: Generate README.md
    runs-on: ${{ vars.CAREER_COACH_RUNNER || 'ubuntu-latest' }}
    timeout-minutes: 360
    steps:
      - name: Check out repository
        uses: actions/checkout@fbc6f3992d24b796d5a048ff273f7fcc4a7b6c09 # v5.1.0
        with:
          persist-credentials: false

      - name: Generate README.md
        uses: BitwiseThought-net/LLM-Career-Coach/generate-readme@v1
        with:
          litellm-base-url: ${{ secrets.LITELLM_BASE_URL }}
          litellm-api-key: ${{ secrets.LITELLM_API_KEY }}
          litellm-model: ${{ vars.LITELLM_MODEL || secrets.LITELLM_MODEL }}
          litellm-timeout: '3000'
          email-tag: BitwiseThought-net-LLM-Career-Coach   # change to your own tag, or delete this line

      - name: Save the result
        uses: actions/upload-artifact@cf430e030ddbb5b0abf93d22962f4752f3646cd9 # v7.0.2
        with:
          name: readme
          path: README.md
          if-no-files-found: error
          overwrite: true

  resumes:
    name: Generate Resume(s)
    runs-on: ${{ vars.CAREER_COACH_RUNNER || 'ubuntu-latest' }}
    timeout-minutes: 360
    steps:
      - name: Check out repository
        uses: actions/checkout@fbc6f3992d24b796d5a048ff273f7fcc4a7b6c09 # v5.1.0
        with:
          persist-credentials: false

      # Start empty, so the artifact holds only this job's new files and can't
      # overwrite another job's files with old copies.
      - name: Clear previously generated files
        run: rm -rf generated

      - name: Generate Resume(s)
        uses: BitwiseThought-net/LLM-Career-Coach/generate-resume@v1
        with:
          litellm-base-url: ${{ secrets.LITELLM_BASE_URL }}
          litellm-api-key: ${{ secrets.LITELLM_API_KEY }}
          litellm-model: ${{ vars.LITELLM_MODEL || secrets.LITELLM_MODEL }}
          litellm-timeout: '3000'
          variants: ${{ env.VARIANTS }}

      - name: Save the result
        uses: actions/upload-artifact@cf430e030ddbb5b0abf93d22962f4752f3646cd9 # v7.0.2
        with:
          name: resumes
          path: generated
          if-no-files-found: error
          overwrite: true

  cover-letters:
    name: Generate Coverletter(s)
    runs-on: ${{ vars.CAREER_COACH_RUNNER || 'ubuntu-latest' }}
    timeout-minutes: 360
    steps:
      - name: Check out repository
        uses: actions/checkout@fbc6f3992d24b796d5a048ff273f7fcc4a7b6c09 # v5.1.0
        with:
          persist-credentials: false

      # Start empty, so the artifact holds only this job's new files and can't
      # overwrite another job's files with old copies.
      - name: Clear previously generated files
        run: rm -rf generated

      - name: Generate Coverletter(s)
        uses: BitwiseThought-net/LLM-Career-Coach/generate-coverletter@v1
        with:
          litellm-base-url: ${{ secrets.LITELLM_BASE_URL }}
          litellm-api-key: ${{ secrets.LITELLM_API_KEY }}
          litellm-model: ${{ vars.LITELLM_MODEL || secrets.LITELLM_MODEL }}
          litellm-timeout: '3000'
          variants: ${{ env.VARIANTS }}

      - name: Save the result
        uses: actions/upload-artifact@cf430e030ddbb5b0abf93d22962f4752f3646cd9 # v7.0.2
        with:
          name: cover-letters
          path: generated
          if-no-files-found: error
          overwrite: true

  pull-request:
    name: Open a pull request
    needs: [readme, resumes, cover-letters]
    runs-on: ${{ vars.CAREER_COACH_RUNNER || 'ubuntu-latest' }}
    permissions:
      contents: write
      pull-requests: write
    steps:
      - name: Check out repository
        uses: actions/checkout@fbc6f3992d24b796d5a048ff273f7fcc4a7b6c09 # v5.1.0
        with:
          persist-credentials: false

      - name: Collect README.md
        uses: actions/download-artifact@9000827ccba6bdab643e8b6fd33ac0654aef8333 # v8.0.2
        with:
          name: readme

      - name: Collect resumes
        uses: actions/download-artifact@9000827ccba6bdab643e8b6fd33ac0654aef8333 # v8.0.2
        with:
          name: resumes
          path: generated

      - name: Collect cover letters
        uses: actions/download-artifact@9000827ccba6bdab643e8b6fd33ac0654aef8333 # v8.0.2
        with:
          name: cover-letters
          path: generated

      - name: Create a timestamp
        id: timestamp
        run: echo "value=$(date -u +'%Y-%m-%d %H:%M:%S UTC')" >> "$GITHUB_OUTPUT"

      - name: Open a pull request with the generated files
        uses: peter-evans/create-pull-request@5f6978faf089d4d20b00c7766989d076bb2fc7f1 # v8.1.1
        with:
          branch: auto/generate-files
          delete-branch: true
          add-paths: |
            generated
            README.md
          commit-message: "${{ steps.timestamp.outputs.value }} Regenerate resumes, cover letters and README.md"
          title: "Auto: regenerate files from profile.json"
          body: LLM output. Read the diff before merging.
```

This workflow is also in [`examples/client/.github/workflows/auto-generate.yml`](examples/client/.github/workflows/auto-generate.yml),
with the same content.

README, resumes and cover letters are generated in separate jobs, and a fourth job opens the pull
request once all three succeed. The first three can run at the same time, so your model server may
get several requests at once.

### 7. Run it, review and merge

Committing the workflow starts the first run. You can also use **Actions > Generate files > Run
workflow**. When it finishes, open the pull request, read it, and merge it.

- Resumes and cover letters are in `generated/`.
- `README.md` is your new profile page. It **replaces** the old one.

If a job fails, choose **Re-run failed jobs**. The jobs that succeeded are not generated again.

### 8. Keep it up to date

Edit `profile.json` or a template on `main`. The workflow runs again and opens or updates the pull
request. To change the layout, copy
[`README.template.md`](templates/README.template.md) or
[`RESUME.template.md`](templates/RESUME.template.md) to the root of your repository and edit it.

## Analyze a job description

The analysis compares a job description with your `profile.json` and reports:

- a fit score, one for each list when the posting separates (say) required and preferred. It is
  calculated from the lists below: matched counts in full, partial half, missing not at all;
- the qualifications you match, partly match (with the reason) and lack;
- a summary of your strengths and gaps;
- **online resources to upskill** for each partial or missing qualification, such as official docs, courses,
  tutorials and books. It prefers free ones and marks them **(Free)**.

### How it helps you fill experience gaps

1. Read **Partially Matched** and **Missing Qualifications** to see where your profile falls short.
2. Work through the **Upskill Resources** listed for each gap. Paid resources are marked too, where
   the model knows of no free one.
3. When you have really gained the skill, add it to `profile.json`, with a job bullet if you used it.
4. Run the analysis again to see the new score. Your workflow also regenerates your documents.

If you already have a skill that is listed as missing, your profile does not show it yet. Add it.

The scores and suggestions are a model's judgment. Check that links exist and that a resource
marked free really is.

The job description can be a URL, a file (`.pdf`, `.docx`, `.txt`, `.md`, `.json`, `.xml`) or
pasted text. Some job sites need a login or JavaScript. Paste the text for those.

### On your own computer (private)

Complete steps 2 and 3 of the quick start, [set up the local tool](#run-on-your-own-computer), then in the folder with your `profile.json`:

    KNOWLEDGE_BASE=profile.json \
    ANALYSIS_PROMPT_TEMPLATE="$CAREER_COACH/templates/ANALYSIS_PROMPT.template.txt" \
      python "$CAREER_COACH/generator.py" --analyze "job.pdf" > job-fit.md

### As an action

Add `.github/workflows/analyze-job-fit.yml` to your repository:

```yaml
name: Analyze job fit
on:
  workflow_dispatch:
    inputs:
      job:
        description: Job posting URL or text
        required: true
permissions:
  contents: read
jobs:
  analyze:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
        with:
          persist-credentials: false
      - uses: BitwiseThought-net/LLM-Career-Coach/analyze-job-fit@v1
        with:
          litellm-base-url: ${{ secrets.LITELLM_BASE_URL }}
          litellm-api-key: ${{ secrets.LITELLM_API_KEY }}
          litellm-model: ${{ vars.LITELLM_MODEL }}
          litellm-timeout: '3000'
          job-description: ${{ inputs.job }}
```

Choose **Actions > Analyze job fit > Run workflow**. The report appears in the run summary.

To also receive the report by email, as HTML and plain text, use
[`examples/client/.github/workflows/analyze-job-fit.yml`](examples/client/.github/workflows/analyze-job-fit.yml)
instead. It needs the email secrets listed in [Email](#email), and also the files
[`EMAIL.template.md`](examples/client/EMAIL.template.md) (the layout of the email, in the root of
your repository) and
[`.github/scripts/render-email.py`](examples/client/.github/scripts/render-email.py) (which fills it
in). Optional tests for them are in [`examples/client/tests`](examples/client/tests). See
[Email layout](#email-layout).
**In a public repository, anyone can read the report and the job you entered.**

## Send your results somewhere else

These are optional workflow steps that use `curl` and `git`, already present on GitHub's Ubuntu
runners. In `auto-generate.yml`, add them to the `pull-request` job, **after** the steps that
collect the generated files. To keep resumes and cover letters out of your repository, also remove
that job's **Open a pull request** step.

Store every address, password and token as a secret.

### Email

This sends the PDFs through **your own** mail account. Add the secrets `SMTP_URL`, `SMTP_USERNAME`,
`SMTP_PASSWORD` and `EMAIL_TO`. `SMTP_URL` looks like `smtps://smtp.example.com:465`, or
`smtp://smtp.example.com:587` for STARTTLS. Many providers require an app password.

The complete example, which sends the job-fit report as a formatted HTML email, is
[`examples/client/.github/workflows/analyze-job-fit.yml`](examples/client/.github/workflows/analyze-job-fit.yml).

<!-- step-email -->
```yaml
- name: Email the results
  env:
    SMTP_URL: ${{ secrets.SMTP_URL }}
    SMTP_USERNAME: ${{ secrets.SMTP_USERNAME }}
    SMTP_PASSWORD: ${{ secrets.SMTP_PASSWORD }}
    EMAIL_TO: ${{ secrets.EMAIL_TO }}
  run: |
    attachments=()
    while IFS= read -r -d '' file; do
      attachments+=(-F "file=@\"$file\";encoder=base64")
    done < <(find generated -type f -name '*.pdf' -print0)
    curl -sS --fail --ssl-reqd "$SMTP_URL" --user "$SMTP_USERNAME:$SMTP_PASSWORD" \
      --mail-from "<$SMTP_USERNAME>" --mail-rcpt "<$EMAIL_TO>" \
      -H "From: <$SMTP_USERNAME>" -H "To: <$EMAIL_TO>" -H "Subject: My latest documents" \
      -F '=(;type=multipart/mixed' -F '=The files are attached.' "${attachments[@]}" -F '=)'
```

### Webhook POST

Add the secrets `WEBHOOK_URL` and `WEBHOOK_TOKEN`. Each file is sent in a multipart field named
`files`. If your webhook needs no token, remove the `-H` line.

<!-- step-webhook -->
```yaml
- name: Send the results to a webhook
  env:
    WEBHOOK_URL: ${{ secrets.WEBHOOK_URL }}
    WEBHOOK_TOKEN: ${{ secrets.WEBHOOK_TOKEN }}
  run: |
    files=()
    while IFS= read -r -d '' file; do
      files+=(-F "files=@\"$file\"")
    done < <(find generated -type f -print0)
    curl -sS --fail-with-body --proto '=https' \
      -H "Authorization: Bearer $WEBHOOK_TOKEN" \
      "${files[@]}" "$WEBHOOK_URL"
```

### Push to another Git repository

Create the other repository with at least one commit. Make a fine-grained token limited to it, with
**Contents: Read and write**, and save it as the secret `DELIVERY_TOKEN`.

<!-- step-git -->
```yaml
- name: Push the results to another repository
  env:
    DELIVERY_TOKEN: ${{ secrets.DELIVERY_TOKEN }}
    REPO_URL: https://github.com/CLIENT_USERNAME/my-applications.git
  run: |
    auth=$(printf 'x-access-token:%s' "$DELIVERY_TOKEN" | base64 -w0)
    echo "::add-mask::$auth"
    export GIT_CONFIG_COUNT=1
    export GIT_CONFIG_KEY_0=http.https://github.com/.extraHeader
    export GIT_CONFIG_VALUE_0="Authorization: Basic $auth"
    dest="$RUNNER_TEMP/delivery"
    git clone --quiet --depth 1 "$REPO_URL" "$dest"
    mkdir -p "$dest/resumes"
    cp -R generated/. "$dest/resumes/"
    cd "$dest"
    git add -A
    if git diff --cached --quiet; then exit 0; fi
    git -c user.name="github-actions[bot]" \
      -c user.email="41898282+github-actions[bot]@users.noreply.github.com" \
      commit -qm "Deliver results"
    git push -q origin HEAD
```

For local runs, the tool can also push by itself with `OUTPUT_REPO`. See
[Run on your own computer](#run-on-your-own-computer).

### Send a job-fit report

In `analyze-job-fit.yml`, add `id: fit` to the analysis step. The report's path is then
`${{ steps.fit.outputs.report }}`. For example, to POST it:

<!-- step-report -->
```yaml
- name: Send the report to a webhook
  env:
    WEBHOOK_URL: ${{ secrets.WEBHOOK_URL }}
    REPORT: ${{ steps.fit.outputs.report }}
  run: curl -sS --fail-with-body --proto '=https' -F "files=@\"$REPORT\"" "$WEBHOOK_URL"
```

To email it, use the email step, add `REPORT: ${{ steps.fit.outputs.report }}` under `env:`, and
replace the loop with `attachments=(-F "file=@\"$REPORT\";encoder=base64")`.

## Customize your documents

### Variants and file names

A variant is a version of your resume and cover letter aimed at a kind of role. Name them with
`variants`, a JSON array such as `'["SDE", "SDET", "Product Manager"]'`. The default is
`["SDE", "SDET"]`. In `profile.json`, each variant can have:

- `summary_variants.<variant>`: its summary.
- `title_by_variant.<variant>` on each job: the title shown. Without it, the first title is used.
- `variant_settings.<variant>.skills_heading`: the heading of the skills section.
- `variant_settings.<variant>.job_acronym`: what appears in file names. Set it to `""` for a
  general resume with no suffix or subfolder.

The model writes every variant from the same facts. Cover letters start from
`cover_letter_building_blocks.generic_fallback_template`.

A job bullet whose `id` ends in `_alt` or `_variant` is left out of generated resumes.

`naming-template` sets file paths below the output folder. The actions' default for resumes is
`<{JobAcronym}/>{FirstName} {LastName} Resume< ({JobAcronym})>.{Extension}`. A part in `< >`
disappears when its value is empty. Placeholders: `{FirstName}`, `{LastName}`, `{Email}`,
`{JobAcronym}`, `{Extension}` and `{datetime.now}` (also `{datetime.now.year}`, `.month`, `.day`).

### Certifications

Items in an optional `certifications` list appear under Education, newest first:

```json
"certifications": [
  { "name": "Practical GitHub Actions", "issuer": "LinkedIn Learning",
    "type": "Certificate of Completion", "issue_date": "2026-11-08" }
]
```

`name` and `issuer` are required. Set `include_in_resume_education` or
`include_in_readme_education` to `false` to leave one out.

### Templates

| Action | `template` blank | `template` set |
|---|---|---|
| resume | `RESUME.template.md` in your repo, else [bundled](templates/RESUME.template.md) | must exist, or the step fails |
| README | `README.template.md` in your repo, else [bundled](templates/README.template.md) | must exist, or the step fails |
| job fit | `ANALYSIS_PROMPT.template.txt` in your repo, else [bundled](templates/ANALYSIS_PROMPT.template.txt) | must exist, or the step fails |

Cover letters use `cover_letter_building_blocks.generic_fallback_template` from `profile.json`.

### Email layout

Full guide, with examples and troubleshooting: [docs/email-template.md](docs/email-template.md).

The email that `analyze-job-fit.yml` sends is laid out by `EMAIL.template.md` in the root of your
repository, so you can change it without editing the workflow. Copy the
[bundled default](templates/EMAIL.template.md) to start. If the file is missing, a built-in copy of
the default is used.

The template has three parts:

- **Subject**: a first line such as `Subject: Fit for {{JOB_SHORT}}`. Without it, the subject is
  `Job fit analysis: <run URL>`.
- **Style**: one `<style>` block of CSS, used for the HTML email only.
- **Body**: Markdown. The HTML email is this Markdown rendered by GitHub; the plain-text email is the
  same Markdown as written.

Text in `<!-- -->` comments is removed. Placeholders are written `{{NAME}}`:

| Placeholder | Value |
|---|---|
| `{{REPORT}}` | The whole job-fit report, as Markdown |
| `{{JOB}}` | The job URL or text you entered, which may be many lines |
| `{{JOB_SHORT}}` | The first line of `{{JOB}}`, at most 80 characters; the one to use in the subject |
| `{{RUN_URL}}`, `{{RUN_ID}}` | The link to, and number of, the workflow run |
| `{{REPOSITORY}}` | `owner/name` of the repository |
| `{{DATE}}` | The run date in UTC, as `YYYY-MM-DD` |

An unknown name is left as typed and shows a warning in the run log. A value is never searched for
more placeholders, so a job posting containing `{{REPORT}}` stays as it is.

## Actions and inputs

The [Marketplace](https://github.com/marketplace/actions/llm-career-coach) action is the root action below.

Use the root action and choose a `task`:

```yaml
- uses: actions/checkout@v5
- uses: BitwiseThought-net/LLM-Career-Coach@v1
  with:
    task: resume   # resume, coverletter, readme, analyze or profile
    litellm-base-url: ${{ secrets.LITELLM_BASE_URL }}
    litellm-api-key: ${{ secrets.LITELLM_API_KEY }}
    litellm-model: ${{ vars.LITELLM_MODEL }}
```

Each task is also a separate action, such as `BitwiseThought-net/LLM-Career-Coach/generate-resume@v1`:

| Action | `task` | Result |
|---|---|---|
| `generate-resume` | `resume` | pdf, docx, txt, md and json per variant, in `generated/` |
| `generate-coverletter` | `coverletter` | pdf, docx and txt per variant, in `generated/` |
| `generate-readme` | `readme` | `README.md` |
| `analyze-job-fit` | `analyze` | A report in the run summary, and its path in the `report` output |
| `generate-profile` | `profile` | A new or updated profile from the documents in `data/` |

The actions only write files on the runner. Your workflow decides whether to open a pull
request, commit or upload them. Before calling the model, each action checks that your proxy is
reachable and accepts the key, and warns if it does not list the model. A reply that fails
validation is requested once more.

### Inputs

Inputs for every action:

| Input | Default | Meaning |
|---|---|---|
| `litellm-base-url` | required | Your proxy's URL, without `/v1` |
| `litellm-api-key` | required | A key for your proxy |
| `litellm-model` | `qwen3.8:latest` | Model name |
| `litellm-max-tokens` | `10000` | Maximum output tokens per call |
| `ollama-num-ctx` | `16384` | Ollama context window |
| `litellm-timeout` | `550` | Seconds to wait for a reply |
| `litellm-keep-alive` | `30m` | How long Ollama keeps the model loaded |
| `knowledge-base` | `profile.json` | Path or URL of your profile |
| `knowledge-base-token` | none | Token for a private profile URL |
| `preflight` | `true` | Check the proxy first |
| `working-directory` | `.` | Folder holding your files |
| `python-version` | `3.12` | Python used to run the tool |

Task inputs (the root action accepts all of them, plus `task`):

| Input | Tasks | Default |
|---|---|---|
| `variants` | resume, cover letter | `["SDE", "SDET"]` |
| `output-folder` | resume, cover letter | `generated` |
| `naming-template` | resume, cover letter | see [file names](#variants-and-file-names) |
| `template` | resume, README, analyze | your copy, else bundled |
| `output` | README | `README.md` |
| `email-tag` | README | none; adds `+tag` to the email link |
| `job-description` | analyze | required |
| `data-folder` | profile | `data` |
| `draft-output` | profile | `profile.json` (overwrites it) |

## Run on your own computer

You need Git, Python 3.10 or later and a Unix-like shell (macOS, Linux or WSL).

    git clone https://github.com/BitwiseThought-net/LLM-Career-Coach.git
    cd LLM-Career-Coach
    python3 -m venv .venv && . .venv/bin/activate
    pip install --require-hashes -r requirements.lock
    cp tools/.env.template tools/.env    # fill in your URL and key
    set -a; . tools/.env; set +a
    export CAREER_COACH="$PWD"

Then change to the folder with your `profile.json`. Settings are environment variables: add
`LITELLM_MODEL` or `LITELLM_TIMEOUT` to `tools/.env` if you need them. To generate documents:

    export KNOWLEDGE_BASE=profile.json
    RESUME_TEMPLATE="$CAREER_COACH/templates/RESUME.template.md" \
      python "$CAREER_COACH/generator.py" --generate resume,cover_letter

For the README, use `--generate readme` with `README_TEMPLATE`. It overwrites `README.md`.
Always pass `--generate` or `--analyze`; with neither, the tool tries to generate everything.

Settings are named like the inputs: `VARIANTS`, `OUTPUT_FOLDER`, `RESUME_NAMING_TEMPLATE`,
`COVERLETTER_NAMING_TEMPLATE`, `EMAIL_TAG_ADDRESS`, `KNOWLEDGE_BASE_URL_TOKEN`.
These are available only when running locally:

- `CHECK_DOCX_PAGES=true` checks Word files for blank pages. It needs LibreOffice.
- `OUTPUT_REPO` (a Git URL) writes documents into a clone of that repository, commits and pushes.
  Related: `OUTPUT_REPO_BRANCH`, `OUTPUT_REPO_USER`, `OUTPUT_REPO_TOKEN`,
  `OUTPUT_REPO_AUTHOR_NAME`, `OUTPUT_REPO_AUTHOR_EMAIL`, `OUTPUT_REPO_COMMIT_MESSAGE`,
  `OUTPUT_REPO_CLONE_DIR` and `OUTPUT_REPO_PUSH=false`. Set the author name and email yourself.

### Ask a `coach` agent in your own shell

Instead of typing the commands above, you can install a custom shell
([agentic-shell](https://github.com/BitwiseThought-net/agentic-shell)) with a `coach` agent. It
works on Linux, macOS and Windows. You need your LiteLLM server or a local Ollama. The install script adds Git and
Python 3.10 or later if they are missing.

Get this repository (with Git, or **Code > Download ZIP** on GitHub if you do not have Git yet).
Then, in its folder, on Linux, macOS or WSL:

    bash install_shell.sh

Or on Windows, in PowerShell:

    powershell -ExecutionPolicy Bypass -File .\install_shell.ps1

Missing tools are installed with your package manager (`apt`, `dnf`, `yum`, `pacman`, `zypper`,
`apk` or Homebrew), which may ask for your `sudo` password, or with `winget` on Windows. On macOS
without [Homebrew](https://brew.sh), install it first if Git or Python is missing.

The installer creates a `career-coach` folder in your home directory (or the folder you name).
The shell is downloaded to `tools/agentic-shell`. Set `LITELLM_BASE_URL`, `LITELLM_API_KEY` and
`MODEL_NAME` (a model your backend lists) in `tools/.env` (created from `tools/.env.template` if you have none).
The shell and the coach both use it.
LiteLLM is the default. To use a local Ollama instead, uncomment the Option B lines in that file.
With Ollama, raise its context length (`OLLAMA_CONTEXT_LENGTH`) if long profiles get cut off. Put your resumes in the career folder's `data/`, then run
the start command the installer printed. Ordinary commands work as usual, and the agent answers when you ask:

    custom-shell> @coach build my profile
    custom-shell> @coach write my resume
    custom-shell> @coach write a cover letter for the SDET variant
    custom-shell> @coach how well do I fit job.txt?

- Building a profile writes `profile.draft.json`. Check it, then rename it to `profile.json`.
  Unlike the builder run by hand, your documents in `data/` are kept.
- Documents go to `generated/`. The job-fit report is also saved there.
- A job can be a URL or a file in that folder. Cover letters are built from your profile, not
  from a particular posting.
- The shell shows a task's output when it finishes, which can take many minutes.
- The agent may run only the `career-coach` command, which you can also run yourself.

## Secrets and variables

Replace `CLIENT_USERNAME` with your GitHub username.
For a repository other than your profile repository, replace the second `CLIENT_USERNAME` with its name.

**Never type a key, token or private URL into a workflow file, `profile.json` or a template.**
Store it as a secret and refer to it by name.

### Secrets

Open `https://github.com/CLIENT_USERNAME/CLIENT_USERNAME/settings/secrets/actions`,
choose **New repository secret**, enter the name and value, then choose **Add secret**.

| Secret name | Action input | Needed | Value |
|---|---|---|---|
| `LITELLM_BASE_URL` | `litellm-base-url` | Always | Base URL of your LiteLLM proxy, without `/v1`. Use `https://` if it is reached over the internet. |
| `LITELLM_API_KEY` | `litellm-api-key` | Always | A key that your proxy accepts. |
| `KNOWLEDGE_BASE_URL_TOKEN` | `knowledge-base-token` | Only for a private `knowledge-base` URL | A fine-grained token limited to that one repository, with read-only **Contents** access. |

GitHub does not show a secret again after you save it. To change one, update it with a new value.

With the [GitHub CLI](https://cli.github.com), you can do the same. Each command prompts for the
value, which keeps it out of your shell history:

    gh secret set LITELLM_BASE_URL --repo CLIENT_USERNAME/CLIENT_USERNAME
    gh secret set LITELLM_API_KEY --repo CLIENT_USERNAME/CLIENT_USERNAME

### Variables (not sensitive)

Open `https://github.com/CLIENT_USERNAME/CLIENT_USERNAME/settings/variables/actions`
and choose **New repository variable**. Variables are readable as plain text, so do not put
secrets here.

| Variable name | Used for | Default |
|---|---|---|
| `LITELLM_MODEL` | `litellm-model` | `qwen3.8:latest` |
| `CAREER_COACH_RUNNER` | The job's `runs-on` | `ubuntu-latest` |

### Choosing a model

Set `LITELLM_MODEL` to a model your proxy serves, such as `llama3.3`. A repository **variable** is
the right place, because a model name is not sensitive. The quick start workflow also reads a secret
of that name if no variable is set. Left unset, the actions use `qwen3.8:latest`.

To list the models your key can use, from a clone of this repository:

    cd tools
    cp .env.template .env    # then fill in your URL and key
    ./getModels.sh

`tools/.env` is ignored by git. Do not commit it.

### Passing values to the actions

Saving a secret or variable does nothing until the workflow passes it to a step. The
[quick start workflow](#6-add-the-workflow) already passes
`LITELLM_BASE_URL`, `LITELLM_API_KEY`, `LITELLM_MODEL` and `CAREER_COACH_RUNNER`.
A second copy is in [`examples/client/`](examples/client).
For anything else, add a line under `with:` in **each** step that needs it:

```yaml
        with:
          litellm-base-url: ${{ secrets.LITELLM_BASE_URL }}
          litellm-api-key: ${{ secrets.LITELLM_API_KEY }}
          knowledge-base: ${{ vars.KNOWLEDGE_BASE }}                      # optional
          knowledge-base-token: ${{ secrets.KNOWLEDGE_BASE_URL_TOKEN }}   # optional
```

### Protecting the key

- Give this workflow its own key instead of your LiteLLM master key. If your proxy has
  virtual keys enabled, limit the key to the model you use. You can then revoke it on its own.
- If a key or token may have leaked, revoke it first, then save the replacement as the secret.
- GitHub masks secret values in logs, but not the contents of `profile.json` or model output.

## Troubleshooting

### Long model requests

Each completion is a single request that returns nothing until the model has finished. A local
model can take many minutes, and every hop between the runner and the model has its own limit.
All of them must allow for the slowest request.

| Error in the step log | Likely cause | Fix |
|---|---|---|
| `Request timed out` | The model took longer than `litellm-timeout` (default 550 seconds). | Raise `litellm-timeout` **and** the proxy limits below. |
| `LiteLLM returned an error (HTTP 504)` | A reverse proxy gave up waiting. | Raise the proxy's read timeout. |
| `Connection error` after about 4 minutes per attempt | An idle connection from a GitHub-hosted runner was probably dropped. | Use a current `@v1`, which sends TCP keepalives. |

A failed request is tried three times in all, so a step that times out runs for about three
times `litellm-timeout`. For example, about 28 minutes at the default of 550.

#### 1. Nginx Proxy Manager

Under **Hosts > Proxy Hosts**, edit your LiteLLM host, open the **Advanced** tab (a gear icon in
some versions), and add the following to the custom Nginx configuration. If these directives are
already there, change their values instead of adding them twice.

```nginx
proxy_connect_timeout 600s;
proxy_send_timeout    3600s;
proxy_read_timeout    3600s;
send_timeout          3600s;
client_max_body_size  100M;
```

Save the host. `proxy_read_timeout` is the important one here. A value of `600s` cuts off any
reply that takes longer than 10 minutes, whatever `litellm-timeout` says.

#### 2. Your workflow

Add `litellm-timeout` under `with:` in **each** generate step:

```yaml
        with:
          litellm-base-url: ${{ secrets.LITELLM_BASE_URL }}
          litellm-api-key: ${{ secrets.LITELLM_API_KEY }}
          litellm-timeout: '3000'
```

Keep it lower than the proxy's read timeout. A job on a GitHub-hosted runner also ends after
6 hours at most.

#### 3. LiteLLM

If your LiteLLM `config.yaml` sets a request timeout, make it at least as large, then restart
LiteLLM:

```yaml
litellm_settings:
  request_timeout: 3000
```

#### 4. Run again and measure

Start a new run from the **Actions** tab. Your Ollama logs show how long each request takes.
Use that to lower the timeouts, leaving a comfortable margin.

If requests are still too slow, try a smaller or faster model with `LITELLM_MODEL`, and check the
quality of its output. Lowering `litellm-max-tokens` also limits generation time, but can cut a
document short.

## Privacy

In a public repository, generated files, run logs and artifacts are visible to others, and
failed model output is printed to the log. It can contain anything in `profile.json`.

## Development

    pip install -r requirements-test.txt
    pytest --testmon-noselect

### Dependencies

The actions install the exact versions in `requirements.lock` and check their hashes. After
changing `requirements.txt`, or to take updates, regenerate it with
[uv](https://docs.astral.sh/uv/). Set the date about two weeks back, so that very new releases
are left out:

    uv pip compile requirements.txt --universal --python-version 3.10 \
      --generate-hashes --exclude-newer YYYY-MM-DD --upgrade -o requirements.lock

### Releasing

Client workflows use `@v1`. This repository must be public for another account to use it.

For each compatible release, add a new version tag and move `v1` to it:

    git tag v1.0.1 && git tag -f v1
    git push origin v1.0.1 && git push -f origin v1

## License

[Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International](LICENSE.md)
(CC BY-NC-SA 4.0).
