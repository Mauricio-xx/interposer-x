# SPDX-License-Identifier: Apache-2.0
# The KiCad project's own image of KiCad 10, the KLayout program from Debian (it runs the assembly checks), and
# the Python packages of the tools, KLayout's own Python module among them.
FROM kicad/kicad:10.0.9
USER root
RUN apt-get update && apt-get install -y --no-install-recommends klayout python3-venv && rm -rf /var/lib/apt/lists/*
RUN python3 -m venv --system-site-packages /opt/venv \
    && /opt/venv/bin/pip install --no-cache-dir klayout==0.30.5 PyYAML==6.0.3 jsonschema==4.26.0
# The test runs under your own user id, which has no home folder in here.
ENV PATH=/opt/venv/bin:$PATH HOME=/tmp
WORKDIR /test
CMD ["python", "run.py"]
