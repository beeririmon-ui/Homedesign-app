"""hd_paths.py: where the render tools in wheel/ and stills/ find the repo and their scratch working area
(render-agent, 2026-12-01, FB36: the tools copied into the repo from the session scratchpad; no path is hard-coded any more).

The working area (sent crops, returns, cuts, masks, raws, mattes, supplier photos, the round's scratch ledger) never goes into
the repo. Environment:
  HD_SCRATCH      the scratch root; default <tempdir>/hd-scratch. Refused when it lies inside the repo.
  HD_WHEEL_DIR    the in-room wheel round's folder under it (default wr1: round 1; round 2: wr2)
  HD_STILLS_DIR   the studio stills' folder under it (default stills)
  HD_REPO         the repo the tools read and write (data); default the repo this file is in. Code is always imported from
                  the repo this file is in (CODE), so a test can point HD_REPO at a sandbox copy
A tool that reads supplier photos still runs only as `python3.12 -I`, and the photos stay under HD_SCRATCH.
Import from a tool:  sys.path.insert(0, <assets/renders/tools>); from hd_paths import REPO, WR, ST"""
import os
import tempfile

TOOLS = os.path.dirname(os.path.abspath(__file__))
CODE = os.path.abspath(os.path.join(TOOLS, '..', '..', '..'))
REPO = os.path.abspath(os.environ.get('HD_REPO') or CODE)
SCRATCH = os.path.abspath(os.environ.get('HD_SCRATCH') or os.path.join(tempfile.gettempdir(), 'hd-scratch'))
for _r in {CODE, REPO}:
    if os.path.commonpath([SCRATCH, _r]) == _r:
        raise SystemExit(f'hd_paths: HD_SCRATCH ({SCRATCH}) lies inside the repo ({_r}); the scratch working area stays outside it')
WR = os.path.join(SCRATCH, os.environ.get('HD_WHEEL_DIR', 'wr1'))
ST = os.path.join(SCRATCH, os.environ.get('HD_STILLS_DIR', 'stills'))
WHEEL_TOOLS = os.path.join(TOOLS, 'wheel')
STILLS_TOOLS = os.path.join(TOOLS, 'stills')
