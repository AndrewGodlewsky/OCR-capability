#!/bin/sh
set -eu
# No Python, model, parser or HTTP listener starts unless kernel policy succeeds.
umask 077
ulimit -c 0
nft -f /app/deploy/egress.nft
export HOME=/home/docjson
exec setpriv --reuid=10001 --regid=10001 --clear-groups \
  --bounding-set=-all --inh-caps=-all --ambient-caps=-all --no-new-privs "$@"
