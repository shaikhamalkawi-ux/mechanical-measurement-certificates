"""Build the current offline standalone HTML. Previous build retained in Git history."""
from pathlib import Path
import runpy
runpy.run_path(str(Path(__file__).resolve().parent/'build_v12.py'),run_name='__main__')
