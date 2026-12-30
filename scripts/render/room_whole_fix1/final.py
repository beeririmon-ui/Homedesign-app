import cv2,subprocess,sys
J={'living':('a1-living.png',['LL3','LR3','LT2','LU2','LU3']),'mb0':('a0-mb0.png',['ML','MR4','MT3','MP2']),'mb1':('a1-mb1.png',['NL3','NR3','NT','NP','NPp','NS2']),'b2':('a0-b2.png',['BD','BS','BH']),'b1':('a0-b1.png',['CL2','CB','CC','CI'])}
if __name__=='__main__':
    for k in sys.argv[1:] or J: print(k,subprocess.run(['python3.12','mkb.py',J[k][0],f'f-{k}.png',*J[k][1]],capture_output=True,text=True).stderr[-300:])
