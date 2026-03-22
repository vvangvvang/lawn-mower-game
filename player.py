# -*- coding: utf-8 -*-
"""
player.py - 玩家角色系统
实现玩家角色、属性、三个主动技能、手动技能等功能
"""

import pygame
import math
import random
from config import SCREEN_W, SCREEN_H, MAP_W, MAP_H, C_PLAYER, C_HP, C_MP, dist, dist2
from config import FONT, FONT_SMALL, FONT_BIG
from skills import Whirlwind, HomingArrow, ReflectArrow, SkillTree
from items import Inventory


class Player:
    """
    玩家角色类
    包含角色属性、移动、攻击、技能管理等功能
    """
    
    def __init__(self, cfg):
        """
        初始化玩家
        
        Args:
            cfg: 游戏配置对象
        """
        self.cfg = cfg
        
        # 位置（地图中心）
        self.x = MAP_W // 2
        self.y = MAP_H // 2
        self.radius = 18  # 碰撞半径

        # 移动方向（用于箭头朝向）
        self.vx = 0
        self.vy = 0

        # 基础属性
        self.max_hp = 100
        self.hp = self.max_hp
        self.max_mp = 100
        self.mp = self.max_mp
        self.spd = 180      # 移动速度
        self.atk = 15       # 攻击力
        self.armor = 0      # 护甲值

        # 回复属性
        self.hp_regen = 0.5   # 每秒回复生命
        self.mp_regen = 3     # 每秒回复魔法

        # 等级系统
        self.lvl = 1
        self.xp = 0
        self.total_xp = 0
        self.skill_pts = 0    # 技能点数

        # =================
        # 三个自动技能
        # =================
        self.whirlwind = Whirlwind()       # 旋风斩
        self.whirlwind.owner_x = self.x
        self.whirlwind.owner_y = self.y
        
        self.homing_arrow = HomingArrow()  # 引导箭
        self.reflect_arrow = ReflectArrow()   # 反弹箭

        # 技能树（被动属性）
        self.sk_tree = SkillTree()

        # 技能效果加成
        self.skill_dmg_bonus = 1.0
        self.crit_chance = 0.05
        self.lifesteal = 0
        self.xp_mult = 1.0

        # 目标
        self.move_target = None   # 点击移动目标
        self.attack_target = None # 攻击目标

        # 背包
        self.inv = Inventory()

        # 远程攻击（右键发射的子弹）
        self.ga = GunAttack(self)

        # 当前地图索引
        self.current_map_idx = 0

        # 无敌帧
        self.invincible = 0

        # 冲刺技能
        self.dash_cd = 0
        self.dashing = 0
        self.dash_dx = 0
        self.dash_dy = 0
        
        # 已解锁技能列表（用于技能树显示）
        self.owned_skills = []

    def apply_stat(self, stat, val):
        """
        应用技能树的被动属性加成
        
        Args:
            stat: 属性名称
            val: 属性值
        """
        if stat == 'max_hp':
            self.max_hp += val
            self.hp = min(self.hp, self.max_hp)
        elif stat == 'spd':
            self.spd += val
        elif stat == 'armor':
            self.armor += val
        elif stat == 'hp_regen':
            self.hp_regen += val
        elif stat == 'mp_regen':
            self.mp_regen += val
        elif stat == 'crit':
            self.crit_chance += val
        elif stat == 'lifesteal':
            self.lifesteal += val
        elif stat == 'xp_mult':
            self.xp_mult += val

    def gain_xp(self, amount):
        """
        获得经验值
        
        Args:
            amount: 经验值数量
        """
        amount *= self.xp_mult
        self.xp += amount
        self.total_xp += amount

        # 检查升级
        need = self.cfg.xp_table[self.lvl - 1] if self.lvl <= len(self.cfg.xp_table) else 9999
        while self.xp >= need and self.lvl < 20:
            self.xp -= need
            self.lvl += 1
            self.skill_pts += 1
            
            # 升级奖励
            self.max_hp += 10
            self.hp = self.max_hp
            self.max_mp += 5
            self.mp = self.max_mp
            self.atk += 2
            
            need = self.cfg.xp_table[self.lvl - 1] if self.lvl <= len(self.cfg.xp_table) else 9999

    def take_damage(self, dmg):
        """
        受到伤害
        
        Args:
            dmg: 伤害值
        """
        if self.invincible > 0:
            return
        
        # 护甲减伤
        actual = max(1, dmg - self.armor)
        self.hp -= actual
        self.invincible = 0.3  # 无敌帧

    def update(self, dt, keys, game):
        """
        更新玩家状态
        
        Args:
            dt: 帧时间
            keys: 按键状态
            game: 游戏对象
        """
        # 无敌帧
        if self.invincible > 0:
            self.invincible -= dt

        # 回复
        self.hp = min(self.max_hp, self.hp + self.hp_regen * dt)
        self.mp = min(self.max_mp, self.mp + self.mp_regen * dt)

        # 更新技能
        self.whirlwind.owner_x = self.x
        self.whirlwind.owner_y = self.y
        self.whirlwind.update(dt)

        # 更新引导箭
        self.homing_arrow.update(dt, self.x, self.y, game.current_map.enemies, 
                                  on_kill=lambda e: self._on_kill(e, game),
                                  particles=game.particles)

        # 更新反弹箭
        self.reflect_arrow.update(dt, self.x, self.y, game.current_map.enemies,
                                  on_kill=lambda e: self._on_kill(e, game),
                                  particles=game.particles)

        # 冲刺冷却
        if self.dash_cd > 0:
            self.dash_cd -= dt

        # =================
        # 移动处理
        # =================
        if self.dashing > 0:
            # 冲刺中
            self.dashing -= dt
            self.x += self.dash_dx * dt
            self.y += self.dash_dy * dt
            self.vx = self.dash_dx
            self.vy = self.dash_dy
        else:
            dx, dy = 0, 0
            if keys[pygame.K_w] or keys[pygame.K_UP]:
                dy -= 1
            if keys[pygame.K_s] or keys[pygame.K_DOWN]:
                dy += 1
            if keys[pygame.K_a] or keys[pygame.K_LEFT]:
                dx -= 1
            if keys[pygame.K_d] or keys[pygame.K_RIGHT]:
                dx += 1

            if dx != 0 or dy != 0:
                # 键盘移动
                length = math.sqrt(dx * dx + dy * dy)
                dx /= length
                dy /= length
                self.x += dx * self.spd * dt
                self.y += dy * self.spd * dt
                self.vx = dx * self.spd
                self.vy = dy * self.spd

            elif self.move_target:
                # 点击移动
                tx, ty = self.move_target
                d = dist((self.x, self.y), (tx, ty))
                if d < 10:
                    self.move_target = None
                    self.vx, self.vy = 0, 0
                else:
                    nx = (tx - self.x) / d
                    ny = (ty - self.y) / d
                    self.x += nx * self.spd * dt
                    self.y += ny * self.spd * dt
                    self.vx = nx * self.spd
                    self.vy = ny * self.spd
            else:
                self.vx, self.vy = 0, 0

        # =================
        # 攻击处理
        # =================
        if self.attack_target and not self.attack_target.dead:
            tx, ty = self.attack_target.x, self.attack_target.y
            d = dist((self.x, self.y), (tx, ty))
            if d < 40:
                # 近战攻击范围
                dmg = self.atk
                if random.random() < self.crit_chance:
                    dmg *= 2
                killed = self.attack_target.take_damage(dmg, self)
                if killed:
                    self._on_kill(self.attack_target, game)
                # 吸血
                if self.lifesteal > 0:
                    self.hp = min(self.max_hp, self.hp + dmg * self.lifesteal)
            else:
                # 走向目标
                self.x += (tx - self.x) / d * self.spd * dt
                self.y += (ty - self.y) / d * self.spd * dt
        elif self.attack_target and self.attack_target.dead:
            self.attack_target = None

        # 边界限制
        self.x = max(self.radius, min(MAP_W - self.radius, self.x))
        self.y = max(self.radius, min(MAP_H - self.radius, self.y))

        # 障碍物碰撞
        self.x, self.y = game.current_map.resolve_player_collision(self.x, self.y, self.radius)

    def _on_kill(self, enemy, game):
        """
        击杀敌人回调
        
        Args:
            enemy: 被击杀的敌人
            game: 游戏对象
        """
        game.kills += 1
        self.gain_xp(enemy.xp_reward)
        
        # 30%概率掉落技能碎片
        if random.random() < 0.3:
            from skills import SkillShard
            game.skill_shards.append(SkillShard(enemy.x, enemy.y))

    def try_pickup(self, drops, game):
        """
        拾取掉落物品
        
        Args:
            drops: 掉落物列表
            game: 游戏对象
            
        Returns:
            bool: 是否拾取成功
        """
        pick_range = 80
        
        # 拾取普通掉落
        for d in drops:
            if not d.alive:
                continue
            d2 = (d.x - self.x) ** 2 + (d.y - self.y) ** 2
            if d2 < pick_range ** 2:
                d.alive = False
                self.inv.add(d.kind)
                game.particles.emit(d.x, d.y, 8, d.item.color, 5, 0.3)
                return True
        return False

    def use_skill(self, slot_idx, game):
        """
        手动使用技能
        
        Args:
            slot_idx: 技能槽索引
            game: 游戏对象
            
        Returns:
            bool: 是否使用成功
        """
        # 冲刺 - 槽位0
        if slot_idx == 0:
            if self.dash_cd > 0:
                return False
            
            keys = pygame.key.get_pressed()
            dx, dy = 0, 0
            if keys[pygame.K_w]: dy = -1
            if keys[pygame.K_s]: dy = 1
            if keys[pygame.K_a]: dx = -1
            if keys[pygame.K_d]: dx = 1
            if dx == 0 and dy == 0:
                dx = 1
            length = math.sqrt(dx * dx + dy * dy)
            
            # 冲刺
            self.dash_dx = dx / length * 500
            self.dash_dy = dy / length * 500
            self.dashing = 0.15
            self.invincible = 0.2
            self.dash_cd = 1.5
            game.particles.emit(self.x, self.y, 15, (100, 200, 255), 6, 0.3)
            return True
            
        # 治疗 - 槽位1
        if slot_idx == 1:
            if self.hp >= self.max_hp:
                return False
            self.hp = min(self.max_hp, self.hp + 30)
            game.particles.emit(self.x, self.y, 12, (100, 255, 100), 5, 0.4)
            return True
            
        return False

    def draw(self, surf, cam_x, cam_y):
        """
        绘制玩家
        
        Args:
            surf: 绘制表面
            cam_x, cam_y: 摄像机偏移
        """
        sx = int(self.x - cam_x)
        sy = int(self.y - cam_y)

        # 无敌闪烁
        if self.invincible > 0 and int(self.invincible * 20) % 2 == 0:
            color = (255, 255, 255)
        else:
            color = C_PLAYER

        # =================
        # 绘制箭头形状
        # =================
        # 使用速度方向决定朝向
        dx, dy = self.vx, self.vy
        if dx == 0 and dy == 0:
            dx, dy = 1, 0  # 默认向右
        length = max(1, math.sqrt(dx * dx + dy * dy))
        angle = math.atan2(dy, dx)

        # 箭头四个顶点
        size = self.radius
        points = [
            # 箭头尖端
            (sx + math.cos(angle) * size * 1.5, 
             sy + math.sin(angle) * size * 1.5),
            # 左后
            (sx + math.cos(angle + 2.5) * size, 
             sy + math.sin(angle + 2.5) * size),
            # 中间凹
            (sx + math.cos(angle + math.pi) * size * 0.4, 
             sy + math.sin(angle + math.pi) * size * 0.4),
            # 右后
            (sx + math.cos(angle - 2.5) * size, 
             sy + math.sin(angle - 2.5) * size),
        ]
        pygame.draw.polygon(surf, color, points)
        pygame.draw.polygon(surf, (150, 255, 150), points, 2)

        # 眼睛
        eye_offset = 3
        eye1x = sx + math.cos(angle) * eye_offset + math.cos(angle + 1) * 3
        eye1y = sy + math.sin(angle) * eye_offset + math.sin(angle + 1) * 3
        eye2x = sx + math.cos(angle) * eye_offset + math.cos(angle - 1) * 3
        eye2y = sy + math.sin(angle) * eye_offset + math.sin(angle - 1) * 3
        pygame.draw.circle(surf, (50, 50, 50), (int(eye1x), int(eye1y)), 2)
        pygame.draw.circle(surf, (50, 50, 50), (int(eye2x), int(eye2y)), 2)

        # =================
        # 绘制旋风斩梯形刀刃
        # =================
        for blade in self.whirlwind.get_blades():
            self.whirlwind.draw_blade(surf, cam_x, cam_y, blade)

    def draw_ui(self, surf, cam_x, cam_y):
        """
        绘制玩家头顶的UI（血条）
        
        Args:
            surf: 绘制表面
            cam_x, cam_y: 摄像机偏移
        """
        sx = int(self.x - cam_x)
        sy = int(self.y - cam_y)
        
        bar_w = 40
        hp_ratio = self.hp / max(1, self.max_hp)
        pygame.draw.rect(surf, (30, 30, 30), 
                     (sx - bar_w // 2, sy - self.radius - 15, bar_w, 4))
        pygame.draw.rect(surf, C_HP, 
                     (sx - bar_w // 2, sy - self.radius - 15, 
                      int(bar_w * hp_ratio), 4))


class GunAttack:
    """
    右键远程攻击
    发射普通的飞行子弹
    """
    
    def __init__(self, owner):
        """
        初始化
        
        Args:
            owner: 所属玩家
        """
        self.owner = owner
        self.projectiles = []
        self.cd = 0  # 冷却时间

    def fire(self, tx, ty):
        """
        发射子弹
        
        Args:
            tx, ty: 目标位置
            
        Returns:
            bool: 是否成功发射
        """
        if self.cd > 0:
            return False
        self.cd = 0.4

        # 计算方向
        dx = tx - self.owner.x
        dy = ty - self.owner.y
        d = max(1, math.sqrt(dx * dx + dy * dy))
        dx, dy = dx / d, dy / d

        self.projectiles.append({
            'x': self.owner.x,
            'y': self.owner.y,
            'vx': dx * 450,
            'vy': dy * 450,
            'dmg': self.owner.atk * 0.8,
            'life': 1.5
        })
        return True

    def update(self, dt, enemies, particles):
        """
        更新子弹
        
        Args:
            dt: 帧时间
            enemies: 敌人列表
            particles: 粒子系统
        """
        if self.cd > 0:
            self.cd -= dt

        for p in self.projectiles[:]:
            # 移动
            p['x'] += p['vx'] * dt
            p['y'] += p['vy'] * dt
            p['life'] -= dt

            # 碰撞检测
            for e in enemies:
                if e.dead:
                    continue
                d2 = (p['x'] - e.x) ** 2 + (p['y'] - e.y) ** 2
                if d2 < e.radius ** 2:
                    e.take_damage(p['dmg'], self.owner)
                    particles.emit(p['x'], p['y'], 8, (255, 200, 100), 5, 0.3)
                    p['life'] = 0
                    break

            # 生命耗尽或超出范围
            if p['life'] <= 0:
                self.projectiles.remove(p)

    def draw(self, surf, cam_x, cam_y):
        """
        绘制子弹
        
        Args:
            surf: 绘制表面
            cam_x, cam_y: 摄像机偏移
        """
        for p in self.projectiles:
            sx = int(p['x'] - cam_x)
            sy = int(p['y'] - cam_y)
            pygame.draw.circle(surf, (255, 220, 100), (sx, sy), 5)
