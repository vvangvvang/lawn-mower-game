# -*- coding: utf-8 -*-
"""
skills.py - 技能系统
实现三个自动技能：
1. 旋风斩 (Whirlwind) - 近战旋转武器
2. 引导箭 (HomingArrow) - 追踪箭矢
3. 反弹箭 (ReflectArrow) - 可弹跳的箭矢
以及技能碎片、技能树等功能
"""

import pygame
import math
import random
from config import FONT, FONT_SMALL, SCREEN_W, SCREEN_H, dist2


# ============================================================
# 技能碎片
# ============================================================

class SkillShard:
    """
    技能碎片 - 升级技能的材料
    击杀敌人30%概率掉落，拾取后随机升级一个技能
    """
    
    def __init__(self, x, y):
        """
        初始化碎片
        
        Args:
            x, y: 掉落位置
        """
        self.x = x
        self.y = y
        self.radius = 10
        self.alive = True
        self.bob = random.random() * math.pi * 2  # 随机初始浮动相位
        self.color = (255, 200, 50)  # 金色
        
    def update(self, dt):
        """更新浮动动画"""
        self.bob += dt * 4
        
    def draw(self, surf, cam_x, cam_y):
        """绘制碎片（菱形）"""
        if not self.alive:
            return
        
        sx = int(self.x - cam_x)
        sy = int(self.y - cam_y + math.sin(self.bob) * 3)

        # 发光效果
        glow = pygame.Surface((30, 30), pygame.SRCALPHA)
        pygame.draw.circle(glow, (255, 200, 50, 80), (15, 15), 12)
        surf.blit(glow, (sx - 15, sy - 15))

        # 菱形
        pygame.draw.polygon(surf, self.color, [
            (sx, sy - 10),  # 上
            (sx + 6, sy),    # 右
            (sx, sy + 10),  # 下
            (sx - 6, sy)    # 左
        ])


# ============================================================
# 旋风斩 - 近战旋转武器
# ============================================================

class Whirlwind:
    """
    旋风斩技能
    - 自动环绕角色旋转攻击周围的敌人
    - 武器为梯形，柄始终指向玩家
    - 持续激活，无需手动触发
    """
    
    def __init__(self):
        """初始化旋风斩"""
        self.level = 1           # 技能等级
        self.max_level = 10     # 最大等级
        
        # 基础属性
        self.base_dmg = 15      # 基础伤害
        self.dmg = self.base_dmg
        self.radius = 60        # 攻击半径
        self.blade_count = 1    # 初始武器数
        
        self.active = True      # 始终激活
        self.angle = 0         # 当前旋转角度
        self._hit_timer = 0     # 攻击间隔计时器
        
        self.owner_x = 0        # 所属者坐标
        self.owner_y = 0
        
    def upgrade(self):
        """
        升级技能
        每级增加伤害，每2级增加一把武器（最多6把）
        """
        if self.level >= self.max_level:
            # 满级后只增加伤害
            self.dmg = self.base_dmg + self.level * 8
            return True
        
        self.level += 1
        
        # 每2级增加一把刀（1→2→3→4→5→6）
        if self.level % 2 == 0 and self.blade_count < 6:
            self.blade_count += 1
        
        # 每级增加伤害
        self.dmg = self.base_dmg + self.level * 5
        
        return True
        
    def update(self, dt):
        """更新技能状态（旋转）"""
        # 旋转速度随等级增加
        self.angle += (400 + self.level * 20) * dt
        self._hit_timer += dt
            
    def can_hit(self):
        """是否可以造成伤害（攻击间隔）"""
        return self.active and self._hit_timer >= 0.12
        
    def consume_hit(self):
        """消耗一次攻击，重置计时器"""
        self._hit_timer = 0
        
    def get_blades(self):
        """
        获取所有武器的位置和角度信息
        
        Returns:
            list: 每个武器的信息字典，包含：
            - x, y: 武器位置
            - angle: 武器朝向
            - handle_angle: 柄朝向（指向玩家）
        """
        blades = []
        for i in range(self.blade_count):
            # 武器位置（绕圈排列）
            blade_angle = math.radians(self.angle + i * (360 / self.blade_count))
            bx = self.owner_x + math.cos(blade_angle) * self.radius
            by = self.owner_y + math.sin(blade_angle) * self.radius
            
            # 柄朝向（从武器指向玩家）
            handle_angle = math.atan2(self.owner_y - by, self.owner_x - bx)
            
            blades.append({
                'x': bx,
                'y': by,
                'angle': blade_angle + math.pi / 2,  # 刀身垂直于半径
                'handle_angle': handle_angle
            })
        return blades
        
    def draw_blade(self, surf, cam_x, cam_y, blade):
        """
        绘制单个梯形武器
        
        Args:
            surf: 绘制表面
            cam_x, cam_y: 摄像机偏移
            blade: 武器信息字典
        """
        bx = int(blade['x'] - cam_x)
        by = int(blade['y'] - cam_y)
        angle = blade['angle']
        h_angle = blade['handle_angle']
        
        # 梯形尺寸
        blade_len = 25   # 刀刃长度
        blade_width = 8 # 刀刃宽度
        handle_len = 15 # 刀柄长度
        
        # 计算刀刃各顶点
        cos_a = math.cos(angle)
        sin_a = math.sin(angle)
        
        # 刀刃尖端
        tip_x = bx + cos_a * blade_len * 0.6
        tip_y = by + sin_a * blade_len * 0.6
        
        # 刀刃尾部
        tail_x = bx - cos_a * blade_len * 0.4
        tail_y = by - sin_a * blade_len * 0.4
        
        # 刀刃左右边缘
        perp_x = -sin_a
        perp_y = cos_a
        
        p1 = (tip_x + perp_x * blade_width, tip_y + perp_y * blade_width)
        p2 = (tip_x - perp_x * blade_width, tip_y - perp_y * blade_width)
        p3 = (tail_x - perp_x * blade_width * 0.6, tail_y - perp_y * blade_width * 0.6)
        p4 = (tail_x + perp_x * blade_width * 0.6, tail_y + perp_y * blade_width * 0.6)
        
        # 绘制梯形刀刃
        pygame.draw.polygon(surf, (200, 220, 100), [p1, p2, p3, p4])
        
        # 刀柄（柄指向玩家）
        handle_tip_x = tail_x
        handle_tip_y = tail_y
        handle_end_x = handle_tip_x + math.cos(h_angle) * handle_len
        handle_end_y = handle_tip_y + math.sin(h_angle) * handle_len
        
        pygame.draw.line(surf, (139, 90, 43), 
                       (handle_tip_x, handle_tip_y), 
                       (handle_end_x, handle_end_y), 4)
        
        # 刀柄尾部圆点（握把）
        pygame.draw.circle(surf, (139, 90, 43), 
                        (int(handle_end_x), int(handle_end_y)), 4)


