from refs import *
# E2 = the plate: whole frame, low-frequency tone brought to the pilot picture; E1 registered to it
for f,bed in(('mb0',[(900,745),(1800,745),(1850,940),(1930,985),(2110,1110),(2215,1260),(2340,1450),(2420,1530),(240,1530),(400,1300),(640,1050),(860,925)]),('mb1',[(1100,680),(1710,700),(1690,900),(1600,1050),(1540,1230),(1400,1390),(1330,1530),(1000,1530),(850,1250),(890,1180),(500,1100),(290,1075),(400,930),(760,870),(1080,830)])):
    P=load(f+'.png');E1=load(f'r-{f}-e1.png');E2=load(f'r-{f}-e2.png')
    d=np.abs(cv2.GaussianBlur(P,(0,0),3)-cv2.GaussianBlur(E2,(0,0),3)).max(2);ok=(cv2.dilate((d>22).astype(np.uint8),np.ones((41,41)))==0).astype(np.float32)
    k=cv2.GaussianBlur(ok,(0,0),160);F=cv2.GaussianBlur((P-E2)*ok[...,None],(0,0),160)/np.maximum(k,1e-4)[...,None]
    print(f,'global tone',F.mean((0,1)).round(1),ok.mean().round(2));E2=(E2+F).clip(0,255);cv2.imwrite(f'{f}-plate.png',E2.round().astype(np.uint8))
    e1=fit(E2,E1,(0,0,W,H),verbose=f+' e1 whole');cv2.imwrite(f'{f}-e1w.png',e1.clip(0,255).round().astype(np.uint8))
    m=np.zeros((H,W),np.float32);cv2.fillPoly(m,[np.int32(bed)],1);a=cv2.GaussianBlur(m,(0,0),7)[...,None]
    # bed area from E1 only where the bed layers are (pillows, blanket)
    b=E2*(1-a)+e1*a
    cv2.imwrite(f'{f}-bed1.png',b.clip(0,255).round().astype(np.uint8))
    for k in(1,2):
        ss=['curtains','bedside-sconces','framed-art','sill-vase','planter','candle-holders','nightstand-tray','pouf']
        L=[layer(f,s,k) for s in ss if s in M[f]['wheels'] and len(M[f]['wheels'][s]['order'])>k]
        cv2.imwrite(f'g-{f}-{k+1}.png',collage(b,L).clip(0,255).round().astype(np.uint8))
