#!/usr/bin/env bash
# Cut a release: scripts/release.sh 1.0.0-beta.6
#
# 1. Bumps the version on a chore/release-<version> branch and opens a PR into
#    develop that GitHub auto-merges once CI passes (no polling by hand).
# 2. Opens the release PR develop -> main and merges it (its CI is skipped:
#    develop's tree was already tested on the develop push).
# 3. Tags main v<version>; the tag push publishes the Docker image.
set -euo pipefail

version="${1:-}"
if [[ ! "$version" =~ ^[0-9]+\.[0-9]+\.[0-9]+(-(alpha|beta|rc)\.[0-9]+)?$ ]]; then
  echo "usage: $0 X.Y.Z[-beta.N]   (semver, as in the git tag without the v)" >&2
  exit 2
fi
# PEP 440 spelling for pyproject.toml: 1.0.0-beta.6 -> 1.0.0b6
pep440="$(sed -E 's/-alpha\./a/; s/-beta\./b/; s/-rc\./rc/' <<<"$version")"
tag="v$version"
branch="chore/release-$version"

cd "$(git rev-parse --show-toplevel)"
if [[ -n "$(git status --porcelain --untracked-files=no)" ]]; then
  echo "commit or stash your changes first" >&2
  exit 1
fi
git fetch -q --tags origin
if git rev-parse -q --verify "refs/tags/$tag" >/dev/null; then
  echo "$tag already exists" >&2
  exit 1
fi

wait_merged() { # PR number; up to 30 min
  for _ in $(seq 1 180); do
    state="$(gh pr view "$1" --json state -q .state)"
    case "$state" in
      MERGED) return 0 ;;
      CLOSED) echo "PR #$1 was closed" >&2; return 1 ;;
    esac
    sleep 10
  done
  echo "PR #$1 not merged after 30 min: check its CI" >&2
  return 1
}

echo "== bump to $version ($pep440)"
git switch -q develop
git pull -q --ff-only origin develop
git switch -q -c "$branch"
sed -i.bak -E "s/^version = \".*\"/version = \"$pep440\"/" pyproject.toml
sed -i.bak -E "s/\"version\": \"[^\"]*\"/\"version\": \"$version\"/" web/package.json
rm -f pyproject.toml.bak web/package.json.bak
uv lock -q
git commit -qam "chore: $version"
git push -q -u origin "$branch"
bump_pr="$(gh pr create --base develop --title "chore: $version" --body "Version bump for $tag." | grep -o '[0-9]*$')"
gh pr merge "$bump_pr" --auto --merge --delete-branch
echo "== waiting for CI on #$bump_pr to pass and auto-merge"
wait_merged "$bump_pr"

echo "== release PR develop -> main"
git switch -q develop
git pull -q --ff-only origin develop
git branch -q -D "$branch" 2>/dev/null || true
release_pr="$(gh pr create --base main --head develop --title "Release $version" --body "Release $tag." | grep -o '[0-9]*$')"
gh pr merge "$release_pr" --merge
wait_merged "$release_pr"

echo "== tag $tag"
git fetch -q origin main
git tag -a "$tag" origin/main -m "$version"
git push -q origin "$tag"
echo "Pushed $tag. Image build: gh run list --workflow docker.yml --limit 1"
