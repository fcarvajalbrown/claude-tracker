import shutil
from pathlib import Path


def pytest_sessionfinish(session, exitstatus):
    basetemp = session.config.option.basetemp
    if basetemp:
        shutil.rmtree(Path(session.config.rootpath, basetemp), ignore_errors=True)
