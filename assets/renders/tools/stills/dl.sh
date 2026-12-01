#!/bin/bash
# dl.sh <card_id>...: download the card photos that sup.py found uncached, into wr1/sup/<card>/raw/NN.bin, then convert with python -I
case "$1" in -h|--help|"") sed -n 2,4p "$0"; exit 0;; esac
# the scratch working area (hd_paths.py): HD_SCRATCH (default ${TMPDIR:-/tmp}/hd-scratch) and HD_STILLS_DIR
WR="${HD_SCRATCH:-${TMPDIR:-/tmp}/hd-scratch}/${HD_STILLS_DIR:-stills}"
HERE="$(cd "$(dirname "$0")" && pwd)"
CA=/root/.ccr/ca-bundle.crt; CAOPT=(); [ -f "$CA" ] && CAOPT=(--cacert "$CA")   # the session proxy's CA bundle, when there is one
for c in "$@"; do
  d=$WR/sup/$c
  mkdir -p "$d/raw"
  python3.12 -I -c "
import json
for r in json.load(open('$d/index.json'))['photos']:
    if not r.get('file'): print('%02d %s' % (r['i'], r['url']))
" | while read -r i u; do
    [ -s "$d/raw/$i.bin" ] || curl -sS -L --max-time 40 "${CAOPT[@]}" -A "Mozilla/5.0 (X11; Linux x86_64)" -o "$d/raw/$i.bin" "$u" || echo "fail $c $i"
  done
done
python3.12 -I -B "$HERE/conv.py" "$@"
