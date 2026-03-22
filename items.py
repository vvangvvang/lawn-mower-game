# -*- coding: utf-8 -*-
"""
items.py - 物品和背包系统
定义游戏中的掉落物品、物品叠加、背包管理等功能
"""

from enum import Enum  # 枚举类型
import pygame
import math
from config import FONT, FONT_SMALL, SCREEN_W, SCREEN_H


class ItemKind(Enum):
    """
    物品类型枚举
    定义游戏中所有可掉落/使用的物品类型
    """
    HP_MED = 1      # 小血瓶 - 恢复30 HP
    HP_BIG = 2      # 大血瓶 - 恢复80 HP
    MP_MED = 3      # 小蓝瓶 - 恢复30 MP
    MP_BIG = 4      # 大蓝瓶 - 恢复80 MP
    WPN_SHARD = 5   # 武器碎片 - 永久+8攻击力
    ARMOR_SHARD = 6 # 护甲碎片 - 永久+3护甲


class Item:
    """
    物品类
    存储物品的基本信息
    """
    
    def __init__(self, kind, name, color):
        """
        初始化物品
        
        Args:
            kind: ItemKind枚举值
            name: 显示名称
            color: 物品颜色
        """
        self.kind = kind
        self.name = name
        self.color = color
        self.max_stack = 99  # 最大叠加数量


# 预定义的物品实例
ITEMS = {
    ItemKind.HP_MED: Item(ItemKind.HP_MED, "小血瓶", (255, 100, 100)),
    ItemKind.HP_BIG: Item(ItemKind.HP_BIG, "大血瓶", (255, 50, 50)),
    ItemKind.MP_MED: Item(ItemKind.MP_MED, "小蓝瓶", (100, 150, 255)),
    ItemKind.MP_BIG: Item(ItemKind.MP_BIG, "大蓝瓶", (50, 100, 255)),
    ItemKind.WPN_SHARD: Item(ItemKind.WPN_SHARD, "武器碎片", (255, 200, 100)),
    ItemKind.ARMOR_SHARD: Item(ItemKind.ARMOR_SHARD, "护甲碎片", (180, 180, 200)),
}


class Drop:
    """
    地面掉落物
    死亡敌人掉落的物品，可被玩家拾取
    """
    
    def __init__(self, x, y, kind):
        """
        初始化掉落物
        
        Args:
            x, y: 掉落位置
            kind: 物品类型
        """
        self.x = x
        self.y = y
        self.kind = kind
        self.item = ITEMS[kind]  # 获取物品实例
        self.radius = 12  # 显示半径
        self.alive = True  # 是否存在
        self.bob = 0  # 上下浮动动画

    def update(self, dt):
        """更新掉落物动画"""
        self.bob += dt * 3  # 上下浮动

    def draw(self, surf, cam_x, cam_y):
        """绘制掉落物"""
        if not self.alive:
            return
        
        # 计算屏幕坐标（添加浮动效果）
        sx = int(self.x - cam_x)
        sy = int(self.y - cam_y + math.sin(self.bob) * 3)

        # 发光效果
        glow = pygame.Surface((40, 40), pygame.SRCALPHA)
        pygame.draw.circle(glow, (*self.item.color, 50), (20, 20), 18)
        surf.blit(glow, (sx - 20, sy - 20))

        # 物品本体（圆形）
        pygame.draw.circle(surf, self.item.color, (sx, sy), self.radius)
        pygame.draw.circle(surf, (255, 255, 255), (sx, sy), self.radius, 1)


