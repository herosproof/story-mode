# the teacher's choices of round 1 + new versions of the sounds she sent back
import re,json
s=open('make.py').read();exec(s[:s.index('out=[]')])
CH=dict(x.split('=') for x in 'b=B d=B g=B h=A j=A k=A p=A t=C w=B y=B ch=A f=B s=B z=B sh=B th=B ng=A a=A e=A i=A o=A u=B ay=C ee=B igh=B oh=B oo=B yoo=A ow=B oy=B ar=B er=C air=A bl=B br=B cl=A cr=A dr=B fl=B fr=B gl=A gr=A pl=A sk=A sl=A sm=A sn=A sp=A st=A sw=A tr=B or=A'.split())
S=json.load(open('sounds.json'));assert len(CH)+6==len(S),len(CH)
N=V+'phonics/takes2/'
def vowel(f,a=.35):
  x=load(f);m=lev(x,900);on=m>m.max()*a;best=(0,0);i=0
  while i<len(x):
    if on[i]:
      j=i
      while j<len(x) and on[j]:j+=1
      if j-i>best[1]-best[0]:best=(i,j)
      i=j
    i+=1
  i,j=best
  while i<j and not voiced(x,i):i+=220
  return x[i+int(.035*SR):j-int(.05*SR)]
RE=dict(l=[1,2,3],m=[1,3,4],n=[3,1,4],r=[1,2,4])
for o in S:
  k=o['id'];o['pick']='ABC'.index(CH[k]) if k in CH else 0
  if k in CH:continue
  o['opts']=[];o['new']=1
  def add(x,how,mx=None):
    if mx:x=x[:int(mx*SR)]
    f=f'{k}_n{len(o["opts"])+1}.mp3';d=fin(x,k,'c/'+f,fo=.07);o['opts'].append(dict(f=f,how=how,d=round(d,2)))
  if k in RE:
    for t in RE[k]:add(load(N+f'{k}_{t}.mp3'),'“%suh”'%k)
  elif k=='v':
    add(load(N+'v_1.mp3'),'“vuh”');x=load(P+'v_1.mp3');m=lev(x);a=np.flatnonzero(m>m.max()*.2)[0];add(x[a:],'short “vv”',.3);add(clip(load(N+'v_2.mp3'),90),'clipped “vuh”')
  else:
    for t,w in((6,'could'),(5,'good'),(8,'book')):add(vowel(N+f'uu_{t}.mp3',.15 if t==8 else .35),f'from “{w}”',.5)
json.dump(S,open('sounds.json','w'),ensure_ascii=False)
for o in S:
  if o.get('new'):print(o['id'],[(q['how'],q['d']) for q in o['opts']])
