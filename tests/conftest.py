import os
import sys
from pathlib import Path

import pytest

# Allow a plain `pytest` from the project root (no PYTHONPATH=src needed).
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')


@pytest.fixture(scope='session')
def qapp():
    from PySide6.QtWidgets import QApplication
    from PySide6.QtCore import QThreadPool
    app = QApplication.instance() or QApplication([])
    yield app
    QThreadPool.globalInstance().waitForDone(2000)