# ============================================================
# 引导箭 - 追踪箭矢
# ============================================================

class HomingArrow:
    """
    引导箭技能
    - 自动向最近的敌人发射追踪箭矢
    - 箭矢会持续追踪目标
    - 箭形为传统箭头样式
    """
    
    def __init__(self):
        """初始化引导箭"""
        self.level = 1
        self.max_level = 10
        
        self.base_dmg = 20      # 基础伤害
        self.dmg = self.base_dmg
        self.arrow_speed = 300  # 箭矢速度
        self.interval = 2.0     # 发射间隔
        
        self.auto_timer = 0     # 自动发射计时器
        self.arrows = []       # 当前箭矢列表
        
    def upgrade(self):
        """升级技能：缩短间隔、增加速度、增加伤害"""
        if self.level >= self.max_level:
            self.dmg = self.base_dmg + self.level * 8
            return True
        
        self.level += 1
        
        # 缩短发射间隔（最少0.3秒）
        self.interval = max(0.3, 2.0 - self.level * 0.15)
        
        # 增加箭速
        self.arrow_speed = 300 + self.level * 30
        
        # 增加伤害
        self.dmg = self.base_dmg + self.level * 5
        
        return True
        
    def update(self, dt, owner_x, owner_y, enemies, on_kill=None, particles=None):
        """
        更新引导箭状态
        
        Args:
            dt: 帧时间
            owner_x, owner_y: 发射者位置
            enemies: 敌人列表
            on_kill: 击杀回调函数
            particles: 粒子系统（用于特效）
        """
        self.auto_timer += dt
        
        # 自动发射
        if self.auto_timer >= self.interval and len(enemies) > 0:
            self.auto_timer = 0
            
            # 寻找最近的敌人
            min_dist = 99999
            nearest = None
            for e in enemies:
                if e.dead:
                    continue
                d = dist2((owner_x, owner_y), (e.x, e.y))
                if d < min_dist:
                    min_dist = d
                    nearest = e
            
            if nearest:
                self.arrows.append({
                    'x': owner_x,
                    'y': owner_y,
                    'target': nearest,
                    'dmg': self.dmg,
                    'angle': 0  # 箭矢朝向
                })
                
        # 更新箭矢
        for arrow in self.arrows[:]:
            target = arrow['target']
            
            # 目标丢失时寻找新目标
            if target is None or target.dead:
                min_dist = 99999
                nearest = None
                for e in enemies:
                    if e.dead:
                        continue
                    d = dist2((arrow['x'], arrow['y']), (e.x, e.y))
                    if d < min_dist:
                        min_dist = d
                        nearest = e
                if nearest:
                    arrow['target'] = nearest
                else:
                    self.arrows.remove(arrow)
                    continue
                    
            # 追踪目标
            tx, ty = target.x, target.y
            dx = tx - arrow['x']
            dy = ty - arrow['y']
            d = math.sqrt(dx * dx + dy * dy)
            
            if d > 0:
                arrow['x'] += (dx / d) * self.arrow_speed * dt
                arrow['y'] += (dy / d) * self.arrow_speed * dt
                arrow['angle'] = math.atan2(dy, dx)  # 保存角度
                
            # 碰撞检测
            if d < target.radius + 8:
                killed = target.take_damage(arrow['dmg'])
                if particles:
                    particles.emit(arrow['x'], arrow['y'], 8, (255, 220, 100), 5, 0.3)
                if killed and on_kill:
                    on_kill(target)
                self.arrows.remove(arrow)
                
    def draw(self, surf, cam_x, cam_y):
        """
        绘制引导箭
        
        Args:
            surf: 绘制表面
            cam_x, cam_y: 摄像机偏移
        """
        for arrow in self.arrows:
            sx = int(arrow['x'] - cam_x)
            sy = int(arrow['y'] - cam_y)
            angle = arrow.get('angle', 0)
            
            # 计算箭矢各部分位置
            cos_a = math.cos(angle)
            sin_a = math.sin(angle)
            
            # 箭头
            tip_x = sx + cos_a * 15
            tip_y = sy + sin_a * 15
            
            # 箭尾
            tail_x = sx - cos_a * 10
            tail_y = sy - sin_a * 10
            
            # 左右翼
            perp_x = -sin_a
            perp_y = cos_a
            wing1 = (sx + perp_x * 5, sy + perp_y * 5)
            wing2 = (sx - perp_x * 5, sy - perp_y * 5)

            # 绘制箭头（三角形）
            pygame.draw.polygon(surf, (255, 220, 100), 
                            [(tip_x, tip_y), wing1, wing2])
            
            # 绘制箭杆
            pygame.draw.line(surf, (180, 140, 60), 
                           (int(tail_x), int(tail_y)), 
                           (int(tip_x), int(tip_y)), 3)


