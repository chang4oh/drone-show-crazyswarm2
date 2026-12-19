"""Generate a reusable visual-only ellipsoid outline in metres."""
import math
import struct

def wire_mesh(path, radii):
    faces=[]
    for u,v,k in ((0,1,2),(0,2,1),(1,2,0)):
        def vertex(i,j):
            a=math.tau*i/64;b=math.tau*j/6
            p=[0.,0.,0.]
            p[u]=(radii[u]+.002*math.cos(b))*math.cos(a)
            p[v]=(radii[v]+.002*math.cos(b))*math.sin(a)
            p[k]=.002*math.sin(b)
            return p
        for i in range(64):
            for j in range(6):
                a,b,c,d=vertex(i,j),vertex(i+1,j),vertex(i+1,j+1),vertex(i,j+1)
                for first,second,third in ((a,b,c),(a,c,d)):
                    if k==1:second,third=third,second
                    x=[second[t]-first[t] for t in range(3)]
                    y=[third[t]-first[t] for t in range(3)]
                    normal=[x[(t+1)%3]*y[(t+2)%3]-x[(t+2)%3]*y[(t+1)%3] for t in range(3)]
                    norm=math.sqrt(sum(n*n for n in normal))
                    faces.append(struct.pack('<12fH',*(n/norm for n in normal),*first,*second,*third,0))
    path.write_bytes(bytes(80)+struct.pack('<I',len(faces))+b''.join(faces))
