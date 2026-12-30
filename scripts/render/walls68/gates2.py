import re
s=open('/tmp/claude-0/s/413234451779/scratchpad/walls-stills/gates.py').read()
a=s.index("for i in ['patina"); b=s.index("for i,q in SETS")
s=s[:a]+"G['x-tassel-curtain-v3']=dict(pix=px(W+'st/out/x-tassel-curtain-v3.png','x-tassel-curtain-v3',W+'st/out/x-tassel-curtain-v3-mask.png')); print(G,flush=True)\n"+s[b:].replace("in SETS.items():","in SETS.items():\n    if i in('MED','Bw','Cw'): continue",1).replace("gates.json","gates2.json").replace("print(i,g)","print(i,g,flush=True)")
exec(compile(s,'gates2','exec'))
