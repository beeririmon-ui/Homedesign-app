import cv2,sys,numpy as np; W='/tmp/claude-0/s/413234451779/scratchpad/fb164a/'
out,w,suf=sys.argv[1],int(sys.argv[2]),sys.argv[3]; T=[]
for k in sys.argv[4:]:
    p=(W+f'work/{k}{suf}') if suf.startswith('-') else W+f'raw/{k}.png'; i=cv2.imread(p); i=cv2.resize(i,(w,w*9//16),interpolation=cv2.INTER_AREA); cv2.putText(i,k,(6,20),0,.6,(0,0,255),2); T.append(i)
while len(T)%3: T.append(np.zeros_like(T[0]))
cv2.imwrite(W+out,np.vstack([np.hstack(T[k:k+3]) for k in range(0,len(T),3)]),[1,88])
