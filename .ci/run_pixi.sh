#!/usr/bin/env bash

echo "run python3-qtchecker tests with pixi"
# pytest.main with os._exit: the exit status of pytest without the exit
# handlers of the process, e.g. the Qt shutdown
command="source .sh.sh ; QT_QPA_PLATFORM=offscreen python -X faulthandler -c 'import os, sys, pytest; r = pytest.main(sys.argv[1:]); sys.stdout.flush(); sys.stderr.flush(); os._exit(int(r))' -v -p no:cacheprovider tests"
echo "$command"
docker exec ndts bash -c "$command"
ERROR=$?
echo "ERROR: $ERROR"
exit $ERROR
