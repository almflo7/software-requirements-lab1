import os
from pathlib import Path

DATABASE = Path(os.getenv("LAB5_DB", "/data/food.sqlite3"))
BOOTSTRAP_TOKEN = os.getenv("COURSE_BOOTSTRAP_TOKEN", "")
