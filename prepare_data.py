"""Download the official archive and rebuild the local database."""
import tempfile
import urllib.request
from pathlib import Path
from import_retail import build

if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as folder:
        archive=Path(folder)/'retail.zip'
        urllib.request.urlretrieve('https://archive.ics.uci.edu/static/public/352/online+retail.zip',archive)
        build(archive)
