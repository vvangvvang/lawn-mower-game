# -*- coding: utf-8 -*-
"""
main.py - 割草大师 - 游戏主入口
实现游戏主循环、事件处理、UI渲染等功能
"""

import pygame
import sys
import math
import random
from config import (SCREEN_W, SCREEN_H, MAP_W, MAP_H, 
                   FONT, FONT_BIG, FONT_SMALL, 
                   dist2, XP_TABLE, C_XP, C_HP, C_MP, C_WEAPON)
from camera import Camera
from particles import ParticleSystem
from map import GameMap
from player import Player


# ============================================================
# 辅助类
# ============================================================

class ClickMarker:
    """
    点击标记
    显示玩家点击移动的目标位置
    """
    
    def __init__(self, x, y):
        """
        初始化点击标记
        
        Args:
            x, y: 目标位置
        """
        self.x = x
        self.y = y
        self.life = 0.5  # 显示时间
        self.alive = True

    def update(self, dt):
        """更新标记"""
        self.life -= dt
        if self.life <= 0:
            self.alive = False

    def draw(self, surf, cam_x, cam_y):
        """绘制标记（圆圈）"""
        sx = int(self.x - cam_x)
        sy = int(self.y - cam_y)
        pygame.draw.circle(surf, (255, 255, 255), (sx, sy), 8, 2)


class Config:
    """
    游戏配置类
    封装游戏运行所需的配置参数
    """
    def __init__(self):
        """初始化配置"""
        self.xp_table = XP_TABLE  # 经验值表


# ============================================================
# 游戏主类
# ============================================================

