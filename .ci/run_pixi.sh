#!/usr/bin/env bash

echo "run python3-qtchecker tests with pixi"
# from /tmp, not from the checkout: the tests import the installed package
# and not the source tree, which comes first on sys.path in the checkout
docker exec ndts bash -c 'source .sh.sh; cd /tmp; python -c "import sys, qtchecker; print(\"qtchecker from\", qtchecker.__file__); sys.exit(qtchecker.__file__.startswith(\"/home/tango/qtchecker\"))"'
if [ $? -ne 0 ]; then
    echo "ERROR: qtchecker not imported from the installed package"
    exit 255
fi
# pytest.main with os._exit: the exit status of pytest without the exit
# handlers of the process, e.g. the Qt shutdown
command="source .sh.sh ; cd /tmp ; QT_QPA_PLATFORM=offscreen python -X faulthandler -c 'import os, sys, pytest; r = pytest.main(sys.argv[1:]); sys.stdout.flush(); sys.stderr.flush(); os._exit(int(r))' -v -p no:cacheprovider /home/tango/tests"
echo "$command"
docker exec ndts bash -c "$command"
ERROR=$?
echo "ERROR: $ERROR"
exit $ERROR
