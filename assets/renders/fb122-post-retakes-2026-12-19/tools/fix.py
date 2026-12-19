"""exposure-matched SKU colour as colourfix2's target, fix, re-measure (MOCK38 borderline colour)"""
import json, subprocess, sys, os, shutil, numpy as np, cv2
T = '/home/user/homedesign-app/assets/renders/tools'
O = os.path.join(os.environ['HD_SCRATCH'], 'stills/out')
stem, sku, sel = sys.argv[1:4]
shutil.copy(f'{O}/{stem}.orig.png', f'{O}/{stem}.png')
json.dump({}, open(f'{O}/{stem}.json', 'w'))
def meas():
    p = subprocess.run(['python3.12', '-I', '-B', f'{T}/stills/check2.py', stem, sku, sel], capture_output=True, text=True, env=os.environ)
    return json.loads(p.stdout.strip().splitlines()[-1])
to_lin = lambda s: np.where(s <= 0.04045, s / 12.92, ((s + 0.055) / 1.055) ** 2.4)
to_srgb = lambda l: np.where(np.clip(l, 0, None) <= 0.0031308, l * 12.92, 1.055 * np.clip(l, 0, None) ** (1 / 2.4) - 0.055)
r0 = meas()
hist = [dict(step=0, render=r0['render_lab'], sku=r0['sku_lab'], de00=r0['de00'], de00_exp=r0['de00_exposure_matched'])]
for i in range(3):
    r = meas()
    if i and r['de00_exposure_matched'] <= 1.5: break
    ls = to_lin(cv2.cvtColor(np.float32(r['sku_lab'])[None, None], cv2.COLOR_Lab2RGB)[0, 0])
    lo = to_lin(cv2.cvtColor(np.float32(r['render_lab'])[None, None], cv2.COLOR_Lab2RGB)[0, 0])
    k = float(lo @ [0.2126, 0.7152, 0.0722]) / float(ls @ [0.2126, 0.7152, 0.0722])
    t = cv2.cvtColor(np.float32(np.clip(to_srgb(ls * k), 0, 1))[None, None], cv2.COLOR_RGB2Lab)[0, 0]
    subprocess.run(['python3.12', '-I', '-B', f'{T}/wheel/colourfix2.py', f'{O}/{stem}.png', f'{t[0]:.1f}', f'{t[1]:.1f}', f'{t[2]:.1f}',
                    f'MOCK38: QA borderline colour, toward the exposure-matched SKU-option photo ({os.path.basename(sku)})'], check=True, capture_output=True, env=os.environ)
    r = meas()
    hist.append(dict(step=i + 1, target=[round(float(x), 1) for x in t], render=r['render_lab'], de00=r['de00'], de00_exp=r['de00_exposure_matched']))
print(json.dumps(dict(stem=stem, sku=os.path.basename(sku), sel=sel, history=hist, colour_fix=json.load(open(f'{O}/{stem}.json')).get('colour_fix'))))
