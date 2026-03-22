# -*- coding: utf-8 -*-
"""
map.py - 地图和障碍物系统
实现游戏地图生成、障碍物、敌人生成、掉落物等功能
"""

import random
import math
import pygame
from config import MAP_W, MAP_H, C_GRASS, C_BG, ENEMY_TYPES, dist2
from enemy import Enemy
from items import Drop, ItemKind


# ============================================================
# 障碍物类
# ============================================================

class Obstacle:
    """
    地图障碍物
    可以阻挡玩家和敌人的移动
    """
    
    def __init__(self, x, y, w, h, kind='wall'):
        """
        初始化障碍物
        
        Args:
            x, y: 左上角位置
            w, h: 宽度和高度
            kind: 类型 ('wall', 'box', 'pillar')
        """
        self.x = x
        self.y = y
        self.w = w
        self.h = h
        self.kind = kind
        
        # 不同类型对应不同颜色
        self.color = {
            'wall': (80, 60, 50),     # 砖墙 - 棕色
            'box': (120, 90, 60),      # 木箱 - 浅棕色
            'pillar': (60, 60, 80),    # 石柱 - 灰蓝色
        }.get(kind, (80, 80, 80))

    def collides_with(self, x, y, radius):
        """
        检测是否与圆形碰撞
        
        Args:
            x, y: 圆形中心位置
            radius: 圆形半径
            
        Returns:
            bool: 是否碰撞
        """
        # 找矩形上最近的点
        closest_x = max(self.x, min(x, self.x + self.w))
        closest_y = max(self.y, min(y, self.y + self.h))
        dx = x - closest_x
        dy = y - closest_y
        return (dx * dx + dy * dy) < (radius * radius)

    def resolve_collision(self, x, y, radius):
        """
        解决碰撞，返回修正后的位置
        
        Args:
            x, y: 当前位置
            radius: 碰撞半径
            
        Returns:
            (x, y): 修正后的位置
        """
        if not self.collides_with(x, y, radius):
            return x, y

        # 计算中心点
        cx = self.x + self.w / 2
        cy = self.y + self.h / 2

        dx = x - cx
        dy = y - cy

        # 计算重叠量
        overlap_x = (self.w / 2 + radius) - abs(dx)
        overlap_y = (self.h / 2 + radius) - abs(dy)

        # 推开到重叠最小的方向
        if overlap_x < overlap_y:
            x += overlap_x * (1 if dx > 0 else -1)
        else:
            y += overlap_y * (1 if dy > 0 else -1)

        return x, y

    def draw(self, surf, cam_x, cam_y):
        """
        绘制障碍物
        
        Args:
            surf: 绘制表面
            cam_x, cam_y: 摄像机偏移
        """
        sx = int(self.x - cam_x)
        sy = int(self.y - cam_y)

        if self.kind == 'wall':
            # 砖墙 - 带砖缝纹理
            pygame.draw.rect(surf, self.color, (sx, sy, self.w, self.h))
            pygame.draw.rect(surf, (60, 45, 35), (sx, sy, self.w, self.h), 2)
            # 横缝
            for i in range(1, self.w // 30):
                pygame.draw.line(surf, (60, 45, 35), 
                             (sx + i * 30, sy), 
                             (sx + i * 30, sy + self.h), 1)
            # 竖缝（交错）
            for i in range(1, self.h // 15):
                offset = 15 if (i % 2) else 0
                pygame.draw.line(surf, (60, 45, 35), 
                             (sx + offset, sy + i * 15), 
                             (sx + self.w, sy + i * 15), 1)

        elif self.kind == 'box':
            # 木箱 - 木板纹理
            pygame.draw.rect(surf, self.color, (sx, sy, self.w, self.h))
            pygame.draw.rect(surf, (90, 65, 40), (sx, sy, self.w, self.h), 2)
            # 上下边缘线
            pygame.draw.line(surf, (90, 65, 40), 
                         (sx + 5, sy + 5), 
                         (sx + self.w - 5, sy + 5), 1)
            pygame.draw.line(surf, (90, 65, 40), 
                         (sx + 5, sy + self.h - 5), 
                         (sx + self.w - 5, sy + self.h - 5), 1)

        elif self.kind == 'pillar':
            # 石柱 - 圆形
            cx, cy = sx + self.w // 2, sy + self.h // 2
            r = self.w // 2
            pygame.draw.circle(surf, self.color, (cx, cy), r)
            pygame.draw.circle(surf, (40, 40, 60), (cx, cy), r, 2)


# ============================================================
# 游戏地图类
# ============================================================

class GameMap:
    """
    游戏地图
    管理地图上的所有元素：障碍物、敌人、掉落物等
    """
    
    def __init__(self, map_idx, cfg):
        """
        初始化地图
        
        Args:
            map_idx: 地图索引（关卡号）
            cfg: 游戏配置
        """
        self.idx = map_idx
        self.cfg = cfg
        self.w = MAP_W
        self.h = MAP_H

        # 地图元素
        self.trees = []       # 树木（装饰）
        self.rocks = []       # 石头（装饰）
        self.obstacles = []    # 障碍物
        self.enemies = []     # 敌人
        self.drops = []       # 掉落物

        self._generate()

    def _generate(self):
        """生成地图内容"""
        random.seed(self.idx * 12345)

        # 生成树木
        for _ in range(30):
            x = random.randint(100, self.w - 100)
            y = random.randint(100, self.h - 100)
            size = random.randint(25, 45)
            self.trees.append((x, y, size))

        # 生成石头
        for _ in range(25):
            x = random.randint(100, self.w - 100)
            y = random.randint(100, self.h - 100)
            size = random.randint(15, 30)
            self.rocks.append((x, y, size))

        # 生成障碍物
        obstacle_count = 8 + self.idx * 3
        for _ in range(obstacle_count):
            x = random.randint(150, self.w - 250)
            y = random.randint(150, self.h - 250)
            kind = random.choice(['wall', 'wall', 'box', 'pillar'])
            
            if kind == 'wall':
                w = random.randint(60, 120)
                h = random.randint(40, 80)
            elif kind == 'box':
                s = random.randint(35, 55)
                w, h = s, s
            else:  # pillar
                w = h = random.randint(40, 60)
            
            self.obstacles.append(Obstacle(x, y, w, h, kind))

        # 中心区域留空（玩家出生点附近）
        center_x, center_y = self.w // 2, self.h // 2
        self.obstacles = [o for o in self.obstacles
                         if dist2((o.x + o.w // 2, o.y + o.h // 2), 
                                (center_x, center_y)) > 150 ** 2]

        # 生成敌人
        enemy_count = 12 + self.idx * 8
        for _ in range(enemy_count):
            x = random.randint(100, self.w - 100)
            y = random.randint(100, self.h - 100)

            # 避免在障碍物内生成
            valid = True
            for o in self.obstacles:
                if o.collides_with(x, y, 20):
                    valid = False
                    break
            if not valid:
                continue

            # 随机敌人类型
            r = random.random()
            if r < 0.05 and self.idx >= 3:
                etype = 'elite'
            elif r < 0.15:
                etype = 'tank'
            elif r < 0.35:
                etype = 'fast'
            else:
                etype = 'normal'

            self.enemies.append(Enemy(x, y, etype, self.idx))

        # Boss（每5关一个）
        if self.idx > 0 and self.idx % 5 == 0:
            boss = Enemy(center_x, center_y, 'elite', self.idx * 2)
            boss.max_hp *= 5
            boss.hp = boss.max_hp
            boss.atk *= 2
            boss.radius = 40
            boss.xp_reward *= 10
            self.enemies.append(boss)

    def update(self, dt, player, particles):
        """
        更新地图
        
        Args:
            dt: 帧时间
            player: 玩家对象
            particles: 粒子系统
            
        Returns:
            int or None: 下一关卡号，或None
        """
        # 更新敌人
        for e in self.enemies:
            if e.dead:
                continue
            e.update(dt, player.x, player.y)

            # 敌人碰撞障碍物
            for o in self.obstacles:
                if o.collides_with(e.x, e.y, e.radius):
                    e.x, e.y = o.resolve_collision(e.x, e.y, e.radius)

            # 敌人攻击玩家
            d2 = (e.x - player.x) ** 2 + (e.y - player.y) ** 2
            if d2 < (e.radius + player.radius) ** 2:
                player.take_damage(e.atk * dt * 0.5)

        # 处理敌人死亡
        for e in self.enemies:
            if e.dead and not getattr(e, '_dropped', False):
                e._dropped = True
                self._spawn_drop(e.x, e.y, e.xp_reward)
                particles.emit(e.x, e.y, 15, e.color, 8, 0.5)

        self.enemies = [e for e in self.enemies if not e.dead]

        # 更新掉落物
        for d in self.drops:
            d.update(dt)

        # 通关检测
        if len(self.enemies) == 0:
            return self.idx + 1
        return None

    def _spawn_drop(self, x, y, xp_val):
        """
        生成掉落物
        
        Args:
            x, y: 掉落位置
            xp_val: 经验值（用于决定掉落概率）
        """
        r = random.random()
        if r < 0.2:
            kind = ItemKind.HP_MED
        elif r < 0.3:
            kind = ItemKind.MP_MED
        elif r < 0.35:
            kind = ItemKind.WPN_SHARD
        elif r < 0.4:
            kind = ItemKind.ARMOR_SHARD
        else:
            return  # 40%概率不掉落任何东西
        self.drops.append(Drop(x, y, kind))

    def resolve_player_collision(self, x, y, radius):
        """
        解决玩家与所有障碍物的碰撞
        
        Args:
            x, y: 玩家位置
            radius: 玩家半径
            
        Returns:
            (x, y): 修正后的位置
        """
        for o in self.obstacles:
            x, y = o.resolve_collision(x, y, radius)
        return x, y

    def draw(self, surf, cam_x, cam_y):
        """
        绘制地图
        
        Args:
            surf: 绘制表面
            cam_x, cam_y: 摄像机偏移
        """
        # 背景
        surf.fill(C_BG)

        # 网格
        grid_size = 50
        for gx in range(0, self.w, grid_size):
            sx = gx - cam_x
            if 0 <= sx < 1280:
                pygame.draw.line(surf, C_GRASS, (sx, 0), (sx, 720), 1)
        for gy in range(0, self.h, grid_size):
            sy = gy - cam_y
            if 0 <= sy < 720:
                pygame.draw.line(surf, C_GRASS, (0, sy), (1280, sy), 1)

        # 障碍物
        for o in self.obstacles:
            o.draw(surf, cam_x, cam_y)

        # 树木
        for tx, ty, size in self.trees:
            sx, sy = tx - cam_x, ty - cam_y
            if -size < sx < 1280 + size and -size < sy < 720 + size:
                pygame.draw.circle(surf, (30, 80, 30), (int(sx), int(sy)), size)
                pygame.draw.circle(surf, (40, 100, 40), (int(sx), int(sy)), size - 5)

        # 石头
        for rx, ry, size in self.rocks:
            sx, sy = rx - cam_x, ry - cam_y
            if -size < sx < 1280 + size and -size < sy < 720 + size:
                pygame.draw.circle(surf, (60, 60, 70), (int(sx), int(sy)), size)

        # 掉落物
        for d in self.drops:
            d.draw(surf, cam_x, cam_y)

        # 敌人
        for e in self.enemies:
            e.draw(surf, cam_x, cam_y)
