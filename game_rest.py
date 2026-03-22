# ============================================================================
# 玩家
# ============================================================================
class Player:
    def __init__(self):
        self.x, self.y = MW//2, MH//2
        self.r = 18.; self.spd = 200.; self.bs = 200.
        self.mhp = 100.; self.hp = 100.; self.mmp = 100.; self.mp = 100.
        self.atk = 20.; self.arm = 0.; self.inv = 0.; self.hurt = 0.; self.ang = 0.
        self.lvl = 1; self.xp = 0.; self.tx = 0.; self.spts = 0
        self.crit = 0.; self.cdmg = 1.5; self.bd = 0.; self.prc = 0.
        self.hpr = 0.; self.mpr = 0.; self.prng = 60.; self.xpg = 1.; self.dmgr = 0.; self.ls = 0.
        self.mt = None; self.at = None
        self.ww = WW(self); self.ga = GA(self)
        self.sks = [None]*6; self.own = []; self.usl = 2
        self.inv_obj = Inv(); self.st = ST()

    def ap(self, st, val):
        if st == 'max_hp': self.mhp += val; self.hp = min(self.hp+val*.3, self.mhp)
        elif st == 'max_mp': self.mmp += val; self.mp = min(self.mp+val*.3, self.mmp)
        elif st == 'atk': self.atk += val
        elif st == 'speed': self.spd = min(500, self.spd+val)
        elif st == 'crit': self.crit = min(.8, self.crit+val)
        elif st == 'crit_dmg': self.cdmg += val
        elif st == 'hp_regen': self.hpr += val
        elif st == 'mp_regen': self.mpr += val
        elif st == 'armor': self.arm += val
        elif st == 'dmg_red': self.dmgr = min(.7, self.dmgr+val)
        elif st == 'lifesteal': self.ls = min(.5, self.ls+val)
        elif st == 'pick_rng': self.prng += val
        elif st == 'xp_gain': self.xpg = min(3., self.xpg+val)
        elif st == 'burn_dmg': self.bd += val
        elif st == 'pierce': self.prc += int(val)
        elif st in ('lightning','blizzard','dash','invinc'):
            if st not in self.own:
                self.own.append(st)
                for i in range(len(self.sks)):
                    if self.sks[i] is None: self.sks[i] = SKILLS[st]; break

    def up(self, dt, keys, game):
        mx, my = 0., 0.
        if keys[pygame.K_w] or keys[pygame.K_UP]: my -= 1
        if keys[pygame.K_s] or keys[pygame.K_DOWN]: my += 1
        if keys[pygame.K_a] or keys[pygame.K_LEFT]: mx -= 1
        if keys[pygame.K_d] or keys[pygame.K_RIGHT]: mx += 1
        if self.mt:
            dx, dy = self.mt[0]-self.x, self.mt[1]-self.y; d = (dx*dx+dy*dy)**0.5
            if d > 5:
                self.x = clamp(self.x+dx/d*self.spd*dt, self.r, MW-self.r)
                self.y = clamp(self.y+dy/d*self.spd*dt, self.r, MH-self.r)
            else: self.mt = None
        elif mx or my:
            n = (mx*mx+my*my)**0.5
            self.x = clamp(self.x+mx/n*self.spd*dt, self.r, MW-self.r)
            self.y = clamp(self.y+my/n*self.spd*dt, self.r, MH-self.r)
        if self.at:
            e = self.at
            if getattr(e, 'dead', False): self.at = None
            elif d2((self.x,self.y),(e.x,e.y)) < self.r+e.r+8:
                isc = random.random() < self.crit
                dmg = self.atk * (self.cdmg if isc else 1.)
                e.tk(dmg, self)
            elif self.mt is None:
                dx, dy = e.x-self.x, e.y-self.y; d = (dx*dx+dy*dy)**0.5
                if d > 0:
                    self.x = clamp(self.x+dx/d*self.spd*dt, self.r, MW-self.r)
                    self.y = clamp(self.y+dy/d*self.spd*dt, self.r, MH-self.r)
        if game:
            self.ang = math.atan2(game.mwy-self.y, game.mwx-self.x)
            for dr in list(game.drops):
                if d2((self.x,self.y),(dr.x,dr.y)) < self.prng: self._pk(dr, game)
        if keys[pygame.K_SPACE]:
            if self.ww.try_act() and game: game.particles.emit(self.x,self.y,20,(255,210,0),6,20,5)
        for i, k in enumerate([pygame.K_1,pygame.K_2,pygame.K_3,pygame.K_4,pygame.K_5,pygame.K_6]):
            if i < len(self.sks) and self.sks[i] and keys[k]: self.sks[i].use(self, game)
        self.ww.up(dt)
        if game: self.ga.up(dt, game.enemies)
        for sk in self.sks:
            if sk: sk.tick(dt)
        self.ww.tick()
        self.hp = min(self.mhp, self.hp+self.hpr*dt)
        self.mp = min(self.mmp, self.mp+self.mpr*dt)
        self.inv = max(0, self.inv-dt); self.hurt = max(0, self.hurt-dt)

    def tpk(self, drops, game):
        for dr in list(drops):
            if d2((self.x,self.y),(dr.x,dr.y)) < self.prng: self._pk(dr, game)

    def _pk(self, dr, game):
        if dr.k == DK.HP: self.hp = min(self.mhp, self.hp+dr.val)
        elif dr.k == DK.MP: self.mp = min(self.mmp, self.mp+dr.val)
        elif dr.k == DK.XP: self.gxp(dr.val)
        elif dr.k == DK.WPN: self.atk += dr.val
        elif dr.k == DK.ARM: self.arm += dr.val
        elif dr.k == DK.ITM: self.inv_obj.add(IK(random.randint(0,5)), 0)
        if dr in game.drops: game.drops.remove(dr)

    def gxp(self, amt):
        self.xp += amt * self.xpg; self.tx += amt * self.xpg
        need = XP_TBL[self.lvl-1] if self.lvl <= len(XP_TBL) else 9999
        if self.xp >= need:
            self.xp -= need; self.lvl += 1; self.spts += 1
            self.mhp += 8; self.hp = min(self.hp+8, self.mhp)
            self.mmp += 5; self.mp = min(self.mp+5, self.mmp)
            self.atk += 3; self.spd = min(500, self.spd+3)

    def td(self, amt):
        if self.inv > 0: return
        actual = max(1, amt*(1-self.dmgr) - self.arm*.1)
        self.hp -= actual; self.hurt = .25; self.inv = .3

    def dr(self, s, cx, cy):
        sx, sy = int(self.x-cx), int(self.y-cy)
        if self.inv > 0 and int(self.inv*15) % 2 == 0: return
        col = (255,100,100) if self.hurt > 0 else PL
        pts = [
            (sx+math.cos(self.ang)*22, sy+math.sin(self.ang)*22),
            (sx+math.cos(self.ang+2.5)*15, sy+math.sin(self.ang+2.5)*15),
            (sx-math.cos(self.ang)*10, sy-math.sin(self.ang)*10),
            (sx+math.cos(self.ang-2.5)*15, sy+math.sin(self.ang-2.5)*15),
        ]
        pygame.draw.polygon(s, col, pts)
        pygame.draw.polygon(s, (200,240,255), pts, 2)
        pygame.draw.circle(s, PCI, (int(sx+math.cos(self.ang)*5), int(sy+math.sin(self.ang)*5)), 5)
        if self.mt:
            mx2, my2 = int(self.mt[0]-cx), int(self.mt[1]-cy)
            pygame.draw.circle(s, (200,255,100), (mx2,my2), 10, 2)
            pygame.draw.circle(s, (200,255,100), (mx2,my2), 3)
        if self.at and not getattr(self.at, 'dead', False):
            ex = int(self.at.x-cx); ey = int(self.at.y-cy)
            pygame.draw.line(s, (255,80,80), (sx,sy),(ex,ey), 1)

    def dr_ui(self, s, cx, cy):
        self.ww.dr(s, cx, cy); self.ga.dr(s, cx, cy)


