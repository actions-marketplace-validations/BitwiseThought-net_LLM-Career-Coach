#!/usr/bin/env bash
# Publish a new version: create a fixed tag (v1.2.3) and move the major tag (v1)
# that client workflows use, both at the current commit of origin/main.
set -euo pipefail

usage() {
  cat <<'USAGE'
Usage: tools/publish.sh [patch|minor|major|X.Y.Z] [options]

  patch   compatible bug fix (default)   v1.0.0 -> v1.0.1
  minor   compatible new feature         v1.0.1 -> v1.1.0
  major   breaking change                v1.1.0 -> v2.0.0
  X.Y.Z   an exact version

Options:
  -n, --dry-run   show what would happen, change nothing
  -y, --yes       do not ask for confirmation
  -t, --test      run the tests first (needs requirements-test.txt installed)
  -h, --help      show this help
USAGE
}

die() { echo "Error: $*" >&2; exit 1; }

bump=patch dry_run=false assume_yes=false run_tests=false
for arg in "$@"; do
  case "$arg" in
    patch|minor|major) bump="$arg" ;;
    -n|--dry-run) dry_run=true ;;
    -y|--yes) assume_yes=true ;;
    -t|--test) run_tests=true ;;
    -h|--help) usage; exit 0 ;;
    *)
      [[ "${arg#v}" =~ ^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)$ ]] || { usage >&2; die "unknown argument '$arg'"; }
      bump="${arg#v}" ;;
  esac
done

cd "$(git rev-parse --show-toplevel 2>/dev/null)" || die "not inside a git repository"

# Only publish exactly what is on origin/main.
[ "$(git symbolic-ref --short -q HEAD || true)" = "main" ] || die "switch to the main branch first"
[ -z "$(git status --porcelain)" ] || die "you have uncommitted or untracked files"
git fetch --quiet origin main
[ "$(git rev-parse HEAD)" = "$(git rev-parse FETCH_HEAD)" ] ||
  die "main differs from origin/main. Pull (the Tests workflow commits badges) or push first."

# The remote's tags are the truth: a stale local tag must not pick the version.
remote_tags="$(git ls-remote --tags --refs origin | sed 's#.*refs/tags/##')"
latest="$(printf '%s\n' "$remote_tags" | grep -E '^v[0-9]+\.[0-9]+\.[0-9]+$' | sed 's/^v//' |
  sort -t. -k1,1n -k2,2n -k3,3n | tail -n 1 || true)"

case "$bump" in
  patch|minor|major)
    if [ -z "$latest" ]; then
      next=1.0.0
    else
      IFS=. read -r major minor patch <<<"$latest"
      case "$bump" in
        patch) next="$major.$minor.$((patch + 1))" ;;
        minor) next="$major.$((minor + 1)).0" ;;
        major) next="$((major + 1)).0.0" ;;
      esac
    fi ;;
  *) next="$bump" ;;
esac
tag="v$next"
major_tag="v${next%%.*}"

if printf '%s\n' "$remote_tags" | grep -qx "$tag"; then
  die "$tag already exists. Version tags are never moved."
fi
# The major tag must not go backwards to an older version.
newest_in_major="$(printf '%s\n%s\n' "$remote_tags" "$tag" | grep -E "^$major_tag\.[0-9]+\.[0-9]+$" |
  sed 's/^v//' | sort -t. -k1,1n -k2,2n -k3,3n | tail -n 1)"
[ "v$newest_in_major" = "$tag" ] || die "$tag is older than v$newest_in_major, so $major_tag would move backwards"

echo "Latest version: ${latest:+v}${latest:-none}"
echo "New version:    $tag"
echo "Moves:          $major_tag"
echo "Commit:         $(git log -1 --format='%h %s')"
if [ -n "$latest" ] && [ "${latest%%.*}" != "${next%%.*}" ]; then
  echo "Note: clients stay on v${latest%%.*} until they change their workflows to @$major_tag."
fi

if $run_tests; then
  echo "Running tests..."
  python3 -m pytest -q -o addopts= -p no:cacheprovider || die "tests failed; nothing was published"
  [ -z "$(git status --porcelain)" ] || die "the tests changed files; nothing was published"
fi

if $dry_run; then
  echo "Dry run: nothing was tagged or pushed."
  exit 0
fi
if ! $assume_yes; then
  read -r -p "Publish $tag? [y/N] " answer || answer=""
  [[ "$answer" =~ ^[Yy]$ ]] || die "cancelled"
fi

git tag -f -a "$tag" -m "Release $tag" >/dev/null   # -f only replaces an unpushed local leftover
git tag -f "$major_tag" >/dev/null
# Both tags update together or not at all. Only the major tag may be overwritten.
if ! git push --quiet --atomic origin "refs/tags/$tag" "+refs/tags/$major_tag"; then
  git tag -d "$tag" >/dev/null
  git fetch --quiet --force origin "refs/tags/$major_tag:refs/tags/$major_tag" 2>/dev/null || git tag -d "$major_tag" >/dev/null
  die "push failed; nothing was published"
fi

url="$(git remote get-url origin | sed -E 's#^git@github\.com:#https://github.com/#; s#\.git$##')"
echo "Published $tag and moved $major_tag."
echo "To list it on the Marketplace, draft a release from the tag and tick the Marketplace box:"
echo "  $url/releases/new?tag=$tag"
