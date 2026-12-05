import logging
from pathlib import Path

from alembic import command
from alembic.config import Config

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")

config = Config()
config.set_main_option("script_location", str(Path(__file__).parent / "migrations"))
command.upgrade(config, "head")