# ============================================================
# 反弹箭 - 可弹跳箭矢
# ============================================================

class ReflectArrow:
    """
    反弹箭技能
    - 向敌人发射可弹跳的箭矢
    - 击中敌人后自动弹向下一个敌人
    - 每次反弹伤害递减
    """
    
    def __init__(self):
        """初始化反弹箭"""
        self.level = 1
        self.max_level = 10
        
        self.base_dmg = 15      # 基础伤害
        self.dmg = self.base_dmg
        self.arrow_speed = 350  # 箭矢速度
        self.interval = 3.0     # 发射间隔
        self.max_bounces = 1   # 初始反弹次数=技能等级
        
        self.auto_timer = 0
        self.arrows = []
        
    def upgrade(self):
        """升级技能：缩短间隔、增加反弹次数、增加伤害"""
        if self.level >= self.max_level:
            self.dmg = self.base_dmg + self.level * 6
            return True
        
        self.level += 1
        
        # 缩短发射间隔
        self.interval = max(0.5, 3.0 - self.level * 0.25)
        
        # 反弹次数 = 技能等级
        self.max_bounces = self.level
        
        # 增加伤害
        self.dmg = self.base_dmg + self.level * 5
        
        return True
        
    def update(self, dt, owner_x, owner_y, enemies, on_kill=None, particles=None):
        """
        更新反弹箭状态
        
        Args:
            同上
        """
        self.auto_timer += dt
        
        # 自动发射
        if self.auto_timer >= self.interval and len(enemies) > 0:
            self.auto_timer = 0
            
            # 寻找最近敌人
            min_dist = 99999
            nearest = None
            for e in enemies:
                if e.dead:
                    continue
                d = dist2((owner_x, owner_y), (e.x, e.y))
                if d < min_dist:
                    min_dist = d
                    nearest = e
            
            if nearest:
                self.arrows.append({
                    'x': owner_x,
                    'y': owner_y,
                    'vx': 0,           # 速度分量
                    'vy': 0,
                    'target': nearest,
                    'bounces': self.max_bounces,  # 剩余反弹次数
                    'dmg': self.dmg,
                    'angle': 0
                })
                
        for arrow in self.arrows[:]:
            target = arrow['target']
            
            # 目标丢失时找新目标
            if target is None or target.dead:
                min_dist = 99999
                nearest = None
                for e in enemies:
                    if e.dead:
                        continue
                    d = dist2((arrow['x'], arrow['y']), (e.x, e.y))
                    if d < min_dist:
                        min_dist = d
                        nearest = e
                if nearest:
                    arrow['target'] = nearest
                    # 重新计算速度方向
                    dx = nearest.x - arrow['x']
                    dy = nearest.y - arrow['y']
                    d = math.sqrt(dx * dx + dy * dy)
                    if d > 0:
                        arrow['vx'] = (dx / d) * self.arrow_speed
                        arrow['vy'] = (dy / d) * self.arrow_speed
                        arrow['angle'] = math.atan2(dy, dx)
                else:
                    self.arrows.remove(arrow)
                    continue
            
            # 初始化速度
            if arrow['vx'] == 0 and arrow['vy'] == 0:
                dx = target.x - arrow['x']
                dy = target.y - arrow['y']
                d = math.sqrt(dx * dx + dy * dy)
                if d > 0:
                    arrow['vx'] = (dx / d) * self.arrow_speed
                    arrow['vy'] = (dy / d) * self.arrow_speed
                    arrow['angle'] = math.atan2(dy, dx)
            
            # 移动
            arrow['x'] += arrow['vx'] * dt
            arrow['y'] += arrow['vy'] * dt
            
            # 碰撞检测
            if target and not target.dead:
                d = dist2((arrow['x'], arrow['y']), (target.x, target.y))
                if d < (target.radius + 6) ** 2:
                    # 命中！处理反弹
                    bounces = arrow['bounces'] - 1
                    
                    # 伤害衰减公式
                    # 等级5为例：每次反弹减少 level/3 的伤害
                    dmg_reduction = 1.0 - (self.level / 3) * (self.max_bounces - bounces)
                    actual_dmg = arrow['dmg'] * max(0.1, dmg_reduction)
                    
                    killed = target.take_damage(actual_dmg)
                    if particles:
                        particles.emit(arrow['x'], arrow['y'], 10, (100, 200, 255), 5, 0.3)
                    if killed and on_kill:
                        on_kill(target)
                    
                    if bounces <= 0:
                        # 反弹次数用尽
                        self.arrows.remove(arrow)
                    else:
                        # 寻找下一个目标
                        arrow['bounces'] = bounces
                        next_target = None
                        min_dist = 99999
                        for e in enemies:
                            if e.dead or e == target:
                                continue
                            d = dist2((arrow['x'], arrow['y']), (e.x, e.y))
                            if d < min_dist:
                                min_dist = d
                                next_target = e
                        
                        if next_target:
                            arrow['target'] = next_target
                            dx = next_target.x - arrow['x']
                            dy = next_target.y - arrow['y']
                            d = math.sqrt(dx * dx + dy * dy)
                            if d > 0:
                                arrow['vx'] = (dx / d) * self.arrow_speed
                                arrow['vy'] = (dy / d) * self.arrow_speed
                                arrow['angle'] = math.atan2(dy, dx)
                        else:
                            self.arrows.remove(arrow)
                
    def draw(self, surf, cam_x, cam_y):
        """绘制反弹箭（蓝色）"""
        for arrow in self.arrows:
            sx = int(arrow['x'] - cam_x)
            sy = int(arrow['y'] - cam_y)
            angle = arrow.get('angle', 0)
            
            cos_a = math.cos(angle)
            sin_a = math.sin(angle)
            
            # 箭头
            tip_x = sx + cos_a * 15
            tip_y = sy + sin_a * 15
            tail_x = sx - cos_a * 10
            tail_y = sy - sin_a * 10
            
            perp_x = -sin_a
            perp_y = cos_a
            wing1 = (int(sx + perp_x * 6), int(sy + perp_y * 6))
            wing2 = (int(sx - perp_x * 6), int(sy - perp_y * 6))
            
            # 蓝色箭头
            pygame.draw.polygon(surf, (100, 200, 255), 
                            [(int(tip_x), int(tip_y)), wing1, wing2])
            pygame.draw.line(surf, (60, 140, 200), 
                           (int(tail_x), int(tail_y)), 
                           (int(tip_x), int(tip_y)), 3)
            
            # 显示剩余反弹次数
            if arrow['bounces'] > 0:
                bounce_tx = FONT_SMALL.render(str(arrow['bounces']), 
                                           True, (255, 255, 100))
                surf.blit(bounce_tx, (sx + 10, sy - 10))


