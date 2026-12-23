"""Forge World's collision terrain around the channel between Forge Cove and Forge Gulch (Cyanic's spot), for sandbar.py."""
import sys,pickle,json
sys.path.insert(0,'tools/warlock-conversion/snapshot/tools')
import numpy as np
from cache_reader import Cache
from forge_collision_mesh import read_mesh,surface_loops,positions
c=Cache(r'D:\SteamLibrary\steamapps\workshop\content\976730\3597611181\maps\forge_halo.map',True)
tag,ar=read_mesh(c); xyz=positions(ar); loops=surface_loops(ar); mats=c.block(tag['offset']+0x28,24)
names=[c.name(c.u(m+12)&65535) if c.u(m+12)!=0xffffffff else None for m in mats]
P=[(xyz[loops[j]],names[s[2]]) for j,s in enumerate(ar[5])]
P=[(p,n) for p,n in P if p[:,0].max()>-70 and p[:,0].min()<70 and p[:,1].max()>20 and p[:,1].min()<170]
pickle.dump(P,open('.local/awash/sandbar/forge-world-terrain.pkl','wb')); print(len(P))
import collections; print(collections.Counter(n for _,n in P).most_common(20))
