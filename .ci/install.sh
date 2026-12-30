#!/usr/bin/env bash

echo "install python3-qtchecker on $1"
docker exec --user root ndts chown -R tango:tango .
docker exec --user root ndts mkdir -p /tmp/runtime-tango
docker exec --user root ndts chown tango:tango /tmp/runtime-tango
docker exec --user root ndts chmod 700 /tmp/runtime-tango

# pip without --break-system-packages and --root-user-action in
# debian11 and ubuntu22.04
if [ "$1" = "debian11" ] || [ "$1" = "ubuntu22.04" ]; then
    docker exec --user root ndts python3 -m pip install . -v --no-deps --no-build-isolation
else
    docker exec --user root ndts python3 -m pip install . -v --no-deps --no-build-isolation --break-system-packages --root-user-action=ignore
fi
ERROR=$?
# the build output not in the checkout
docker exec --user root ndts rm -rf build qtchecker.egg-info
if [ $ERROR -ne 0 ]; then
    echo "ERROR: $ERROR"
    exit 255
fi
