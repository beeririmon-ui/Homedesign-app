"""rnd2_mock46.py (MOCK46, $0): scripts/render/mock45/rnd2_check.py with the $HD_SCRATCH/mock46 copies in place of the
published files (its override root pointed at mock46 instead of mock45). Same method and output.

usage: HD_SCRATCH=... python3.12 rnd2_mock46.py [--out <json>]
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'mock45'))
import sheet as SH  # noqa: E402

SH.FIX = os.path.join(os.environ['HD_SCRATCH'], 'mock46')
import rnd2_check  # noqa: E402

if __name__ == '__main__':
    rnd2_check.main()
