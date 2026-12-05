import os
import tempfile

# tests always use a temporary SQLite file, never a real database
os.environ["DATABASE_URL"] = f"sqlite:///{tempfile.mkdtemp()}/test.db"