# -*- coding: utf-8 -*-
"""
enemy.py - 敌人系统
实现各种多边形敌人，包含移动、AI、碰撞和绘制
"""

import random
import math
import pygame
from config import dist2, ENEMY_TYPES


# 全局敌人ID计数器（用于唯一标识每个敌人）
_enemy_id = 0


def next_enemy_id():
    """获取下一个敌人ID"""
    global _enemy_id
    _enemy_id += 1
    return _enemy_id


def generate_polygon_points(cx, cy, radius, sides, rotation=0):
    """
    生成正多边形顶点
    
    Args:
        cx, cy: 中心点坐标
        radius: 外接圆半径
        sides: 边数
        rotation: 初始旋转角度
        
    Returns:
        [(x, y), ...] 顶点列表
    """
    points = []
    for i in range(sides):
        # 每个顶点的角度
        angle = rotation + i * (2 * math.pi / sides)
        x = cx + radius * math.cos(angle)
        y = cy + radius * math.sin(angle)
        points.append((x, y))
    return points


class Enemy:
    """
    敌人基类
    具有多边形外形、旋转动画、追踪玩家等行为
    """
    
    def __init__(self, x, y, enemy_type='normal', level=1):
        """
        初始化敌人
        
        Args:
            x, y: 生成位置
            enemy_type: 敌人类型 ('normal', 'fast', 'tank', 'elite')
            level: 当前关卡等级（影响属性缩放）
        """
        self.id = next_enemy_id()
        self.x = x
        self.y = y
        self.type = enemy_type

        # 从配置加载属性，并根据等级缩放
        cfg = ENEMY_TYPES[enemy_type]
        self.max_hp = cfg['hp'] * (1 + level * 0.2)  # 血量缩放
        self.hp = self.max_hp
        self.atk = cfg['atk'] * (1 + level * 0.1)    # 攻击缩放
        self.spd = cfg['spd']
        self.radius = cfg['radius']
        self.xp_reward = int(cfg['xp'] * (1 + level * 0.15))  # 经验缩放
        self.color = cfg['color']

        # 多边形属性 - 敌人外观
        self.sides = cfg.get('sides', 5)  # 边数
        self.rotation = random.uniform(0, math.pi * 2)  # 初始随机旋转
        self.rotation_speed = random.uniform(-2, 2)  # 旋转速度

        self.vx = 0  # 速度向量
        self.vy = 0
        self.dead = False
        self.hit_flash = 0  # 受击闪烁计时

        # 状态效果
        self.burning = 0   # 燃烧效果
        self.slowed = 0   # 减速效果
        self.stunned = 0  # 眩晕效果

    def update(self, dt, player_x, player_y):
        """
        更新敌人状态
        
        Args:
            dt: 帧时间
            player_x, player_y: 玩家位置（用于追踪）
        """
        if self.dead:
            return

        # 更新状态效果计时
        if self.burning > 0:
            self.burning -= dt
        if self.slowed > 0:
            self.slowed -= dt
        if self.stunned > 0:
            self.stunned -= dt
            return  # 眩晕时不能移动

        # 计算朝向玩家的方向
        dx = player_x - self.x
        dy = player_y - self.y
        d = math.sqrt(dx * dx + dy * dy)

        if d > 0:
            # 根据状态效果调整速度
            speed = self.spd
            if self.slowed > 0:
                speed *= 0.5  # 减速50%
            
            # 设置速度向量
            self.vx = (dx / d) * speed
            self.vy = (dy / d) * speed

        # 应用速度
        self.x += self.vx * dt
        self.y += self.vy * dt

        # 持续旋转
        self.rotation += self.rotation_speed * dt

        # 受击闪烁恢复
        if self.hit_flash > 0:
            self.hit_flash -= dt

    def take_damage(self, dmg, attacker=None):
        """
        受到伤害
        
        Args:
            dmg: 伤害值
            attacker: 攻击者（可选）
            
        Returns:
            bool: 是否死亡
        """
        self.hp -= dmg
        self.hit_flash = 0.15  # 触发受击闪烁

        if self.hp <= 0:
            self.dead = True
            return True
        return False

    def draw(self, surf, cam_x, cam_y):
        """
        绘制敌人
        
        Args:
            surf: 绘制表面
            cam_x, cam_y: 摄像机偏移
        """
        if self.dead:
            return

        # 计算屏幕坐标
        sx = int(self.x - cam_x)
        sy = int(self.y - cam_y)

        # 受击时变白
        color = (255, 255, 255) if self.hit_flash > 0 else self.color

        # 燃烧效果（发光）
        if self.burning > 0:
            glow = pygame.Surface((self.radius * 4, self.radius * 4), pygame.SRCALPHA)
            pygame.draw.circle(glow, (255, 100, 50, 100), 
                            (self.radius * 2, self.radius * 2), 
                            self.radius * 2)
            surf.blit(glow, (sx - self.radius * 2, sy - self.radius * 2))

        # 绘制多边形
        points = generate_polygon_points(sx, sy, self.radius, self.sides, self.rotation)
        pygame.draw.polygon(surf, color, points)
        pygame.draw.polygon(surf, (40, 40, 40), points, 2)  # 描边

        # 血条（仅在受伤时显示）
        if self.hp < self.max_hp:
            bar_w = self.radius * 2
            bar_h = 4
            bar_x = sx - self.radius
            bar_y = sy - self.radius - 12

            hp_ratio = max(0, self.hp / self.max_hp)
            pygame.draw.rect(surf, (30, 30, 30), (bar_x, bar_y, bar_w, bar_h))
            pygame.draw.rect(surf, (200, 50, 50), 
                           (bar_x, bar_y, int(bar_w * hp_ratio), bar_h))
