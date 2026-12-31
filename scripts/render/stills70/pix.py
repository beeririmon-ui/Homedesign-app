import cv2,glob,os,sys,subprocess,json
W=''+__import__('os').environ.get('W70','/tmp/claude-0/s/413234451779/scratchpad/stills70/')+'';M={'avocado-lumbar':'av','jute-band':'ju','globe-lamp':'gl','beam-lamp':'be','clay-low':'cl','straw-plates':'pl'}
for k,p in M.items():
    d=W+f'hd/stills/sup/{k}/'
    if not os.path.isdir(d):
        os.makedirs(d)
        for f in glob.glob(W+f'sku/{p}-*.img'): cv2.imwrite(d+os.path.basename(f)[:-4]+'.jpg',cv2.imread(f),[1,95])
def run(still,k,alpha=None):
    r=subprocess.run(['python3.12','-I','-B','/home/user/homedesign-app/assets/renders/tools/stills/pixcheck.py',still,k]+([alpha] if alpha else []),capture_output=True,text=True,env=dict(os.environ,HD_SCRATCH=W+'hd'))
    try:return json.loads(r.stdout)
    except Exception:return dict(err=(r.stdout+r.stderr)[-300:])
if __name__=='__main__':
    for f in sys.argv[1:]:
        k=os.path.basename(f).rsplit('-',1)[0];q=run(f,k);print(os.path.basename(f),q.get('verdict'),q.get('max_inliers'),q.get('worst'),q.get('err'))