# ============================================================================
# 点击标记
# ============================================================================
class Marker:
    def __init__(self, x, y):
        self.x, self.y = x, y; self.life = 1.5; self.age = 0.
    def up(self, dt): self.age += dt; self.life -= dt
    @property def alv(self): return self.life > 0
    def dr(self, s, cx, cy):
        sx, sy = int(self.x-cx), int(self.y-cy)
        r = int(16+self.age*35); a = max(0, int(220*self.life))
        if a < 10: return
        ring = pygame.Surface((r*2+6, r*2+6), pygame.SRCALPHA)
        pygame.draw.circle(ring, (*MARK, a//4), (r+3,r+3), r, 3)
        s.blit(ring, (sx-r-3,sy-r-3), special_flags=pygame.BLEND_RGBA_ADD)
        pygame.draw.circle(s, (*MARK, a), (sx,sy), 6, 2)


# ============================================================================
# 游戏地图
# ============================================================================
class GMap:
    def __init__(self, idx):
        self.idx = idx; self.w, self.h = MW, MH
        self.gm = GM(); self.enemies = []; self.drops = []; self.tps = []
        self._gen()

    def _gen(self):
        cnt = BASE_EN + self.idx*4
        shapes = ['circle', 'triangle', 'square']
        if self.idx >= 2: shapes.append('pentagon')
        if self.idx >= 4: shapes.append('hexagon')
        if self.idx >= 6: shapes.append('star')
        for _ in range(cnt):
            while True:
                x = random.uniform(80, self.w-80); y = random.uniform(80, self.h-80)
                if ((x-MW//2)**2+(y-MH//2)**2)**0.5 > 200: break
            hp = 30 * (HP_SCL**self.idx)
            self.enemies.append(E(x, y, random.choice(shapes), hp,
                10+self.idx*3, random.uniform(14,28),
                random.uniform(75,130)+self.idx*5, 5+self.idx*2.5,
                random.choice(ECOLS), self.idx+1))
        while True:
            tx = random.uniform(200, self.w-200); ty = random.uniform(200, self.h-200)
            if ((tx-MW//2)**2+(ty-MH//2)**2)**0.5 > 250: break
        self.tps.append(TP(tx, ty, self.idx+1))

    def up(self, dt, player, pm):
        self.gm.up(dt); dead = []
        for e in self.enemies[:]:
            dmg = e.up(dt, player.x, player.y, pm)
            if dmg > 0: player.td(dmg)
            if e.dead and e.dt <= 0: self._kill(e, player, pm); dead.append(e)
        for e in dead:
            if e in self.enemies: self.enemies.remove(e)
        for dr in self.drops[:]:
            dr.tick()
            if dr.life <= 0: self.drops.remove(dr)
        for tp in self.tps:
            tp.up(dt)
            if d2((player.x,player.y),(tp.x,tp.y)) < tp.r: return tp.t
        return None

    def _kill(self, e, player, pm):
        pm.emit(e.x, e.y, 15, e.col, 5, 25, 4)
        self.drops.append(Drop(e.x, e.y, DK.XP, e.xp, col=DXP))
        if random.random() < .40: self.drops.append(Drop(e.x+random.uniform(-25,25), e.y+random.uniform(-25,25), DK.HP, 20, col=DHP))
        if random.random() < .35: self.drops.append(Drop(e.x+random.uniform(-25,25), e.y+random.uniform(-25,25), DK.MP, 15, col=DMP))
        if random.random() < .12: self.drops.append(Drop(e.x+random.uniform(-20,20), e.y+random.uniform(-20,20), DK.ITM, 0, col=DIT))
        if random.random() < .08: self.drops.append(Drop(e.x+random.uniform(-20,20), e.y+random.uniform(-20,20), DK.ARM, 3, col=DIT))
        if random.random() < .05: self.drops.append(Drop(e.x+random.uniform(-20,20), e.y+random.uniform(-20,20), DK.WPN, 5, col=DWP))

    def dr(self, s, cx, cy):
        s.fill(BG); self.gm.dr(s, cx, cy)
        for tp in self.tps: tp.dr(s, cx, cy)
        for dr in self.drops: dr.dr(s, cx, cy)
        for e in self.enemies: e.dr(s, cx, cy)


# ============================================================================
# 摄像机
# ============================================================================
class Cam:
    def __init__(self): self.x, self.y = 0., 0.
    def flw(self, tx, ty): self.x = clamp(tx-SW//2, 0, MW-SW); self.y = clamp(ty-SH//2, 0, MH-SH)


# ============================================================================
# 游戏主类
# ============================================================================
class Game:
    def __init__(self):
        self.particles = PM(); self.cam = Cam(); self.midx = 0
        self.gmap = GMap(0)
        self.player = Player()
        self.markers = []; self.kills = 0
        self.state = 'playing'; self.sst = False; self.sinv = False
        self.mx = SW//2; self.my = SH//2; self.mwx = MW//2; self.mwy = MH//2

    def run(self):
        while True:
            dt = min(CLOCK.tick(FPS)/1000., .05)
            self._ev()
            if self.state == 'playing' and not(self.sst or self.sinv): self._up(dt)
            self._dr(); pygame.display.flip()

    def _ev(self):
        self.mx, self.my = pygame.mouse.get_pos()
        self.mwx = self.mx + self.cam.x; self.mwy = self.my + self.cam.y
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT: pygame.quit(); sys.exit()
            elif ev.type == pygame.KEYDOWN: self._key(ev.key)
            elif ev.type == pygame.MOUSEBUTTONDOWN: self._clk(ev.button, ev.pos)

    def _clk(self, btn, pos):
        if self.state != 'playing' or self.sst or self.sinv: return
        wx = pos[0]+self.cam.x; wy = pos[1]+self.cam.y
        if btn == 1:
            hit = None; md = 55
            for e in self.gmap.enemies:
                if getattr(e, 'dead', False): continue
                d = d2(pos, (e.x-self.cam.x, e.y-self.cam.y))
                if d < md: md = d; hit = e
            if hit: self.player.at = hit; self.player.mt = None
            else: self.player.mt = (wx, wy); self.player.at = None; self.markers.append(Marker(wx, wy))
        elif btn == 3:
            hit = None; md = 55
            for e in self.gmap.enemies:
                if getattr(e, 'dead', False): continue
                d = d2(pos, (e.x-self.cam.x, e.y-self.cam.y))
                if d < md: md = d; hit = e
            tx = hit.x if hit else wx; ty = hit.y if hit else wy
            if self.player.ga.fire(tx, ty): self.markers.append(Marker(tx, ty))

    def _key(self, key):
        p = self.player
        if key == pygame.K_ESCAPE:
            if self.sst: self.sst = False
            elif self.sinv: self.sinv = False
            elif self.state == 'paused': self.state = 'playing'
            elif self.state == 'playing': self.state = 'paused'
            return
        if key == pygame.K_t:
            self.sst = not self.sst
            if self.sst: self.sinv = False
            return
        if key == pygame.K_b:
            self.sinv = not self.sinv
            if self.sinv: self.sst = False
            return
        if self.sst:
            sm = {'c':'crt','d':'hp','s':'spd','e':'arm','r':'mpr','z':'burn','p':'prc',
                  'l':'ltn','w':'blz','v':'dsh','i':'inv','h':'hpr','g':'dmgr','n':'lst',
                  'x':'xpg','o':'pik','a':'crtd','u':'mp'}
            try:
                ch = chr(key).lower()
                if ch in sm and p.spts > 0:
                    sid = sm[ch]
                    if p.st.unlock(sid):
                        p.spts -= 1; s = p.st.sk[sid]; p.ap(s.stat, s.val)
            except: pass
            return
        if self.sinv:
            nk = {pygame.K_1:0,pygame.K_2:1,pygame.K_3:2,pygame.K_4:3,
                  pygame.K_5:4,pygame.K_6:5,pygame.K_7:6,pygame.K_8:7}
            if key in nk:
                sl = p.inv_obj.hb[nk[key]]
                if sl:
                    k, v, cnt = sl
                    if k == IK.HPM: p.hp = min(p.mhp, p.hp+30)
                    elif k == IK.HPB: p.hp = min(p.mhp, p.hp+80)
                    elif k == IK.MPM: p.mp = min(p.mmp, p.mp+30)
                    elif k == IK.MPB: p.mp = min(p.mmp, p.mp+80)
                    elif k == IK.WPN: p.atk += 8
                    elif k == IK.ARM: p.arm += 3
                    p.inv_obj.use(nk[key])
            return
        if key == pygame.K_r and self.state == 'dead':
            global _eid; _eid = 0; self.__init__()
        if key == pygame.K_e and self.state == 'playing': p.tpk(self.gmap.drops, self)

    def _up(self, dt):
        global _eid
        p = self.player
        p.up(dt, pygame.key.get_pressed(), self)
        if p.ww.act and p.ww.can():
            hit = set()
            for e in self.gmap.enemies:
                if getattr(e, 'dead', False): continue
                for bx, by in p.ww.blades():
                    if d2((bx,by),(e.x,e.y)) < e.r+9 and e.id not in hit:
                        e.tk(p.ww.dmg, p); hit.add(e.id)
            if hit: p.ww.con()
        nxt = self.gmap.up(dt, p, self.particles)
        if nxt is not None:
            _eid = 0; self.midx = nxt; self.gmap = GMap(nxt)
            p.x, p.y = MW//2, MH//2; p.at = None; p.mt = None
            self.particles.emit(p.x, p.y, 30, (180,80,255), 6, 40, 4)
        for m in self.markers[:]:
            m.up(dt)
            if not m.alv: self.markers.remove(m)
        self.particles.up(dt); self.cam.flw(p.x, p.y)
        if p.hp <= 0: self.state = 'dead'

    def _dr(self):
        s = SCREEN; cx, cy = self.cam.x, self.cam.y
        self.gmap.dr(s, cx, cy)
        if cx < 5: pygame.draw.rect(s, (5,5,10), (0,0,int(-cx),SH))
        if cy < 5: pygame.draw.rect(s, (5,5,10), (0,0,SW,int(-cy)))
        if cx+SW > MW: pygame.draw.rect(s, (5,5,10), (int(MW-cx),0,SW,SH))
        if cy+SH > MH: pygame.draw.rect(s, (5,5,10), (0,int(MH-cy),SW,SH))
        self.particles.dr(s, cx, cy)
        for m in self.markers: m.dr(s, cx, cy)
        self.player.dr(s, cx, cy); self.player.dr_ui(s, cx, cy)
        self._hud(s)
        if self.sst: self.player.st.dr(s)
        if self.sinv: self.player.inv_obj.dr(s, self.player)
        if self.state == 'paused':
            ov = pygame.Surface((SW,SH), pygame.SRCALPHA); ov.fill((0,0,0,160)); s.blit(ov,(0,0))
            t = FONT_B.render("暂停  ESC继续", True, (255,255,255)); s.blit(t, (SW//2-t.get_width()//2, SH//2-20))
        if self.state == 'dead':
            ov = pygame.Surface((SW,SH), pygame.SRCALPHA); ov.fill((0,0,0,200)); s.blit(ov,(0,0))
            t = FONT_B.render("游戏结束", True, (255,60,60)); s.blit(t, (SW//2-t.get_width()//2, SH//2-100))
            stats = [f"地图: {self.midx+1}", f"等级: {self.player.lvl}", f"总经验: {int(self.player.tx)}", f"击杀: {self.kills}"]
            for i, st in enumerate(stats):
                tx = FONT.render(st, True, (200,200,200)); s.blit(tx, (SW//2-tx.get_width()//2, SH//2-40+i*32))
            hint = FONT.render("R 重新开始  |  ESC 退出", True, (150,150,150))
            s.blit(hint, (SW//2-hint.get_width()//2, SH//2+100))

    def _hud(self, s):
        p = self.player
        pygame.draw.rect(s, (5,10,5), (0,0,SW,62)); pygame.draw.line(s, (50,80,50), (0,62),(SW,62),2)
        lv_t = FONT_B.render(f"Lv.{p.lvl}", True, XPc); s.blit(lv_t, (18,12))
        need = XP_TBL[p.lvl-1] if p.lvl <= len(XP_TBL) else 9999
        xr = p.xp/need if need > 0 else 0
        self._bar(s, 140, 15, 180, 18, xr, XPc, f"XP {int(p.xp)}/{int(need)}")
        if p.spts > 0:
            pt_t = FONT.render(f"技能点: {p.spts}", True, (255,200,50)); s.blit(pt_t, (340, 18))
        self._bar(s, 340, 36, 180, 16, p.hp/p.mhp, HPc, f"HP {int(p.hp)}/{int(p.mhp)}", False)
        self._bar(s, 530, 15, 160, 18, p.mp/p.mmp, MPc, f"MP {int(p.mp)}/{int(p.mmp)}")
        if p.mpr > 0:
            reg = FONT_S.render(f"+{p.mpr:.1f}/s", True, (100,150,255)); s.blit(reg, (695, 18))
        ww_r = p.ww.en/p.ww.men
        self._bar(s, 530, 36, 80, 14, ww_r, WEAP, "斩", False)
        self._skillbar(s)
        info = FONT.render(f"地图 {self.midx+1}  击杀 {self.kills}", True, (160,180,160))
        s.blit(info, (SW-250, 18))
        hints = [("LMB","移动/攻击",(200,200,200)),("RMB","远程",(200,120,80)),
                 ("空格","旋风斩",(255,210,50)),("E","拾取",(100,255,150)),
                 ("T","技能树",(100,180,255)),("B","背包",(200,100,255)),("1-6","技能",(200,200,100))]
        for i, (k,d,c) in enumerate(hints):
            x = 10+i*168; k_t = FONT_S.render(f"[{k}]", True, c); d_t = FONT_S.render(d, True, (150,150,150))
            s.blit(k_t, (x, SH-42)); s.blit(d_t, (x, SH-26))

    def _bar(self, s, x, y, w, h, ratio, col, label="", big=True):
        ratio = max(0, min(1, ratio))
        pygame.draw.rect(s, (20,20,20), (x,y,w,h), border_radius=4)
        pygame.draw.rect(s, col, (x,y,int(w*ratio),h), border_radius=4)
        pygame.draw.rect(s, (80,80,80), (x,y,w,h), 1, border_radius=4)
        if label:
            fn = FONT if big else FONT_S
            tx = fn(label, True, (255,255,255)); tx.set_alpha(200)
            s.blit(tx, (x+4, y+2 if big else y+1))

    def _skillbar(self, s):
        p = self.player; x0 = 720; y = 10; sw = 44
        for i in range(6):
            x = x0+i*sw; locked = i >= p.usl; sk = p.sks[i]
            bg = (20,30,20) if not locked else (15,15,15)
            pygame.draw.rect(s, bg, (x,y,40,40), border_radius=4)
            pygame.draw.rect(s, (60,90,60) if not locked else (40,40,40), (x,y,40,40), 1, border_radius=4)
            if locked:
                lk = FONT_S.render("X", True, (80,80,80)); s.blit(lk, (x+15,y+12))
            elif sk:
                pygame.draw.rect(s, sk.col, (x+2,y+2,36,36), border_radius=3)
                if sk.cdc > 0:
                    frac = sk.cdc/sk.cd
                    ov = pygame.Surface((40, int(40*frac)), pygame.SRCALPHA); ov.fill((0,0,0,150)); s.blit(ov, (x,y))
                nm = FONT_S.render(sk.ico, True, (255,255,255)); s.blit(nm, (x+14,y+12))
                kb = FONT_S.render(str(i+1), True, (180,180,100)); s.blit(kb, (x+2,y+24))
            else:
                nm = FONT_S.render("-", True, (50,50,50)); s.blit(nm, (x+15,y+12))
            nb = FONT_S.render(str(i+1), True, (100,100,60)); s.blit(nb, (x+2,y+2))


if __name__ == "__main__":
    print("="*55)
    print("  割草大师 v2 - Lawn Mower Game")
    print("="*55)
    print("  WASD/方向键 移动  |  左键空地=移动, 左键敌人=攻击")
    print("  右键=远程引导箭  |  空格=旋风斩  |  1-6=技能")
    print("  E=拾取  |  T=技能树  |  B=背包  |  ESC=暂停")
    print("="*55)
    Game().run()
