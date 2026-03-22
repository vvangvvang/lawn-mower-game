# -*- coding: utf-8 -*-
"""
particles.py - 粒子效果系统
实现各种视觉特效：爆炸、闪光、轨迹等
"""

import pygame
import random
import math


class Particle:
    """
    单个粒子类
    具有位置、速度、生命周期的粒子
    """
    
    def __init__(self, x, y, color, size, life, vx=0, vy=0):
        """
        初始化粒子
        
        Args:
            x, y: 初始位置
            color: 颜色
            size: 初始大小
            life: 生命周期（秒）
            vx, vy: 初始速度
        """
        self.x = x
        self.y = y
        self.color = color
        self.size = size
        self.life = life
        self.max_life = life
        # 添加随机扰动
        self.vx = vx + random.uniform(-30, 30)
        self.vy = vy + random.uniform(-30, 30)

    def update(self, dt):
        """更新粒子状态"""
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.life -= dt
        # 粒子逐渐变小
        self.size = max(1, self.size * 0.95)

    def draw(self, surf, cam_x, cam_y):
        """绘制粒子"""
        if self.life <= 0:
            return
        
        # 计算屏幕坐标
        sx = int(self.x - cam_x)
        sy = int(self.y - cam_y)
        
        # 计算透明度（随生命周期递减）
        alpha = int(255 * (self.life / self.max_life))
        
        # 如果颜色带透明度则使用，否则添加透明度
        if len(self.color) == 3:
            color = (*self.color[:3], alpha)
        else:
            color = self.color
        
        # 创建透明表面绘制粒子
        p_surf = pygame.Surface((self.size * 2, self.size * 2), pygame.SRCALPHA)
        pygame.draw.circle(p_surf, color, (self.size, self.size), self.size)
        surf.blit(p_surf, (sx - self.size, sy - self.size))


class ParticleSystem:
    """
    粒子系统管理器
    负责创建、更新、绘制大量粒子
    """
    
    def __init__(self):
        """初始化粒子系统"""
        self.particles = []

    def emit(self, x, y, count, color, size, life, spread=1):
        """
        在指定位置发射粒子（爆炸效果）
        
        Args:
            x, y: 发射位置
            count: 粒子数量
            color: 颜色
            size: 粒子大小
            life: 生命周期
            spread: 扩散系数（越大扩散越广）
        """
        for _ in range(count):
            angle = random.uniform(0, math.pi * 2)  # 随机方向
            speed = random.uniform(20, 80) * spread
            vx = math.cos(angle) * speed
            vy = math.sin(angle) * speed
            self.particles.append(Particle(x, y, color, size, life, vx, vy))

    def emit_direction(self, x, y, dx, dy, count, color, size, life):
        """
        向指定方向发射粒子（用于技能特效）
        
        Args:
            x, y: 发射位置
            dx, dy: 方向向量
            count: 粒子数量
            color, size, life: 同上
        """
        for _ in range(count):
            spread = random.uniform(-0.5, 0.5)  # 方向扰动
            speed = random.uniform(50, 150)
            vx = dx * speed + spread * speed
            vy = dy * speed + spread * speed
            self.particles.append(Particle(x, y, color, size, life, vx, vy))

    def update(self, dt):
        """更新所有粒子，移除已死亡的粒子"""
        for p in self.particles[:]:
            p.update(dt)
            if p.life <= 0:
                self.particles.remove(p)

    def draw(self, surf, cam_x, cam_y):
        """绘制所有粒子"""
        for p in self.particles:
            p.draw(surf, cam_x, cam_y)
