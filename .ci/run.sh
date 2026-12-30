#!/usr/bin/env bash

echo "run python3-qtchecker tests"
# from the checkout directory: the tests import the checked out code
# -X faulthandler: the traceback of a crash, e.g. in Qt
# pytest.main with os._exit: the exit status of pytest without the exit
# handlers of the process, e.g. the Qt shutdown
RUNPYTEST='import os, sys, pytest; r = pytest.main(sys.argv[1:]); sys.stdout.flush(); sys.stderr.flush(); os._exit(int(r))'
docker exec -e QT_QPA_PLATFORM=offscreen ndts python3 -X faulthandler -c "$RUNPYTEST" -v -p no:cacheprovider tests
ERROR=$?
echo "ERROR: $ERROR"
exit $ERROR
