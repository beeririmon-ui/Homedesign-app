import json,skucol,cv2; K=json.load(open('keymap.json'))
B={'boucle-cream':'.3,.35,.7,.8','chunky-rope':'.3,.6,.7,.72','rattan-cup':'.52,.45,.75,.68','speckled-dish':'.45,.18,.65,.45','rimmed-plate':'.35,.32,.65,.55','chenille-slipcover':'.35,.45,.7,.6','light-wood-bowl':'.8,.2,.97,.7','two-ear':'.44,.7,.6,.85','ring-vase':'.25,.5,.35,.7','wavy-vase':'.35,.75,.65,.9','relief-jug':'.3,.45,.5,.6','ovoid-whitewash':'.35,.45,.6,.75','round-pump-greige':'.3,.45,.42,.7','round-pump-greige ':'.55,.45,.85,.7','triangle-runner':'.3,.3,.7,.7','openwork-turmeric':'.5,.35,.8,.7','walnut-tray-25':'.35,.32,.6,.7','x-halfshade-beige':'.1,.1,.6,.4','halfshade-lightgray':'.1,.1,.6,.9','jute-box':'.1,.35,.8,.75','x-hemp-tiers':'.32,.4,.65,.55','rope-lightgrey':'.25,.85,.65,.98','paddles':'.27,.5,.37,.85','paddles ':'.4,.4,.55,.85','paddles  ':'.62,.5,.72,.85','chip-baskets':'.08,.6,.4,.7','green-waffle-shower':'.45,.1,.95,.9','brown-waffle-shower':'.45,.1,.95,.9','spiral-disc-red':'.3,.3,.7,.7','x-pad-ricegray':'.2,.25,.8,.5','x-pad-ricewhite':'.3,.25,.8,.5','toy-bunny':'.44,.62,.6,.7','toy-bunny ':'.36,.1,.42,.18','toy-bunny  ':'.45,.42,.6,.47','toy-bunny   ':'.43,.27,.5,.33'}
from lmap import M
o={v:k for k,v in M.items()}
for i,b in B.items():
    try: print(i,skucol.col(o[i.strip()],[float(x) for x in b.split(',')]))
    except Exception as e: print(i,e)
