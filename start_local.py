"""
Start ANA in the LOCAL profile from any OS: `python start_local.py`.

Same as "ANA Local.bat": sets ANA_PROFILE=local before anything reads the
configuration, so the engine settings come from config/profile_local.json
(created with local defaults on first run) and the Gemini setup is untouched.
"""

import os
import runpy
import sys
from pathlib import Path

os.environ["ANA_PROFILE"] = "local"
here = Path(__file__).resolve().parent
os.chdir(here)
sys.path.insert(0, str(here))
sys.argv = [str(here / "main.py"), *sys.argv[1:]]
runpy.run_path(str(here / "main.py"), run_name="__main__")
