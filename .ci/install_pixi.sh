#!/usr/bin/env bash

echo "install pixi"
docker exec --user root ndts chown -R tango:tango .
docker exec ndts /bin/bash -c 'curl -fsSL https://pixi.sh/install.sh | sh && cp .github/workflows/pixi/pixi.toml . && pixi add python pyqt pytest setuptools pip wheel && pixi shell-hook > .sh.sh'
if [ $? -ne 0 ]; then
    echo "ERROR: pixi"
    exit 255
fi

echo "install qtchecker with pixi"
docker exec ndts /bin/bash -c 'source .sh.sh && python -m pip install . -v --no-deps --no-build-isolation && rm -rf build qtchecker.egg-info'
ERROR=$?
if [ $ERROR -ne 0 ]; then
    echo "ERROR: $ERROR"
    exit 255
fi
