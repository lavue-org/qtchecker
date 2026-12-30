FROM debian:trixie

ENV DEBIAN_FRONTEND=noninteractive
# only the tools for pixi and the system libraries of the conda-forge Qt;
# python, PyQt5 and pytest come from conda-forge
RUN apt-get -qq update && apt-get -qq -y dist-upgrade \
    && apt-get -qq install -y curl ca-certificates procps \
       libgl1 libegl1 libxkbcommon0 libfontconfig1 \
    && rm -rf /var/lib/apt/lists/*

RUN useradd -ms /bin/bash tango
# pixi outside the mounted checkout
ENV PIXI_HOME=/opt/pixi
ENV PATH=/opt/pixi/bin:$PATH
RUN mkdir -p /opt/pixi && chown tango:tango /opt/pixi
ENV XDG_RUNTIME_DIR=/tmp/runtime-tango
RUN mkdir -p -m 700 /tmp/runtime-tango && chown tango:tango /tmp/runtime-tango
ENV QT_QPA_PLATFORM=offscreen
USER tango
WORKDIR /home/tango
