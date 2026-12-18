"""Keep AppTest runs deterministic; real launches use the local SLM by default."""
import os

os.environ.setdefault("COMPASS_DISABLE_SLM", "1")
