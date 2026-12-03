#!/usr/bin/env bash
# Disposable hosted witness. Derived from R4's corrected carrier; keep out of the candidate.
set -euo pipefail
umask 077
[[ $# == 3 ]]
head=$1 arch=$2 tree=$3
[[ "$head" =~ ^[a-f0-9]{40}$ && "$tree" =~ ^[a-f0-9]{40}$ ]]
case "$arch" in
  amd64) machine=x86_64 ;;
  arm64) machine=aarch64 ;;
  *) exit 2 ;;
esac
[[ $(uname -sm) == "Linux $machine" ]]
[[ $(git rev-parse HEAD) == "$head" ]]
[[ $(git rev-parse 'HEAD^{tree}') == "$tree" ]]
checkout_status=$(git status --porcelain)
[[ -z "$checkout_status" ]]
printf 'source=%s tree=%s host=%s\n' "$head" "$tree" "$machine"

root=$(mktemp -d "${RUNNER_TEMP:?}/gci-native.XXXXXX")
trap 'rm -rf -- "$root"' EXIT
mkdir "$root/context" "$root/docker-config"
unset DOCKER_HOST DOCKER_CONTEXT DOCKER_AUTH_CONFIG DOCKER_TLS_VERIFY DOCKER_CERT_PATH
unset BUILDX_CONFIG BUILDX_BUILDER
export DOCKER_CONFIG="$root/docker-config" DOCKER_BUILDKIT=1
[[ $(timeout --kill-after=5s 30s docker info --format '{{.OSType}}/{{.Architecture}}') == "linux/$machine" ]]
builder=$(timeout --kill-after=5s 30s docker buildx inspect default)
grep -qxE 'Driver:[[:blank:]]+docker' <<< "$builder"
printf 'native local Docker daemon: linux/%s, driver=docker\n' "$machine"

# Only the Dockerfile inputs. Never archive the fixture directories or the witness itself.
# Match a normal Git checkout without removing the private umask on the scratch directory.
# Docker COPY preserves file permissions; the final image runs as a non-owner.
git -c tar.umask=0022 archive --format=tar "$head" .dockerignore Dockerfile pyproject.toml uv.lock collector bin scan.py |
  tar --extract --same-permissions --no-same-owner --file=- --directory="$root/context"
image="gci-native-check:${head:0:12}-$arch"
build() {
  timeout --kill-after=5s 600s docker buildx build --builder default --load \
    --progress=plain --no-cache --pull --platform "linux/$arch" \
    --build-arg "GCINSIGHT_SOURCE_REVISION=$head" "$@" "$root/context"
}

# Red first: change exactly one approved wheel hash in an otherwise untouched context.
cp -p "$root/context/uv.lock" "$root/clean.lock"
python3 -I - "$root/context/uv.lock" <<'PY'
import pathlib, re, sys, tomllib
p = pathlib.Path(sys.argv[1])
raw = p.read_bytes()
package, = [pkg for pkg in tomllib.loads(raw.decode())['package'] if pkg['name'] == 'urllib3']
wheel, = package['wheels']
real = wheel['hash'].encode()
wrong = b'sha256:' + b'0' * 64
assert re.fullmatch(rb'sha256:[0-9a-f]{64}', real) and raw.count(real) == 1 and real != wrong
p.write_bytes(raw.replace(real, wrong, 1))
PY
rc=0
build --target deps > "$root/hash-red.log" 2>&1 || rc=$?
printf 'tampered deps build exit=%s (required: 1)\n' "$rc"
[[ "$rc" == 1 ]]
# Require the pinned uv diagnosis on the failed installer vertex, not an export or pull failure.
# Do not publish raw logs, even on failure.
python3 -I - "$root/hash-red.log" "$root/clean.lock" <<'PY'
import pathlib, re, sys, tomllib
log = pathlib.Path(sys.argv[1]).read_text(errors='replace')
lock = tomllib.loads(pathlib.Path(sys.argv[2]).read_text())
package, = [item for item in lock['package'] if item['name'] == 'urllib3']
wheel, = package['wheels']
vertex = re.search(
    r'^#(\d+) \[deps \d+/\d+\] RUN \["/usr/local/bin/uv",[ \t]*"pip",[ \t]*"install",',
    log, re.M,
)
if not vertex:
    sys.exit('Did not reach the real deps uv pip install vertex')
lines = '\n'.join(line for line in log.splitlines() if line.startswith(f'#{vertex[1]} '))
if not (re.search(r'^#\d+ ERROR:', lines, re.M) and re.search(
    r'Hash mismatch for `[^`\n]*urllib3[^`\n]*`[^\n]*\n.*?Expected:[ \t]*\n.*?(?:sha256:)?\b'
    + '0' * 64 + r'\b.*?Computed:[ \t]*\n.*?(?:sha256:)?\b'
    + re.escape(wheel['hash'].removeprefix('sha256:')) + r'\b',
    lines, re.S,
)):
    sys.exit('No installer proof of the changed urllib3 hash versus the original wheel hash')
print('deps uv pip install refused the tampered urllib3 wheel hash')
PY
mv "$root/clean.lock" "$root/context/uv.lock"
git show "$head:uv.lock" | cmp -s - "$root/context/uv.lock"

# Green: same native builder and local-only load, exact restored context.
rc=0
build --tag "$image" > "$root/build-green.log" 2>&1 || rc=$?
printf 'unchanged full build exit=%s (required: 0)\n' "$rc"
[[ "$rc" == 0 ]]
inspect() {
  timeout --kill-after=5s 30s docker image inspect --format "$1" "$image"
}
[[ $(inspect '{{.Os}}/{{.Architecture}}') == "linux/$arch" ]]
[[ $(inspect '{{index .Config.Labels "org.opencontainers.image.revision"}}') == "$head" ]]
timeout --kill-after=5s 30s docker run --rm --network none --entrypoint python3 "$image" -c '
import importlib.util, os, pathlib, platform, shutil, sys
import boto3, botocore
assert platform.machine() == sys.argv[1] and sys.version_info[:2] == (3, 15)
assert os.getuid() == 10001
assert all(pathlib.Path(mod.__file__).resolve().is_relative_to("/app/vendor") for mod in (boto3, botocore))
assert not any(shutil.which(tool) for tool in ("sh", "aws", "uv", "pip", "apk", "apt", "dnf"))
assert importlib.util.find_spec("pip") is None and importlib.util.find_spec("ensurepip") is None
print("native Python 3.15, non-root, vendored SDK, no shell, installer or AWS CLI")
' "$machine"
timeout --kill-after=5s 30s docker run --rm --network none "$image" --help > "$root/help.txt"
grep -qF 'usage: scan.py' "$root/help.txt"
inspect 'image={{.Id}}; arch={{.Architecture}}; user={{.Config.User}}'
printf 'source=%s tree=%s platform=linux/%s no-publish; offline help passed\n' "$head" "$tree" "$arch"
