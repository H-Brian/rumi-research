#!/bin/sh
# From an unpacked copy with an installed work/venv and verified upstream files.
set -eu
sha256sum -c plan.sha256 secondary.sha256
v=work/venv/bin/python
"$v" fetch.py
. ./env.sh
"$v" order.py
sh launch.sh stream
sh launch.sh saved
"$v" alternate.py
for route in stream saved scoped;do
    "$v" verify_writer.py "$route"
    "$v" observe.py "$route"
done
"$v" readback.py stream saved scoped
"$v" compare.py
"$v" background.py
"$v" learn.py
"$v" retrieve.py
"$v" validate_fit.py
"$v" tests.py -v
