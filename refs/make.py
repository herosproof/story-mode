import subprocess,numpy as np,json,os,glob,sys
sys.path.insert(0,'/tmp');import fm
from scipy.linalg import solve_toeplitz
V='/home/claude/smv/voice/lumi/';P=V+'phonics/takes/';SR=44100
def load(p):return np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',p,'-ac','1','-ar',str(SR),'-f','f32le','-'],capture_output=True).stdout,np.float32).astype(float)
def lev(x,n=441):return np.sqrt(np.convolve(x*x,np.ones(n)/n,'same'))
def fin(x,k,out,fi=.006,fo=.03):
  m=lev(x);on=np.flatnonzero(m>m.max()*.035);x=x[max(0,on[0]-900):on[-1]+900].copy()
  if k in'f l m n r s v z sh th oo ee ng'.split() and len(x)>.62*SR:x=x[:int(.6*SR)];fo=.09
  v=x[lev(x)>m.max()*.2];q=k in'f th s sh h'.split()
  x*=10**((-24 if q else -19)/20)/np.sqrt((v**2).mean());pk=abs(x).max();x=x*(.89/pk) if pk>.89 else x
  a,b=int(fi*SR),int(fo*SR);x[:a]*=np.linspace(0,1,a);x[-b:]*=np.linspace(1,0,b);x=np.r_[np.zeros(int(.02*SR)),x,np.zeros(int(.04*SR))]
  subprocess.run(['ffmpeg','-v','error','-y','-f','f32le','-ar',str(SR),'-ac','1','-i','-','-b:a','96k',out],input=x.astype(np.float32).tobytes(),check=True);return len(x)/SR
def voiced(x,i,n=1500):
  f=x[i:i+n];f=f-f.mean();a=np.correlate(f,f,'full')[len(f)-1:];return a[90:400].max()/(a[0]+1e-9)>.5
def clip(x,ms):
  # keep the first burst and only a tiny bit of the vowel after it
  m=lev(x);s=np.flatnonzero(m>m.max()*.05)[0];pk=None
  for i in range(s,len(x)-1500,220):
    if voiced(x,i) and m[i]>m.max()*.35:pk=i;break
  return x[max(0,s-400):(pk or s)+int(ms/1000*SR)]
def cut(word,t1,t2,lo=0,hi=1):
  p=V+f'word_{word}.mp3';y=fm.load(p);n=330;best=None
  for i in range(int(len(y)*lo),int(len(y)*hi)-1320,110):
    R=[]
    for j in range(i,i+990,165):
      f=y[j:j+n]
      if len(f)<n:break
      f=fm.lfilter([1,-.97],1,f)*np.hamming(n)
      ac=np.correlate(f,f,'full')[n-1:n+12]
      if ac[0]<1e-4:break
      a=solve_toeplitz(ac[:12]*np.r_[1.0001,np.ones(11)],ac[1:13]);r=np.roots(np.r_[1,-a]);r=r[r.imag>.01];fr=np.angle(r)*11025/2/np.pi;bw=-np.log(abs(r))*11025/np.pi;q=sorted(fr[(fr>230)&(bw<500)])
      if len(q)<2:break
      R.append(q[:2])
    if len(R)<5:continue
    R=np.array(R);d=(abs(np.log(R[:,0]/t1))+1.4*abs(np.log(R[:,1]/t2))).mean();
    if best is None or d<best[0]:best=(d,i,R.mean(0).round())
  x=load(p);print('cut',word,best);i=best[1]*4;return x[i:i+int(.12*SR)]
def stretch(x,f):
  r=subprocess.run(['ffmpeg','-v','error','-f','f32le','-ar',str(SR),'-ac','1','-i','-','-af',f'rubberband=tempo={f}','-f','f32le','-'],input=x.astype(np.float32).tobytes(),capture_output=True)
  if r.returncode:r=subprocess.run(['ffmpeg','-v','error','-f','f32le','-ar',str(SR),'-ac','1','-i','-','-af',f'atempo={max(.5,f)}','-f','f32le','-'],input=x.astype(np.float32).tobytes(),capture_output=True)
  return np.frombuffer(r.stdout,np.float32).astype(float)
