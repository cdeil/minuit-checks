#!/bin/sh
PYTHONDONTWRITEBYTECODE=1 ~/data/iminuit/tasks/stubs/venv/bin/python -c "
import sys
sys.path.insert(0,'../probes/iminuit-layer/pkg')
import runpy; runpy.run_path('$1',run_name='__main__')"
