"""FB170e: same tools as fix2, starting from manifest--v2.json"""
import sys;R='/home/user/homedesign-app/';sys.path[:0]=[R+'scripts/render/room_real/fix2']
import base,json
base.MAN=json.load(open(base.A+'manifest--v2.json'));base.S='/tmp/claude-0/s/413234451779/scratchpad/fb170e/'
from base import *
V3={v:fr(A+v+'--v3.png') for v in('mb0','mb1')}
