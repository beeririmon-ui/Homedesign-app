# MOCK45 r2 work input (not for the site)

`D1-curtains-m45b-fill-qa-fail.png`: the warm-modern dining D1 curtains after the MOCK45 round-2 code fill. QA rejected it in status/qa/mock45-r2-qa.json, because the fill crosses the table lip and the seat. It is kept only as the input of the $0 run-list job `RL-code-warm-modern-dining-D1-curtains-clip`, which clips the fill to the table-edge and seat contours. Before this copy it existed only in `$HD_SCRATCH/mock45b/...`. No manifest reads it. It is derived from our own render; no supplier pixels.