# ============================================================
# 技能树 - 被动属性加成
# ============================================================

class SkillTree:
    """
    技能树系统
    提供被动属性加成，使用技能点解锁
    """
    
    def __init__(self):
        """初始化技能树"""
        # 定义所有可学习的技能
        self.skills = {
            # 攻击分支
            'crt': SkillNode('暴击', 'c', 'crit', 0.08, (255, 100, 100)),
            'burn': SkillNode('灼烧', 'z', 'burn_dmg', 3, (255, 150, 50)),
            'pierce': SkillNode('穿透', 'p', 'pierce', 0.1, (200, 200, 255)),

            # 防御分支
            'hp': SkillNode('生命', 'd', 'max_hp', 20, (255, 80, 80)),
            'armor': SkillNode('护甲', 'e', 'armor', 3, (180, 180, 180)),
            'hpre': SkillNode('回复', 'h', 'hp_regen', 0.5, (100, 255, 100)),

            # 辅助分支
            'spd': SkillNode('速度', 's', 'spd', 8, (100, 200, 100)),
            'mpre': SkillNode('回蓝', 'r', 'mp_regen', 1, (100, 150, 255)),
            'xpg': SkillNode('经验', 'x', 'xp_mult', 0.1, (255, 200, 50)),
        }
        
        # 设置依赖关系
        self.skills['burn'].requires = ['crt']
        self.skills['pierce'].requires = ['crt']
        self.skills['armor'].requires = ['hp']
        self.skills['hpre'].requires = ['hp']
        self.skills['mpre'].requires = ['spd']
        self.skills['xpg'].requires = ['spd']

    def unlock(self, skill_id):
        """
        解锁技能
        
        Args:
            skill_id: 技能ID
            
        Returns:
            bool: 是否解锁成功
        """
        s = self.skills.get(skill_id)
        if not s or s.unlocked:
            return False
        
        # 检查依赖
        for req in s.requires:
            if not self.skills[req].unlocked:
                return False
        
        s.unlocked = True
        return True

    def draw(self, surf, owned_skills):
        """
        绘制技能树界面
        
        Args:
            surf: 绘制表面
            owned_skills: 已拥有技能列表（用于显示）
        """
        # 半透明背景
        overlay = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 200))
        surf.blit(overlay, (0, 0))

        # 标题
        title = FONT.render("Skill Tree (T)", True, (255, 255, 255))
        surf.blit(title, (SCREEN_W // 2 - title.get_width() // 2, 30))

        # 技能节点位置
        positions = {
            'crt': (300, 200), 'burn': (200, 300), 'pierce': (400, 300),
            'hp': (600, 200), 'armor': (500, 300), 'hpre': (700, 300),
            'spd': (900, 200), 'mpre': (800, 300), 'xpg': (1000, 300),
        }

        # 绘制连线
        for sid, s in self.skills.items():
            if s.unlocked:
                x1, y1 = positions[sid]
                for req in s.requires:
                    x2, y2 = positions[req]
                    pygame.draw.line(surf, (100, 150, 100), 
                                  (x1, y1), (x2, y2), 2)

        # 绘制节点
        for sid, s in self.skills.items():
            x, y = positions[sid]
            color = s.color if s.unlocked else (60, 60, 60)
            pygame.draw.circle(surf, color, (x, y), 25)
            pygame.draw.circle(surf, (150, 150, 150) if s.unlocked else (40, 40, 40), 
                            (x, y), 25, 2)

            # 名称
            name_tx = FONT_SMALL.render(s.name, 
                                      True, 
                                      (255, 255, 255) if s.unlocked else (100, 100, 100))
            surf.blit(name_tx, (x - name_tx.get_width() // 2, y - 8))

            # 快捷键
            key_tx = FONT_SMALL.render(f"[{s.key}]", 
                                      True, 
                                      (255, 200, 100) if s.unlocked else (80, 80, 80))
            surf.blit(key_tx, (x - key_tx.get_width() // 2, y + 30))


class SkillNode:
    """
    技能节点
    代表技能树中的一个可解锁技能
    """
    
    def __init__(self, name, key, stat, val, color):
        """
        初始化技能节点
        
        Args:
            name: 显示名称
            key: 快捷键
            stat: 属性名称（用于 apply_stat）
            val: 属性值
            color: 节点颜色
        """
        self.name = name
        self.key = key
        self.stat = stat
        self.val = val
        self.color = color
        self.unlocked = False
        self.requires = []  # 前置技能列表
