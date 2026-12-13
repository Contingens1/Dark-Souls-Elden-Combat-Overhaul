"""Use the installed Soulstruct extension in an isolated Blender background job."""

from pathlib import Path
import logging
import os
import runpy
import site
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

import addon_utils
import bpy

version = ".".join(str(number) for number in bpy.app.version[:2])
extensions = Path(os.environ["APPDATA"]) / "Blender Foundation/Blender" / version / "extensions"
python_version = ".".join(str(number) for number in sys.version_info[:2])
sys.dont_write_bytecode = True
site.addsitedir(str(extensions / f".local/lib/python{python_version}/site-packages"))
sys.path.insert(0, str(extensions / "user_default"))

script_args = sys.argv[sys.argv.index("--") + 1:]
sys.argv[:] = script_args
expanduser = Path.expanduser
with TemporaryDirectory(prefix="firesage-soulstruct-") as task_dir:
    log_root = Path(task_dir) / "soulstruct"
    with patch.object(Path, "expanduser", lambda path: (
        log_root if path == Path("~/AppData/Roaming/soulstruct") else expanduser(path)
    )):
        if addon_utils.enable("io_soulstruct", default_set=True) is None:
            raise RuntimeError("The installed Soulstruct extension did not register.")

    logging.getLogger("soulstruct").setLevel(logging.WARNING)
    try:
        runpy.run_path(script_args[0], run_name="__main__")
    finally:
        logging.shutdown()

