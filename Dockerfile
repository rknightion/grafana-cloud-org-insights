# Collector image.
#
# Two deliberate properties, both load-bearing:
#
#   1. ONE HASH-PINNED DEPENDENCY TREE. boto3 (with botocore and its transitive pins) is the only
#      third-party runtime import. The builder exports just the locked runtime graph and installs
#      it with `--require-hashes --no-deps --only-binary=:all:`. Neither uv nor pip is in the final
#      image. `emit/mimir.py` still hand-rolls protobuf and snappy rather than adding a dependency.
#
#   2. THERE IS NO AWS CLI. Every S3, SSM and CloudWatch Logs call goes through `collector/awsio.py`,
#      the one boto3 boundary. This removed the previous CLI installer stage, and with it the
#      arch-specific zip download and the runtime dependency on `aws` being on PATH. An image that
#      lost the dependency fails at the first S3 read, which is why `--dry-run` parity below is the
#      gate that catches it.
#
# Build for the platform the task runs on. Fargate ARM64 is ~20% cheaper than x86 for identical work
# and the collector is pure Python, so there is no reason to pay for x86:
#
#   docker build --platform linux/arm64 -t gcinsight:dev .
#
# Local-parity check, which is the actual acceptance test for this image. Run it as the runtime user
# and prove both that boto3 imports and that `aws` is gone. The build already fails if an `aws`
# executable is on PATH, so the third line is a confirmation rather than the only guard:
#
#   docker run --rm --user collector -e GCINSIGHT_READ_TOKEN -e AWS_* gcinsight:dev --tier t1 --dry-run
#   docker run --rm --user collector --entrypoint python3 gcinsight:dev -c "import boto3"
#   docker run --rm --entrypoint /usr/bin/aws gcinsight:dev --version   # must fail: no such file

# The wheel installer and runtime use the same pinned Python image on each architecture.
FROM ghcr.io/astral-sh/uv:0.14.0@sha256:63f073253f2826c7776cfd6072c08003422c4ada0ed87c7edc734ad2358f2c7f AS uv
FROM cgr.dev/chainguard/python@sha256:7a4e243d92ce8af16120ca813b7ce38df49cc2c1c1e90d7a605b32a7c12f9146 AS deps
USER root
COPY --from=uv /uv /usr/local/bin/uv
WORKDIR /build
COPY pyproject.toml uv.lock ./
RUN ["/usr/local/bin/uv", "export", "--no-python-downloads", "--no-managed-python", "--locked", "--no-dev", "--no-emit-project", "--output-file", "/tmp/runtime-requirements.txt"]
RUN ["/usr/local/bin/uv", "pip", "install", "--no-python-downloads", "--no-managed-python", "--python", "python3", "--no-cache", "--require-hashes", "--no-deps", "--only-binary=:all:", "--target", "/deps", "-r", "/tmp/runtime-requirements.txt"]

# Chainguard Python is glibc-based and the final image has neither a shell nor a package manager. Both
# multi-platform bases are pinned by index digest.
FROM cgr.dev/chainguard/python@sha256:7a4e243d92ce8af16120ca813b7ce38df49cc2c1c1e90d7a605b32a7c12f9146
USER root

ARG GCINSIGHT_SOURCE_URL=https://github.com/rknightion/grafana-cloud-org-insights
ARG GCINSIGHT_SOURCE_REVISION=unknown
ARG GCINSIGHT_OVERLAY_DIGEST=none
ARG GCINSIGHT_CONSUMER_REVISION=none
LABEL org.opencontainers.image.source="${GCINSIGHT_SOURCE_URL}" \
      org.opencontainers.image.revision="${GCINSIGHT_SOURCE_REVISION}" \
      io.grafana.gcinsight.overlay.digest="${GCINSIGHT_OVERLAY_DIGEST}" \
      io.grafana.gcinsight.consumer.revision="${GCINSIGHT_CONSUMER_REVISION}"

# A fixed vendor directory, on PYTHONPATH, rather than a hardcoded site-packages minor version: the
# next base-digest bump can move Python's minor without silently copying a tree into the wrong path.
# The packages are pure Python and the builder shares this digest, so the interpreter matches.
COPY --from=deps /deps /app/vendor
ENV PYTHONPATH=/app/vendor

# Prove resolution lands in the vendor tree, before the stdlib-only cleanup below.
RUN ["python3", "-c", "import pathlib, boto3, botocore; p = pathlib.Path(boto3.__file__).resolve(); assert str(p).startswith('/app/vendor/'), p; assert botocore is not None"]

# The runtime needs neither ensurepip nor its bootstrap wheel: dependencies were installed in the
# builder. Derive the stdlib path from Python rather than assuming a minor version.
RUN ["python3", "-c", "import importlib.util, pathlib, shutil, sysconfig; shutil.rmtree(pathlib.Path(sysconfig.get_path('stdlib')) / 'ensurepip'); shutil.rmtree('/usr/share/python-wheels'); assert importlib.util.find_spec('pip') is None; assert importlib.util.find_spec('ensurepip') is None"]

WORKDIR /app

# Copy only what runs. Tests, evidence, drafts and the markdown are deliberately absent: the image is
# the collector, not the repo, and `testdata/` contains scan output that has no business in a registry.
COPY collector/ ./collector/
COPY bin/ ./bin/
COPY scan.py ./scan.py

# Unbuffered, so a task killed mid-scan still has its progress in CloudWatch Logs rather than losing
# the last buffer - which is exactly the run you most need to read.
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

# Non-root. The collector reads the network and writes to S3; it needs nothing on the local
# filesystem beyond the temp dirs the emitters create, so there is no reason to run as uid 0.
# Use Python for image preparation because this runtime deliberately has no shell/useradd.
RUN ["python3", "-c", "import os, pathlib; p = pathlib.Path('/etc/passwd'); p.write_text(p.read_text() + 'collector:x:10001:10001:collector:/home/collector:/sbin/nologin\\n'); p = pathlib.Path('/etc/group'); p.write_text(p.read_text() + 'collector:x:10001:\\n'); pathlib.Path('/home/collector').mkdir(); os.chown('/home/collector', 10001, 10001); os.chown('/app', 10001, 10001); os.chown('/app/vendor', 10001, 10001)"]
ENV HOME=/home/collector
USER collector:collector

# Verify the dependency tree as the actual runtime user, not root.
RUN ["python3", "-c", "import boto3"]
# Fail the image build, not a later manual probe, if an AWS CLI ever reappears: the runtime is
# boto3 through collector/awsio.py and nothing may shell out to `aws`.
RUN ["python3", "-c", "import shutil, sys; sys.exit('the image must not carry an AWS CLI or uv' if shutil.which('aws') or shutil.which('uv') else 0)"]

# The tier is an ARGUMENT, not an env var, because EventBridge Scheduler's ECS target has no
# container-override support - each tier gets its own task definition with its own `command`, and
# that command is appended to this entrypoint. See terraform/ecs.tf.
ENTRYPOINT ["python3", "/app/scan.py"]
CMD ["--help"]

# Exercise the offline image check without changing its instructions.
