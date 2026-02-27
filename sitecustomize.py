# ---------------------------------------------
# __pycache__ 생성 방지
# ---------------------------------------------
import os
import sys
import tempfile

sys.dont_write_bytecode = True
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
pycache_root = os.path.join(tempfile.gettempdir(), "duckbong_pycache")
os.environ["PYTHONPYCACHEPREFIX"] = pycache_root
sys.pycache_prefix = pycache_root
