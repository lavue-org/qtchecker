#!/usr/bin/env bash

# the pixi version, the dependencies with their versions are in
# .github/workflows/pixi/pixi.toml
PIXI_VERSION=v0.87.0

echo "install pixi $PIXI_VERSION"
docker exec --user root ndts chown -R tango:tango .
# the installer downloaded first: a failed download stops the job
docker exec -e PIXI_VERSION=$PIXI_VERSION ndts /bin/bash -c 'set -eo pipefail; curl -fsSL -o /tmp/pixi-install.sh https://pixi.sh/install.sh && sh /tmp/pixi-install.sh && cp .github/workflows/pixi/pixi.toml . && pixi install && pixi shell-hook > .sh.sh'
if [ $? -ne 0 ]; then
    echo "ERROR: pixi"
    exit 255
fi

echo "install qtchecker with pixi"
docker exec -e PYTHONDONTWRITEBYTECODE=1 ndts /bin/bash -c 'set -e; source .sh.sh; python -m pip install . -v --no-deps --no-build-isolation; rm -rf build qtchecker.egg-info qtchecker/__pycache__'
ERROR=$?
if [ $ERROR -ne 0 ]; then
    echo "ERROR: $ERROR"
    exit 255
fi
