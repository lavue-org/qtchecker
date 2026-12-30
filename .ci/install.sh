#!/usr/bin/env bash

echo "install python3-qtchecker on $1"
docker exec --user root ndts chown -R tango:tango .

# PYTHONDONTWRITEBYTECODE: no root-owned qtchecker/__pycache__ in the
# checkout, e.g. from get_package() of setup.py
# pip without --break-system-packages and --root-user-action in debian11
if [ "$1" = "debian11" ]; then
    docker exec -e PYTHONDONTWRITEBYTECODE=1 --user root ndts python3 -m pip install . -v --no-deps --no-build-isolation
else
    docker exec -e PYTHONDONTWRITEBYTECODE=1 --user root ndts python3 -m pip install . -v --no-deps --no-build-isolation --break-system-packages --root-user-action=ignore
fi
ERROR=$?
# the build output not in the checkout
docker exec --user root ndts rm -rf build qtchecker.egg-info qtchecker/__pycache__
if [ $ERROR -ne 0 ]; then
    echo "ERROR: $ERROR"
    exit 255
fi
