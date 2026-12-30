FROM debian:bullseye

ENV DEBIAN_FRONTEND=noninteractive
# bullseye is archived
RUN sed -i -e "s/deb.debian.org/archive.debian.org/g" -e "s/security.debian.org/archive.debian.org/g" -e "/security/d" /etc/apt/sources.list

# PyQt5 and pytest from the distribution, without python3-qtchecker: the
# tests import the checked out code
RUN apt-get -qq update && apt-get -qq -y dist-upgrade \
    && apt-get -qq install -y python3-pyqt5 python3-pytest python3-setuptools \
       python3-pip python3-wheel procps \
    && rm -rf /var/lib/apt/lists/*

RUN useradd -ms /bin/bash tango
ENV XDG_RUNTIME_DIR=/tmp/runtime-tango
RUN mkdir -p -m 700 /tmp/runtime-tango && chown tango:tango /tmp/runtime-tango
ENV QT_QPA_PLATFORM=offscreen
USER tango
WORKDIR /home/tango
