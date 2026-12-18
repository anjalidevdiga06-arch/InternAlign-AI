from pathlib import Path
import runpy


APP_ENTRYPOINT = Path(__file__).resolve().parent / "app" / "main.py"
runpy.run_path(str(APP_ENTRYPOINT), run_name="__main__")