class Game:
    """
    游戏主类
    管理游戏状态、主循环、事件处理和渲染
    """
    
    def __init__(self):
        """初始化游戏"""
        pygame.init()
        
        # 创建窗口
        self.screen = pygame.display.set_mode((SCREEN_W, SCREEN_H))
        pygame.display.set_caption("割草大师 v2")
        self.clock = pygame.time.Clock()

        # 游戏配置
        self.cfg = Config()
        
        # 创建玩家
        self.player = Player(self.cfg)
        
        # 创建摄像机
        self.cam = Camera(SCREEN_W, SCREEN_H)
        
        # 粒子系统
        self.particles = ParticleSystem()

        # 第一关地图
        self.current_map_idx = 0
        self.current_map = GameMap(0, self.cfg)

        # 游戏状态
        self.markers = []       # 点击标记列表
        self.skill_shards = []  # 技能碎片列表
        self.kills = 0          # 击杀数
        self.state = 'playing'   # 游戏状态

        # UI状态
        self.show_skill_tree = False  # 是否显示技能树
        self.show_inventory = False   # 是否显示背包

    def run(self):
        """
        游戏主循环
        处理事件、更新状态、渲染画面
        """
        running = True
        
        while running:
            # 控制帧率（60 FPS）
            dt = self.clock.tick(60) / 1000.0

            # 处理事件
            for ev in pygame.event.get():
                if ev.type == pygame.QUIT:
                    running = False
                elif ev.type == pygame.KEYDOWN:
                    self._on_key(ev.key, ev.mod)
                elif ev.type == pygame.MOUSEBUTTONDOWN:
                    self._on_mouse_click(ev.button, ev.pos)

            # 更新游戏状态
            if self.state == 'playing':
                self._update(dt)

            # 渲染画面
            self._render()
            pygame.display.flip()

        pygame.quit()
        sys.exit()

    # ============================================================
    # 事件处理
    # ============================================================

    def _on_mouse_click(self, btn, pos):
        """
        处理鼠标点击
        
        Args:
            btn: 按钮（1=左键, 3=右键）
            pos: 点击位置
        """
        if self.state != 'playing':
            return

        # 转换为世界坐标
        wx = pos[0] + self.cam.x
        wy = pos[1] + self.cam.y

        if btn == 1:
            # 左键：攻击或移动
            clicked_enemy = None
            min_d = 60
            for e in self.current_map.enemies:
                if e.dead:
                    continue
                d = dist2(pos, (e.x - self.cam.x, e.y - self.cam.y))
                if d < min_d:
                    min_d = d
                    clicked_enemy = e

            if clicked_enemy:
                # 攻击敌人
                self.player.attack_target = clicked_enemy
                self.player.move_target = None
            else:
                # 移动到点击位置
                self.player.move_target = (wx, wy)
                self.player.attack_target = None
                self.markers.append(ClickMarker(wx, wy))

        elif btn == 3:
            # 右键：发射远程子弹
            clicked_enemy = None
            min_d = 60
            for e in self.current_map.enemies:
                if e.dead:
                    continue
                d = dist2(pos, (e.x - self.cam.x, e.y - self.cam.y))
                if d < min_d:
                    min_d = d
                    clicked_enemy = e

            tx, ty = wx, wy
            if clicked_enemy:
                tx, ty = clicked_enemy.x, clicked_enemy.y

            if self.player.ga.fire(tx, ty):
                self.markers.append(ClickMarker(tx, ty))

    def _on_key(self, key, mod):
        """
        处理键盘按键
        
        Args:
            key: 按键码
            mod: 修饰键
        """
        # ESC：暂停或退出
        if key == pygame.K_ESCAPE:
            if self.show_skill_tree:
                self.show_skill_tree = False
            elif self.show_inventory:
                self.show_inventory = False
            elif self.state == 'playing':
                self.state = 'paused'
            elif self.state == 'paused':
                self.state = 'playing'
            elif self.state == 'dead':
                pygame.quit()
                sys.exit()
            return

        # T：切换技能树
        if key == pygame.K_t:
            self.show_skill_tree = not self.show_skill_tree
            if self.show_skill_tree:
                self.show_inventory = False
            return

        # B：切换背包
        if key == pygame.K_b:
            self.show_inventory = not self.show_inventory
            if self.show_inventory:
                self.show_skill_tree = False
            return

        # 技能树学习
        if self.show_skill_tree:
            skill_key_map = {
                pygame.K_c: 'crt', pygame.K_d: 'hp', pygame.K_s: 'spd',
                pygame.K_e: 'armor', pygame.K_r: 'mpre',
                pygame.K_z: 'burn', pygame.K_p: 'pierce',
                pygame.K_h: 'hpre', pygame.K_x: 'xpg',
            }
            if key in skill_key_map:
                sid = skill_key_map[key]
                if self.player.skill_pts > 0 and self.player.sk_tree.unlock(sid):
                    self.player.skill_pts -= 1
                    s = self.player.sk_tree.skills[sid]
                    self.player.apply_stat(s.stat, s.val)
            return

        # 背包使用物品
        if self.show_inventory:
            key_nums = {
                pygame.K_1: 0, pygame.K_2: 1, pygame.K_3: 2, pygame.K_4: 3,
                pygame.K_5: 4, pygame.K_6: 5, pygame.K_7: 6, pygame.K_8: 7,
            }
            if key in key_nums:
                idx = key_nums[key]
                item, count = self.player.inv.get_item(idx)
                if item and count > 0:
                    kind_name = item.kind.name if hasattr(item.kind, 'name') else str(item.kind)
                    if 'HP' in kind_name and 'MED' in kind_name:
                        self.player.hp = min(self.player.max_hp, self.player.hp + 30)
                    elif 'HP' in kind_name and 'BIG' in kind_name:
                        self.player.hp = min(self.player.max_hp, self.player.hp + 80)
                    elif 'MP' in kind_name and 'MED' in kind_name:
                        self.player.mp = min(self.player.max_mp, self.player.mp + 30)
                    elif 'MP' in kind_name and 'BIG' in kind_name:
                        self.player.mp = min(self.player.max_mp, self.player.mp + 80)
                    elif 'WPN' in kind_name:
                        self.player.atk += 8
                    elif 'ARMOR' in kind_name:
                        self.player.armor += 3
                    self.player.inv.use(idx)
            return

        # 手动技能（1=冲刺, 2=治疗）
        skill_keys = {pygame.K_1: 0, pygame.K_2: 1}
        if key in skill_keys:
            self.player.use_skill(skill_keys[key], self)

        # E：拾取物品
        if key == pygame.K_e and self.state == 'playing':
            self.player.try_pickup(self.current_map.drops, self)

        # R：重新开始
        if key == pygame.K_r and self.state == 'dead':
            self.__init__()

    # ============================================================
    # 游戏更新
    # ============================================================

    def _update(self, dt):
        """更新游戏状态"""
        # 更新玩家
        self.player.update(dt, pygame.key.get_pressed(), self)

        # 旋风斩碰撞
        if self.player.whirlwind.can_hit():
            blades = self.player.whirlwind.get_blades()
            for e in self.current_map.enemies:
                if e.dead:
                    continue
                for blade in blades:
                    bx = blade['x']
                    by = blade['y']
                    if dist2((bx, by), (e.x, e.y)) < (e.radius + 12) ** 2:
                        dmg = self.player.whirlwind.dmg * self.player.skill_dmg_bonus
                        killed = e.take_damage(dmg, self.player)
                        if killed:
                            self.player._on_kill(e, self)
            self.player.whirlwind.consume_hit()

        # 更新地图
        nxt = self.current_map.update(dt, self.player, self.particles)
        if nxt is not None:
            self._next_map(nxt)

        # 更新远程攻击
        self.player.ga.update(dt, self.current_map.enemies, self.particles)

        # 自动拾取技能碎片
        for shard in self.skill_shards[:]:
            if not shard.alive:
                continue
            d2 = (shard.x - self.player.x) ** 2 + (shard.y - self.player.y) ** 2
            if d2 < 80 ** 2:
                shard.alive = False
                # 随机升级一个技能
                choice = random.randint(0, 2)
                if choice == 0:
                    self.player.whirlwind.upgrade()
                elif choice == 1:
                    self.player.homing_arrow.upgrade()
                else:
                    self.player.reflect_arrow.upgrade()
                self.particles.emit(shard.x, shard.y, 15, (255, 200, 50), 8, 0.4)

        # 更新技能碎片
        for shard in self.skill_shards[:]:
            shard.update(dt)
            if not shard.alive:
                self.skill_shards.remove(shard)

        # 更新标记
        for m in self.markers[:]:
            m.update(dt)
            if not m.alive:
                self.markers.remove(m)

        # 更新粒子
        self.particles.update(dt)

        # 摄像机跟随
        self.cam.follow(self.player.x, self.player.y)

        # 死亡检测
        if self.player.hp <= 0:
            self.state = 'dead'

    def _next_map(self, nxt_idx):
        """
        进入下一关
        
        Args:
            nxt_idx: 下一关索引
        """
        self.current_map_idx = nxt_idx
        self.current_map = GameMap(nxt_idx, self.cfg)
        self.player.x, self.player.y = MAP_W // 2, MAP_H // 2
        self.player.attack_target = None
        self.player.move_target = None
        self.skill_shards.clear()
        self.particles.emit(self.player.x, self.player.y, 30, (180, 80, 255), 6, 40)

    # ============================================================
    # 渲染
    # ============================================================

    def _render(self):
        """渲染游戏画面"""
        surf = self.screen
        cx, cy = self.cam.x, self.cam.y

        # 绘制地图
        self.current_map.draw(surf, cx, cy)
        
        # 粒子效果
        self.particles.draw(surf, cx, cy)

        # 技能碎片
        for shard in self.skill_shards:
            shard.draw(surf, cx, cy)

        # 点击标记
        for m in self.markers:
            m.draw(surf, cx, cy)

        # 引导箭
        self.player.homing_arrow.draw(surf, cx, cy)
        
        # 反弹箭
        self.player.reflect_arrow.draw(surf, cx, cy)

        # 玩家
        self.player.draw(surf, cx, cy)
        self.player.draw_ui(surf, cx, cy)
        
        # 远程攻击子弹
        self.player.ga.draw(surf, cx, cy)

        # HUD
        self._draw_hud(surf)

        # UI界面
        if self.show_skill_tree:
            self.player.sk_tree.draw(surf, self.player.owned_skills)

        if self.show_inventory:
            self.player.inv.draw(surf, self.player)

        # 暂停画面
        if self.state == 'paused':
            self._draw_overlay("PAUSED - ESC", (255, 255, 255))

        # 死亡画面
        if self.state == 'dead':
            self._draw_death_screen()

    def _draw_hud(self, surf):
        """
        绘制HUD（抬头显示）
        
        Args:
            surf: 绘制表面
        """
        p = self.player

        # HUD背景（扩大）
        pygame.draw.rect(surf, (5, 10, 5), (0, 0, SCREEN_W, 55))
        pygame.draw.line(surf, (50, 80, 50), (0, 55), (SCREEN_W, 55), 2)

        # ===== 左侧：等级和经验 =====
        lv_tx = FONT_BIG.render(f"等级 {p.lvl}", True, C_XP)
        surf.blit(lv_tx, (15, 8))
        
        # 经验条
        need = self.cfg.xp_table[p.lvl - 1] if p.lvl <= len(self.cfg.xp_table) else 9999
        xr = p.xp / need if need > 0 else 0
        self._bar(surf, 15, 32, 180, 16, xr, C_XP, f"经验 {int(p.xp)}/{int(need)}", False)

        # ===== 中左：血条蓝条 =====
        self._bar(surf, 210, 8, 130, 16, p.hp / max(1, p.max_hp), C_HP, f"生命", False)
        self._bar(surf, 350, 8, 130, 16, p.mp / max(1, p.max_mp), C_MP, f"魔法", False)

        # 技能点
        if p.skill_pts > 0:
            pt_tx = FONT.render(f"技能点 +{p.skill_pts}", True, (255, 200, 50))
            surf.blit(pt_tx, (210, 32))

        # ===== 中间：旋风斩 =====
        ww = p.whirlwind
        ww_tx = FONT.render(f"旋风斩 Lv.{ww.level}", True, (200, 220, 100))
        surf.blit(ww_tx, (500, 8))
        ww_detail = FONT_SMALL.render(f"{ww.blade_count}把武器", True, (120, 120, 120))
        surf.blit(ww_detail, (500, 30))

        # ===== 中右：引导箭 =====
        ha = p.homing_arrow
        ha_tx = FONT.render(f"引导箭 Lv.{ha.level}", True, (255, 200, 100))
        surf.blit(ha_tx, (680, 8))
        ha_detail = FONT_SMALL.render(f"间隔{ha.interval:.1f}秒", True, (120, 120, 120))
        surf.blit(ha_detail, (680, 30))

        # ===== 右侧：反弹箭 =====
        ra = p.reflect_arrow
        ra_tx = FONT.render(f"反弹箭 Lv.{ra.level}", True, (100, 200, 255))
        surf.blit(ra_tx, (860, 8))
        ra_detail = FONT_SMALL.render(f"弹跳{ra.max_bounces}次", True, (120, 120, 120))
        surf.blit(ra_detail, (860, 30))

        # ===== 最右：击杀信息 =====
        info = FONT.render(f"地图 {self.current_map_idx + 1}", True, (160, 180, 160))
        surf.blit(info, (SCREEN_W - 180, 8))
        kill_tx = FONT.render(f"击杀 {self.kills}", True, (160, 180, 160))
        surf.blit(kill_tx, (SCREEN_W - 180, 30))

    def _bar(self, surf, x, y, w, h, ratio, col, label="", big=True):
        """
        绘制进度条
        
        Args:
            surf: 绘制表面
            x, y: 位置
            w, h: 宽高
            ratio: 进度比例 (0-1)
            col: 颜色
            label: 显示文字
            big: 是否大字体
        """
        ratio = max(0, min(1, ratio))
        # 背景
        pygame.draw.rect(surf, (20, 20, 20), (x, y, w, h), border_radius=4)
        # 进度
        pygame.draw.rect(surf, col, (x, y, int(w * ratio), h), border_radius=4)
        # 边框
        pygame.draw.rect(surf, (80, 80, 80), (x, y, w, h), 1, border_radius=4)
        # 文字
        if label:
            fn = FONT if big else FONT_SMALL
            tx = fn.render(label, True, (255, 255, 255))
            tx.set_alpha(200)
            surf.blit(tx, (x + 4, y + 1))

    def _draw_overlay(self, text, color):
        """
        绘制半透明覆盖层
        
        Args:
            text: 显示文字
            color: 文字颜色
        """
        ov = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
        ov.fill((0, 0, 0, 160))
        self.screen.blit(ov, (0, 0))
        t = FONT_BIG.render(text, True, color)
        self.screen.blit(t, (SCREEN_W // 2 - t.get_width() // 2, SCREEN_H // 2 - 20))

    def _draw_death_screen(self):
        """绘制死亡画面"""
        ov = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
        ov.fill((0, 0, 0, 200))
        self.screen.blit(ov, (0, 0))

        t = FONT_BIG.render("GAME OVER", True, (255, 60, 60))
        self.screen.blit(t, (SCREEN_W // 2 - t.get_width() // 2, SCREEN_H // 2 - 100))

        # 统计数据
        stats = [
            f"地图: {self.current_map_idx + 1}",
            f"等级: {self.player.lvl}",
            f"总经验: {int(self.player.total_xp)}",
            f"击杀: {self.kills}",
            f"旋风斩 Lv.{self.player.whirlwind.level}",
            f"引导箭 Lv.{self.player.homing_arrow.level}",
            f"反弹箭 Lv.{self.player.reflect_arrow.level}",
        ]
        for i, s in enumerate(stats):
            tx = FONT.render(s, True, (200, 200, 200))
            self.screen.blit(tx, (SCREEN_W // 2 - tx.get_width() // 2, 
                                SCREEN_H // 2 - 40 + i * 28))

        hint = FONT.render("R - Restart  |  ESC - Quit", True, (150, 150, 150))
        self.screen.blit(hint, (SCREEN_W // 2 - hint.get_width() // 2, 
                              SCREEN_H // 2 + 160))


# ============================================================
# 程序入口
# ============================================================

if __name__ == "__main__":
    print("=" * 50)
    print("  Lawn Mower v2 - Auto Skill System")
    print("=" * 50)
    print("  Skills auto-trigger, collect shards to upgrade!")
    print("  WASD: Move | LMB: Attack | RMB: Shoot")
    print("  E: Pickup | T: Skill Tree | B: Inventory")
    print("=" * 50)
    Game().run()
