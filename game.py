#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
割草大师 v2 - Lawn Mower Game v2
操作:
  WASD/方向键 移动
  左键点击空地 → 移动到该点（显示标记）
  左键点击敌人 → 攻击该敌人
  右键点击空地/敌人 → 远程引导箭
  空格 → 旋风斩
  1-6 → 主动技能（需先在技能树解锁）
  E → 拾取
  T → 技能树界面（按字母键解锁）
  B → 背包（数字键使用快捷栏物品）
  ESC → 暂停
"""

import pygame, random, math, sys
from dataclasses import dataclass
from typing import List, Tuple, Optional, Dict
from enum import Enum

pygame.init()
SW, SH = 1200, 800
SCREEN = pygame.display.set_mode((SW, SH))
pygame.display.set_caption("割草大师 v2")
CLOCK = pygame.time.Clock()
FONT = pygame.font.SysFont('arial', 18)
FONT_B = pygame.font.SysFont('arial', 28, bold=True)
FONT_S = pygame.font.SysFont('arial', 12)

# --- 颜色 ---
BG    = (15, 30, 15)
G1, G2, G3 = (40,80,40), (50,90,50), (35,70,35)
PL, PCI = (80,200,255), (255,255,255)
WEAP = (255,215,0)
ARR  = (255,120,50)
TEL  = (180,80,255)
HPc, MPc, XPc = (255,60,60), (80,120,255), (200,255,100)
MARK = (255,255,100)
DHP, DMP, DWP, DIT, DXP = (255,80,80),(80,120,255),(255,200,50),(200,100,255),(200,255,100)
ECOLS = [(255,80,80),(255,140,60),(180,80,200),(255,100,180),(100,200,255),(255,255,80)]
SLOCK = (50,50,50)
SAVAIL= (80,160,80)
SOWN  = (80,200,80)

# --- 配置 ---
MW, MH = 2800, 2000
GRASS_N = 2500
BASE_EN = 18
HP_SCL = 1.45
XP_TBL = [8,25,50,85,130,190,260,350,460,600,760,940,1150,1400,1680,2000,2360,2760,3200,3700]

def clamp(v,lo,hi): return max(lo,min(hi,v))
def d2(a,b): return math.hypot(a[0]-b[0],a[1]-b[1])

# ============================================================================
# 粒子
# ============================================================================
class P:
    def __init__(self,x,y,vx,vy,c,l=25,s=3):
        self.x,self.y,self.vx,self.vy=x,y,vx,vy
        self.c=c; self.l=l; self.ml=l; self.s=s
    def up(self,dt):
        self.x+=self.vx*dt*60; self.y+=self.vy*dt*60
        self.vx*=0.93; self.vy*=0.93; self.l-=1
    def dr(self,s,cx,cy):
        if self.l<=0: return
        a=self.l/max(1,self.ml)
        col=tuple(int(c*a) for c in self.c)
        r=max(1,int(self.s*a))
        sx,sy=int(self.x-cx),int(self.y-cy)
        if -10<sx<SW+10 and -10<sy<SH+10:
            pygame.draw.circle(s,col,(sx,sy),r)

class PM:
    def __init__(self): self.ps=[]
    def emit(self,x,y,n,c,sp=3,l=25,s=3):
        for _ in range(n):
            a=random.uniform(0,6.283)
            s2=random.uniform(sp*.4,sp)
            self.ps.append(P(x,y,math.cos(a)*s2,math.sin(a)*s2,c,l,s))
    def up(self,dt):
        for p in self.ps: p.up(dt)
        self.ps=[p for p in self.ps if p.l>0]
    def dr(self,s,cx,cy):
        for p in self.ps: p.dr(s,cx,cy)

# ============================================================================
# 草地
# ============================================================================
class GB:
    def __init__(self,mx,my):
        self.x,self.y=mx,my
        self.h=random.uniform(8,16)
        self.a=random.uniform(-.25,.25)
        self.col=random.choice([G1,G2,G3])
        self.cut=False; self.rg=random.randint(150,350)
    def dr(self,s,cx,cy):
        if self.cut: return
        sx=int(self.x-cx);sy=int(self.y-cy)
        if sx<-20 or sx>SW+20 or sy<-20 or sy>SH+20: return
        ca,sh_=math.cos(self.a),math.sin(self.a)
        pygame.draw.line(s,self.col,(sx+ca*2,sy-sh_*2),(sx+ca*self.h,sy-sh_*self.h),2)

class GM:
    def __init__(self):
        self.blades=[GB(random.uniform(40,MW-40),random.uniform(40,MH-40)) for _ in range(GRASS_N)]
    def cut(self,x,y,r):
        for b in self.blades:
            if not b.cut and d2((b.x,b.y),(x,y))<r: b.cut=True
    def up(self,dt):
        for b in self.blades:
            if b.cut:
                b.rg-=1
                if b.rg<=0: b.cut=False; b.rg=random.randint(180,400)
    def dr(self,s,cx,cy):
        for b in self.blades: b.dr(s,cx,cy)

# ============================================================================
# 掉落
# ============================================================================
class DK(Enum): HP=0;MP=1;WPN=2;ITM=3;XP=4;ARM=5

@dataclass
class Drop:
    x:float;y:float;k:DK;val:float
    life:int=600;bob:float=0.;col:Tuple=(200,200,200)
    def tick(self): self.life-=1; self.bob+=.15
    def dr(self,s,cx,cy):
        sx,sy=int(self.x-cx),int(self.y-cy)
        if sx<-60 or sx>SW+60 or sy<-60 or sy>SH+60: return
        by=int(math.sin(self.bob)*4); col=self.col
        gl=pygame.Surface((40,40),pygame.SRCALPHA)
        pygame.draw.circle(gl,(*col,55),(20,20),18)
        s.blit(gl,(sx-20,sy-20+by),special_flags=pygame.BLEND_RGBA_ADD)
        pygame.draw.circle(s,col,(sx,sy+by),12)
        if self.k==DK.HP:
            pygame.draw.rect(s,(255,255,255),(sx-7,sy+by-2,14,4))
            pygame.draw.rect(s,(255,255,255),(sx-2,sy+by-7,4,14))
        elif self.k==DK.MP:
            pts=[(sx,sy+by-9),(sx+7,sy+by),(sx,sy+by+9),(sx-7,sy+by)]
            pygame.draw.polygon(s,(255,255,255),pts)
        elif self.k==DK.WPN:
            pygame.draw.line(s,(255,255,200),(sx,sy+by-10),(sx,sy+by+10),3)
            pygame.draw.line(s,(255,255,200),(sx-6,sy+by-5),(sx+6,sy+by-5),2)
        elif self.k==DK.ARM:
            pygame.draw.rect(s,(180,180,200),(sx-6,sy+by-5,12,10),border_radius=2)
        elif self.k==DK.XP:
            pts2=[(sx+math.cos(1.571+i*.628)*8*(.55 if i%2 else 1.),
                    sy+by+math.sin(1.571+i*.628)*8*(.55 if i%2 else 1.)) for i in range(10)]
            pygame.draw.polygon(s,(255,255,180),pts2)
        else:
            pygame.draw.circle(s,(220,180,255),(sx,sy+by),5)

# ============================================================================
# 传送门
# ============================================================================
class TP:
    def __init__(self,x,y,nxt):
        self.x,self.y,self.t=x,y,nxt
        self.r=32;self.ang=0.;self.pulse=0.;self.ps=[]
    def up(self,dt):
        self.ang+=2*dt; self.pulse+=3*dt
        if random.random()<.25:
            a=random.uniform(0,6.283)
            self.ps.append((self.x+math.cos(a)*self.r*1.4,self.y+math.sin(a)*self.r*1.4,
                           random.uniform(-1,1),random.uniform(-1,1)))
        self.ps=[(x+dx,y+dy,dx,dy) for x,y,dx,dy in self.ps if 0<x<MW and 0<y<MH]
        if len(self.ps)>30: self.ps=self.ps[-30:]
    def dr(self,s,cx,cy):
        sx,sy=int(self.x-cx),int(self.y-cy)
        pr=self.r+int(math.sin(self.pulse)*4)
        for i in range(3):
            gl=pygame.Surface((pr*2+20-i*4,pr*2+20-i*4),pygame.SRCALPHA)
            pygame.draw.circle(gl,(*TEL,65-i*20),(pr+10-i*2,pr+10-i*2),pr-i*2)
            s.blit(gl,(sx-pr-10+i*2,sy-pr-10+i*2),special_flags=pygame.BLEND_RGBA_ADD)
        pygame.draw.circle(s,TEL,(sx,sy),pr,3)
        for i in range(6):
            a=self.ang+i*1.047
            px=sx+math.cos(a)*pr*.65; py_=sy+math.sin(a)*pr*.65
            pygame.draw.circle(s,(220,150,255),(int(px),int(py_)),4)
        for px,py_,_,_ in self.ps:
            pygame.draw.circle(s,(200,150,255),(int(px-cx),int(py_-cy)),2)
        lb=FONT_S.render("传送门",True,TEL)
        s.blit(lb,(sx-lb.get_width()//2,sy-pr-18))

# ============================================================================
# 技能树
# ============================================================================
@dataclass
class SD: name:str; br:str; tier:int; col:Tuple; desc:str; stat:str; val:float

class ST:
    ALL={
        'crt':   SD('暴击','off',1,(255,100,100),'暴击率+10%','crit',.10),
        'crtd':  SD('暴击伤','off',2,(255,80,80),'暴击伤害+30%','crit_dmg',.30),
        'burn':  SD('灼烧','off',3,(255,60,60),'旋风斩灼烧5/s','burn_dmg',5.),
        'prc':   SD('贯穿','off',3,(255,80,80),'引导箭穿透+2','pierce',2.),
        'ltn':   SD('雷霆','off',4,(255,200,0),'落雷技能','lightning',0.),
        'blz':   SD('剑刃','off',5,(255,150,0),'全屏AOE技能','blizzard',0.),
        'hp':    SD('体质','def',1,(100,220,100),'生命上限+25','max_hp',25.),
        'hpr':   SD('回复','def',2,(80,200,80),'生命回复+3/s','hp_regen',3.),
        'arm':   SD('护甲','def',2,(150,200,150),'护甲+6','armor',6.),
        'dmgr':  SD('减伤','def',3,(120,180,120),'受伤减伤12%','dmg_red',.12),
        'lst':   SD('吸血','def',4,(200,80,80),'伤害8%回血','lifesteal',.08),
        'inv':   SD('无敌','def',5,(255,255,100),'2秒免疫','invinc',0.),
        'spd':   SD('疾跑','util',1,(100,180,255),'移速+20','speed',20.),
        'mp':    SD('魔力','util',2,(80,120,255),'蓝上限+25','max_mp',25.),
        'pik':   SD('拾取','util',2,(100,255,150),'拾取范围+40','pick_rng',40.),
        'mpr':   SD('冥想','util',3,(60,100,220),'蓝恢复+4/s','mp_regen',4.),
        'xpg':   SD('经验','util',4,(200,255,100),'经验+25%','xp_gain',.25),
        'dsh':   SD('冲刺','util',5,(100,200,255),'位移冲刺','dash',0.),
    }
    PRE={'crtd':['crt'],'burn':['crtd'],'prc':['crtd'],'ltn':['burn'],'blz':['ltn'],
         'hpr':['hp'],'arm':['hp'],'dmgr':['arm'],'lst':['dmgr'],'inv':['lst'],
         'mp':['spd'],'pik':['spd'],'mpr':['mp'],'xpg':['pik'],'dsh':['mpr']}
    def __init__(self): self.sk={k:v for k,v in self.ALL.items()}
    def unlock(self,k)->bool:
        if k not in self.sk or self.sk[k].unlocked: return False
        if any(not self.sk[p].unlocked for p in self.PRE.get(k,[])): return False
        self.sk[k].unlocked=True; return True
    def dr(self,s):
        ov=pygame.Surface((SW,SH),pygame.SRCALPHA); ov.fill((0,0,0,215)); s.blit(ov,(0,0))
        t=FONT_B.render("技能树",True,(255,255,180))
        s.blit(t,(SW//2-t.get_width()//2,15))
        sub=FONT_S.render("按对应字母键解锁  (需有未分配技能点)   ESC关闭",True,(140,140,140))
        s.blit(sub,(SW//2-sub.get_width()//2,50))
        brs=[('off','进攻',180),('def','防御',SW//2),('util','功能',SW-180)]
        by_t={t2:{} for t2 in range(1,6)}
        for k,v in self.sk.items(): by_t[v.tier][v.br]=(k,v)
        ty_y={1:100,2:175,3:250,4:325,5:400}
        for br2,bn,bx in brs:
            lb=FONT.render(bn,True,(150,150,150))
            s.blit(lb,(bx-lb.get_width()//2,65))
        for tier,by_b in ty_y.items():
            for br2,(k,v) in by_b.items():
                branches=[('off','进攻',180),('def','防御',SW//2),('util','功能',SW-180)]
                bx=next((bx2 for b3,_,bx2 in branches if b3==br2),0)
                sy=ty_y[tier]; rw,rh=90,46
                rx,ry=bx-rw//2,sy-rh//2
                avail=all(self.sk[p].unlocked for p in self.PRE.get(k,[]))
                owned=v.unlocked
                bg=SOWN if owned else (SAVAIL if avail else SLOCK)
                pygame.draw.rect(s,bg,(rx,ry,rw,rh),border_radius=6)
                pygame.draw.rect(s,(70,70,70),(rx,ry,rw,rh),1,border_radius=6)
                fn_c=(255,255,255) if owned or avail else (100,100,100)
                nm=FONT_S.render(v.name,True,fn_c)
                s.blit(nm,(rx+rw//2-nm.get_width()//2,ry+5))
                dv_c=(180,255,140) if owned else ((160,200,160) if avail else (85,85,85))
                dv=FONT_S.render(v.desc,True,dv_c)
                s.blit(dv,(rx+rw//2-dv.get_width()//2,ry+24))
                kh=FONT_S.render(f"[{k[:3].upper()}]",True,(120,120,70))
                s.blit(kh,(rx+3,ry+3))

# ============================================================================
# 主动技能
# ============================================================================
class Sk:
    def __init__(self,sid,nm,desc,col,cd,cost,ico,fn):
        self.id=sid; self.nm=nm; self.desc=desc
        self.col=col; self.cd=cd; self.cost=cost
        self.ico=ico; self.fn=fn; self.cdc=0.
    def rd(self,p): return self.cdc<=0 and p.mp>=self.cost
    def use(self,p,g):
        if not self.rd(p): return
        p.mp-=self.cost; self.cdc=self.cd; self.fn(p,g)
    def tick(self,dt): self.cdc=max(0,self.cdc-dt)

def fn_ltn(p,g):
    for e in list(g.enemies):
        if not getattr(e,'dead',False) and d2((p.x,p.y),(e.x,e.y))<300:
            e.take_damage(60,p); g.particles.emit(e.x,e.y,12,(255,220,0),5,20,4)
    g.particles.emit(p.x,p.y,20,(255,220,0),6,15,3)
def fn_blz(p,g):
    for e in list(g.enemies):
        if not getattr(e,'dead',False):
            e.take_damage(40,p); g.particles.emit(e.x,e.y,6,(200,150,255),4,15,3)
def fn_dsh(p,g):
    tx=getattr(g,'mwx',p.x+200); ty=getattr(g,'mwy',p.y)
    dx,dy=tx-p.x,ty-p.y; d=math.hypot(dx,dy)
    if d>0:
        p.x=clamp(p.x+dx/d*160,p.r,MW-p.r)
        p.y=clamp(p.y+dy/d*160,p.r,MH-p.r)
    g.particles.emit(p.x,p.y,15,(100,180,255),4,20,3)
def fn_inv(p,g):
    p.inv=max(p.inv,2.5); g.particles.emit(p.x,p.y,20,(255,255,80),5,30,4)

SKILLS:Dict[str,Sk]={
    'ltn': Sk('ltn','雷霆','落雷60dmg',(255,210,0),4.,30,'L',fn_ltn),
    'blz': Sk('blz','剑刃','全屏40dmg',(200,150,255),6.,40,'B',fn_blz),
    'dsh': Sk('dsh','冲刺','位移160px',(100,200,255),3.,15,'D',fn_dsh),
    'inv': Sk('inv','无敌','2.5秒免疫',(255,255,100),8.,25,'I',fn_inv),
}

# ============================================================================
# 背包
# ============================================================================
class IK(Enum): HPM=0;HPB=1;MPM=2;MPB=3;WPN=4;ARM=5;ACC=6
IDEFS={
    IK.HPM:('中血瓶','+30HP',DHP,30),
    IK.HPB:('大血瓶','+80HP',DHP,80),
    IK.MPM:('中蓝瓶','+30MP',DMP,30),
    IK.MPB:('大蓝瓶','+80MP',DMP,80),
    IK.WPN:('武器碎片','+8ATK',DWP,8),
    IK.ARM:('护甲碎片','+3护甲',DIT,3),
    IK.ACC:('饰品','随机',DIT,0),
}
class Inv:
    def __init__(self): self.hb=[None]*8; self.bp=[None]*16
    def add(self,k,v)->bool:
        if k in(IK.HPM,IK.HPB,IK.MPM,IK.MPB):
            for lst in[self.hb,self.bp]:
                for i,sl in enumerate(lst):
                    if sl and sl[0]==k:
                        lst[i]=(k,v,sl[2]+1); return True
        for lst in[self.hb,self.bp]:
            for i in range(len(lst)):
                if lst[i] is None: lst[i]=(k,v,1); return True
        return False
    def use(self,i)->bool:
        if i<len(self.hb) and self.hb[i]: self.hb[i]=None; return True
        return False
    def dr(self,s,p):
        ov=pygame.Surface((SW,SH),pygame.SRCALPHA); ov.fill((0,0,0,215)); s.blit(ov,(0,0))
        t=FONT_B.render("背包",True,(255,255,180))
        s.blit(t,(SW//2-t.get_width()//2,15))
        hb_l=FONT.render("快捷栏  [1-8] 数字键使用",True,(160,160,160))
        s.blit(hb_l,(SW//2-hb_l.get_width()//2,65))
        for i,sl in enumerate(self.hb):
            bx=SW//2-4*46+i*46; by=100
            self._slot(s,bx,by,sl,str(i+1))
        bp_l=FONT.render("背包  [9-0]",True,(160,160,160))
        s.blit(bp_l,(SW//2-bp_l.get_width()//2,160))
        for i,sl in enumerate(self.bp):
            bx=SW//2-4*46+(i%4)*46; by=195+(i//4)*46
            kstr=str(i+9) if i+9<10 else ''
            self._slot(s,bx,by,sl,kstr)
        hint=FONT_S.render("数字键使用快捷栏物品  |  ESC关闭",True,(120,120,120))
        s.blit(hint,(SW//2-hint.get_width()//2,SH-35))
    def _slot(self,s,x,y,sl,kstr):
        pygame.draw.rect(s,(22,32,22),(x,y,42,42),border_radius=4)
        pygame.draw.rect(s,(55,75,55),(x,y,42,42),1,border_radius=4)
        if sl:
            k,v,cnt=sl; nm,desc,col,_=IDEFS[k]
            pygame.draw.rect(s,col,(x+3,y+3,36,36),border_radius=3)
            ct=FONT_S.render(f"x{cnt}",True,(255,255,255)); s.blit(ct,(x+3,y+3))
        if kstr:
            kh=FONT_S.render(kstr,True,(90,90,90)); s.blit(kh,(x+2,y+27))

# ============================================================================
# 敌人
# ============================================================================
_eid=0
SHAPES=['circle','triangle','square','pentagon','hexagon','star']

@dataclass
class E:
    x:float;y:float;tp:str;hp:float;atk:float;r:float;sp:float;xp:float;col:Tuple;lv:int=1
    dead:bool=False;dt:float=0.;st:float=.6;acd:float=0.
    hurt:float=0.;ang:float=0.;vx:float=0.;vy:float=0.;brn:float=0.;brt:float=0.
    def __post_init__(self):
        global _eid; self.id=_eid; _eid+=1; self.mhp=self.hp
    def tk(self,dmg,p=None):
        self.hp-=dmg; self.hurt=.2
        if p:
            if p.bd>0: self.hp-=p.bd*.4; self.brn=p.bd; self.brt=2.
            if p.ls>0: p.hp=min(p.mhp,p.hp+dmg*p.ls)
        if self.hp<=0 and not self.dead: self.dead=True; self.dt=.35
    def up(self,dt,px,py,pm):
        if self.st>0: self.st-=dt; return 0.
        self.hurt=max(0,self.hurt-dt); self.acd=max(0,self.acd-dt)
        if self.dead: self.dt-=dt; return 0.
        if self.brt>0:
            self.brt-=dt; self.hp-=self.brn*dt*.4
            if random.random()<.25: pm.emit(self.x,self.y,2,(255,100,0),2,10,2)
        dx,dy=px-self.x,py-self.y; d=math.hypot(dx,dy)
        if d>0: self.vx,self.vy=dx/d*self.sp,dy/d*self.sp
        self.x=clamp(self.x+self.vx*dt,self.r,MW-self.r)
        self.y=clamp(self.y+self.vy*dt,self.r,MH-self.r)
        self.ang=math.atan2(dy,dx) if d>0 else self.ang
        if d<self.r+22 and self.acd<=0: self.acd=1.; return self.atk
        return 0.
    def dr(self,s,cx,cy):
        if self.st>0: return
        sx,sy=int(self.x-cx),int(self.y-cy)
        if sx<-70 or sx>SW+70 or sy<-70 or sy>SH+70: return
        if self.dead:
            if self.dt>0:
                a=self.dt/.35; r=max(1,int(self.r*(1.7-a*.7)))
                col=tuple(int(c*a) for c in self.col)
                self._sh(s,sx,sy,r,col,col)
            return
        col=(255,255,255) if self.hurt>0 else self.col
        self._sh(s,sx,sy,int(self.r),col,(255,255,255),2)
        ex=sx+math.cos(self.ang)*self.r*.3; ey=sy+math.sin(self.ang)*self.r*.3
        er=max(2,int(self.r*.28))
        pygame.draw.circle(s,(0,0,0),(int(ex),int(ey)),er)
        pygame.draw.circle(s,(255,255,255),(int(ex),int(ey)),max(1,er-1))
        if self.brt>0:
            for _ in range(3):
                bxx=sx+random.uniform(-self.r,self.r)
                byy=sy+random.uniform(-self.r,self.r)
                pygame.draw.circle(s,(255,80,0),(int(bxx),int(byy)),3)
        bw=int(self.r*2.8);bh=4;by3=sy-int(self.r)-13
        pygame.draw.rect(s,(40,40,40),(sx-bw//2,by3,bw,bh))
        pygame.draw.rect(s,HPc,(sx-bw//2,by3,int(bw*self.hp/max(1,self.mhp)),bh))
        if self.lv>1:
            lv=FONT_S.render(f"Lv{self.lv}",True,(255,220,0))
            s.blit(lv,(sx-lv.get_width()//2,by3-15))
    def _sh(self,s,sx,sy,r,fill,out,wid=2):
        t=self.tp
        if t=='circle':
            pygame.draw.circle(s,fill,(sx,sy),r)
            pygame.draw.circle(s,out,(sx,sy),r,wid)
        elif t=='triangle':
            pts=[(sx+math.cos(1.571+i*2.094)*r,sy+math.sin(1.571+i*2.094)*r) for i in range(3)]
            pygame.draw.polygon(s,fill,pts); pygame.draw.polygon(s,out,pts,wid)
        elif t=='square':
            pygame.draw.rect(s,fill,(sx-r,sy-r,r*2,r*2))
            pygame.draw.rect(s,out,(sx-r,sy-r,r*2,r*2),wid)
        elif t=='pentagon':
            pts=[(sx+math.cos(1.571+i*1.257)*r,sy+math.sin(1.571+i*1.257)*r) for i in range(5)]
            pygame.draw.polygon(s,fill,pts); pygame.draw.polygon(s,out,pts,wid)
        elif t=='hexagon':
            pts=[(sx+math.cos(i*1.047)*r,sy+math.sin(i*1.047)*r) for i in range(6)]
            pygame.draw.polygon(s,fill,pts); pygame.draw.polygon(s,out,pts,wid)
        elif t=='star':
            pts2=[(sx+math.cos(1.571+i*.628)*r*(.55 if i%2 else 1.),
                    sy+math.sin(1.571+i*.628)*r*(.55 if i%2 else 1.)) for i in range(10)]
            pygame.draw.polygon(s,fill,pts2); pygame.draw.polygon(s,out,pts2,wid)

# ============================================================================
# 武器
# ============================================================================
class WW:
    def __init__(self,p): self.p=p; self.act=False; self.ang=0.; self.r=70.; self.dmg=20.
        self.en=100.; self.men=100.; self.cd=0.; self.hg=0
    def up(self,dt):
        self.cd=max(0,self.cd-dt)
        if self.act:
            self.ang+=12*dt; self.en-=28*dt
            if self.en<=0: self.en=0; self.act=False
        else: self.en=min(self.men,self.en+18*dt)
    def try_act(self): 
        if self.act or self.cd>0 or self.en<25: return False
        self.act=True; self.ang=0.; return True
    def can(self): return self.hg<=0
    def con(self): self.hg=8
    def tick(self): self.hg=max(0,self.hg-1)
    def blades(self):
        return [(self.p.x+math.cos(self.ang+i*1.571)*self.r,
                 self.p.y+math.sin(self.ang+i*1.571)*self.r) for i in range(4)]
    def dr(self,s,cx,cy):
        if not self.act: return
        bl=self.blades()
        pts=[(int(x-cx),int(y-cy)) for x,y in bl]
        for i in range(4):
            n=pts[(i+1)%4]; pygame.draw.line(s,(200,170,50),pts[i],n,2)
        for x,y in pts:
            pygame.draw.circle(s,WEAP,(x,y),9); pygame.draw.circle(s,(255,240,150),(x,y),4)

class GA:
    def __init__(self,p): self.p=p; self.arrs=[]; self.cd=0.; self.ct=.75
        self.dmg=35.; self.spd=450.; self.prc=3; self.cost=15
    def fire(self,tx,ty)->bool:
        if self.cd>0 or self.p.mp<self.cost: return False
        self.p.mp-=self.cost; self.cd=self.ct
        a=math.atan2(ty-self.p.y,tx-self.p.x)
        self.arrs.append({'x':self.p.x,'y':self.p.y,'a':a,'spd':self.spd,
            'dmg':self.dmg,'lf':3.5,'prc':self.prc,'ht':set(),'tr':[]})
        return True
    def up(self,dt,enms):
        self.cd=max(0,self.cd-dt)
        for a in self.arrs[:]:
            a['lf']-=dt
            if a['lf']<=0: self.arrs.remove(a); continue
            alive=[e for e in enms if not getattr(e,'dead',False)]
            if alive:
                tgt=min(alive,key=lambda e:d2((a['x'],a['y']),(e.x,e.y)))
                if d2((a['x'],a['y']),(tgt.x,tgt.y))<300:
                    ta=math.atan2(tgt.y-a['y'],tgt.x-a['x'])
                    diff=ta-a['a']
                    while diff>3.14159: diff-=6.28318
                    while diff<-3.14159: diff+=6.28318
                    a['a']+=diff*9*dt
            a['x']+=math.cos(a['a'])*a['spd']*dt
            a['y']+=math.sin(a['a'])*a['spd']*dt
            a['tr'].append((a['x'],a['y']))
            if len(a['tr'])>18: a['tr'].pop(0)
            for e in alive:
                if e.id in a['ht']: continue
                if d2((a['x'],a['y']),(e.x,e.y))<e.r+8:
                    e.tk(a['dmg']); a['ht'].add(e.id); a['prc']-=1
                    if a['prc']<=0: self.arrs.remove(a); break
        self.arrs=[a for a in self.arrs if 0<a['x']<MW and 0<a['y']<MH]
    def dr(self,s,cx,cy):
        for a in self.arrs:
            tr=a['tr']
            for i in range(len(tr)-1):
                t=(i+1)/max(len(tr),1)
                col=(int(255*t),int(120*t),int(50*t))
                pygame.draw.line(s,col,(int(tr[i][0]-cx),int(tr[i][1]-cy)),
                                 (int(tr[i+1][0]-cx),int(tr[i+1][1]-cy)),2)
            sx,sy=int(a['x']-cx),int(a['y']-cy); ang=a['a']
            pts2=[(sx+math.cos(ang)*16,sy+math.sin(ang)*16),
                  (sx+math.cos(ang+2.5)*9,sy+math.sin(ang+2.5)*9),
                  (sx+math.cos(ang+3