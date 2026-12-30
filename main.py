# -*- coding: utf-8 -*-
"""七星入口。

直接运行：
    python main.py

也支持安装后运行：
    pip install -e .
    seven-stars
    python -m seven_stars
"""
import sys
from pathlib import Path


SRC = Path(__file__).resolve().parent / 'src'
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from seven_stars.main import entry  # noqa: E402


if __name__ == '__main__':
    entry()
