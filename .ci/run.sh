#!/usr/bin/env bash

echo "run python3-qtchecker tests"
# from /tmp, not from the checkout: the tests import the installed package
# and not the source tree, which comes first on sys.path in the checkout
docker exec -w /tmp ndts python3 -c 'import sys, qtchecker; print("qtchecker from", qtchecker.__file__); sys.exit(qtchecker.__file__.startswith("/home/tango/"))'
if [ $? -ne 0 ]; then
    echo "ERROR: qtchecker not imported from the installed package"
    exit 255
fi
# -X faulthandler: the traceback of a crash, e.g. in Qt
# pytest.main with os._exit: the exit status of pytest without the exit
# handlers of the process, e.g. the Qt shutdown
RUNPYTEST='import os, sys, pytest; r = pytest.main(sys.argv[1:]); sys.stdout.flush(); sys.stderr.flush(); os._exit(int(r))'
docker exec -w /tmp -e QT_QPA_PLATFORM=offscreen ndts python3 -X faulthandler -c "$RUNPYTEST" -v -p no:cacheprovider /home/tango/tests
ERROR=$?
echo "ERROR: $ERROR"
exit $ERROR