class Inventory:
    """
    背包系统
    支持物品叠加存放
    """
    
    def __init__(self, size=10):
        """
        初始化背包
        
        Args:
            size: 格子数量
        """
        self.size = size
        # 每个格子存储 (Item实例, 数量)
        self.slots = [(None, 0)] * size

    def add(self, kind):
        """
        添加物品到背包（自动叠加）
        
        Args:
            kind: 物品类型
            
        Returns:
            bool: 是否成功添加
        """
        item = ITEMS[kind]
        
        # 先找相同物品叠加
        for i in range(self.size):
            slot_item, count = self.slots[i]
            if slot_item and slot_item.kind == kind and count < item.max_stack:
                self.slots[i] = (slot_item, count + 1)
                return True
        
        # 再找空位
        for i in range(self.size):
            slot_item, count = self.slots[i]
            if slot_item is None or count == 0:
                self.slots[i] = (item, 1)
                return True
        
        return False  # 背包满了

    def use(self, idx):
        """
        使用物品
        
        Args:
            idx: 格子索引
            
        Returns:
            bool: 是否成功使用
        """
        if 0 <= idx < self.size:
            slot_item, count = self.slots[idx]
            if slot_item and count > 0:
                self.slots[idx] = (slot_item, count - 1)
                # 数量为0时清空格子
                if self.slots[idx][1] <= 0:
                    self.slots[idx] = (None, 0)
                return True
        return False

    def get_item(self, idx):
        """
        获取格子中的物品
        
        Args:
            idx: 格子索引
            
        Returns:
            (Item, count): 物品和数量
        """
        if 0 <= idx < self.size:
            return self.slots[idx]
        return (None, 0)

    def draw(self, surf, player):
        """
        绘制背包界面
        
        Args:
            surf: 绘制表面
            player: 玩家（用于显示角色信息等）
        """
        # 半透明背景
        overlay = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 200))
        surf.blit(overlay, (0, 0))

        # 标题
        title = FONT.render("Bag (B)", True, (255, 255, 255))
        surf.blit(title, (SCREEN_W // 2 - title.get_width() // 2, 50))

        # 物品说明字典
        item_desc = {
            ItemKind.HP_MED: "+30 HP",
            ItemKind.HP_BIG: "+80 HP",
            ItemKind.MP_MED: "+30 MP",
            ItemKind.MP_BIG: "+80 MP",
            ItemKind.WPN_SHARD: "+8 ATK",
            ItemKind.ARMOR_SHARD: "+3 ARMOR",
        }

        # 计算格子起始位置（居中）
        start_x = SCREEN_W // 2 - (self.size * 50) // 2
        
        for i in range(self.size):
            x = start_x + i * 50
            y = SCREEN_H // 2 - 25

            slot_item, count = self.slots[i]

            # 格子背景
            bg_color = (50, 50, 50) if slot_item else (30, 30, 30)
            pygame.draw.rect(surf, bg_color, (x, y, 45, 45), border_radius=4)
            pygame.draw.rect(surf, (80, 80, 80), (x, y, 45, 45), 1, border_radius=4)

            if slot_item and count > 0:
                # 物品图标
                pygame.draw.rect(surf, slot_item.color, 
                              (x + 5, y + 5, 35, 35), border_radius=3)
                
                # 物品名称首字
                name = FONT_SMALL.render(slot_item.name[:1], True, (255, 255, 255))
                surf.blit(name, (x + 17, y + 15))

                # 数量显示（右上角）
                if count > 1:
                    count_str = str(count) if count < 100 else "99"
                    # 数量背景
                    count_bg = pygame.Surface((20, 14), pygame.SRCALPHA)
                    count_bg.fill((0, 0, 0, 150))
                    surf.blit(count_bg, (x + 27, y - 2))
                    # 数量文字
                    count_tx = FONT_SMALL.render(count_str, True, (255, 255, 255))
                    surf.blit(count_tx, (x + 30, y))

            # 快捷键提示
            key = FONT_SMALL.render(str(i + 1), True, (150, 150, 100))
            surf.blit(key, (x + 2, y + 2))

        # 底部提示
        hint = FONT_SMALL.render("Press number to use item", True, (150, 150, 150))
        surf.blit(hint, (SCREEN_W // 2 - hint.get_width() // 2, SCREEN_H // 2 + 60))
