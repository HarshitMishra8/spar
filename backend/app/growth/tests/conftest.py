import os, sys
from pathlib import Path
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))   # backend/


@pytest.fixture(scope="module", autouse=True)
def data_dir(tmp_path_factory):
    """Every test file gets its own empty data folder."""
    d = tmp_path_factory.mktemp("spar_data")
    old = os.environ.get("SPAR_DATA_DIR")
    os.environ["SPAR_DATA_DIR"] = str(d)
    os.environ["SPAR_API_BASE"] = ""       # do not call the real /twin endpoint in tests
    yield d
    if old is None:
        os.environ.pop("SPAR_DATA_DIR", None)
    else:
        os.environ["SPAR_DATA_DIR"] = old