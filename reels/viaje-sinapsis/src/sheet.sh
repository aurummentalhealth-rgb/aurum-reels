#!/bin/bash
# hoja de contacto rapida: sheet.sh "t1,t2,..." salida.png [escala]
rm -rf /tmp/p; time python3 render.py --t "$1" --s ${3:-.3} --ss 1.5 --out /tmp/p && python3 -c "
import cv2,glob,numpy as np
f=sorted(glob.glob('/tmp/p/*.png'));i=[cv2.putText(cv2.imread(x),x[-9:-4],(8,22),0,.6,(0,0,220),2) for x in f];n=6
while len(i)%n and len(i)>n:i.append(i[0]*0)
cv2.imwrite('$2',np.vstack([np.hstack(i[k:k+n]) for k in range(0,len(i),n)]))"