EX=dict(b='bee',d='dog',g='green',h='hat',j='juice',k='cat',p='pig',t='tennis',w='white',y='yellow',ch='chair',f='fox',l='lion',m='milk',n='nurse',r='red',s='sun',v='violin',z='zebra',sh='sheep',th='three',ng='king',a='cat',e='bed',i='pig',o='box',u='sun',ay='rain',ee='tree',igh='bike',oh='boat',oo='moon',yoo='music',uu='book',ow='mouse',oy='boy',ar='car',er='bird',air='chair',bl='black',br='bread',cl='clock',cr='crayon',dr='dress',fl='flower',fr='frog',gl='glass',gr='green',pl='place',sk='skate',sl='sleep',sm='smart',sn='snow',sp='spring',st='star',sw='swimming',tr='tree');EX['or']='corn'
SH={k:k for k in EX};SH.update(k='c / k',ay='ai / ay / a_e',ee='ee / ea',igh='i_e / igh / y',oh='o_e / oa / ow',oo='oo (moon)',yoo='u (music)',uu='oo (book)',ow='ou / ow',oy='oi / oy',er='er / ir / ur',a='a (short)',e='e (short)',i='i (short)',o='o (short)',u='u (short)',air='air',j='j / g')
# which takes to offer first
PICK=dict(ch=[1,2],th=[1,2],a=[2,1,3],o=[],u=[2,1,4],e=[1,2,3],i=[1,2,3],ay=[2,4,1],oh=[1,2],er=[4,3,1],ng=[3,4],l=[1,2],r=[2,1,4],s=[2,1],z=[2,1],uu=[],v=[1,2],air=[2,1],sh=[1,2],gl=[1,2],tr=[1,2],fr=[2,1],cr=[2,1],st=[2,1])
out=[]
for k in EX:
  opts=[];T=PICK.get(k);T=[1,2] if T is None else T
  def add(x,how,**kw):
    f=f'{k}_{len(opts)+1}.mp3';d=fin(x,k,'c/'+f,**kw);opts.append(dict(f=f,how=how,d=round(d,2)))
  if k=='s':
    x=load(P+'s_1.mp3');add(x[:int(.8*SR)],'long');add(load(P+'s_2.mp3'),'short')
  elif k in'b d g j p t ch h w y'.split():
    x=load(P+f'{k}_1.mp3');add(clip(x,70 if k in'wy' else 45),'clipped',fo=.04);add(x,'with a little “uh”');add(clip(load(P+f'{k}_2.mp3'),45),'clipped 2',fo=.04)
  elif k=='o':
    add(stretch(cut('octopus',950,1330,0,.35),.5),'from “octopus”');add(stretch(cut('hot',980,1300),.5),'from “hot”');add(stretch(cut('box',880,1320,.1,.6),.5),'from “box”')
  elif k=='uu':
    for w in('look','wood','book'):add(stretch(cut(w,650,1500 if w!='book' else 1700),.5),f'from “{w}”')
  elif k=='ng':
    x=load(V+'word_ring.mp3');add(stretch(x[int(.48*SR):int(.74*SR)],.6),'from “ring”');add(load(P+'ng_4.mp3'),'“ing”');add(load(P+'ng_1.mp3')[:int(.56*SR)],'hum')
  else:
    for t in T[:3]:add(load(P+f'{k}_{t}.mp3'),'')
  out.append(dict(id=k,show=SH[k],ex=EX[k],opts=opts,has=os.path.exists(V+f'word_{EX[k]}.mp3')))
json.dump(out,open('sounds.json','w'),ensure_ascii=False);print(len(out),sum(len(o['opts']) for o in out),[o['ex'] for o in out if not o['has']])
for o in out:print(o['id'],[(q['how'],q['d']) for q in o['opts']])
