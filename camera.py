# -*- coding: utf-8 -*-
"""
camera.py - 摄像机系统
负责游戏世界的视口管理，实现玩家跟随和坐标转换
"""

import math


class Camera:
    """
    摄像机类
    负责将世界坐标转换为屏幕坐标，并实现平滑跟随效果
    """
    
    def __init__(self, screen_w, screen_h):
        """
        初始化摄像机
        
        Args:
            screen_w: 屏幕宽度
            screen_h: 屏幕高度
        """
        self.x = 0           # 摄像机当前x坐标（世界坐标）
        self.y = 0           # 摄像机当前y坐标（世界坐标）
        self.screen_w = screen_w
        self.screen_h = screen_h
        self.smooth = 0.1    # 平滑系数，越小跟随越平滑

    def follow(self, target_x, target_y):
        """
        平滑跟随目标
        
        Args:
            target_x: 目标x坐标（世界坐标）
            target_y: 目标y坐标（世界坐标）
        """
        # 目标位置是让玩家居中
        target_cam_x = target_x - self.screen_w // 2
        target_cam_y = target_y - self.screen_h // 2
        
        # 使用线性插值实现平滑跟随
        self.x += (target_cam_x - self.x) * self.smooth
        self.y += (target_cam_y - self.y) * self.smooth

    def world_to_screen(self, world_x, world_y):
        """
        世界坐标转屏幕坐标
        
        Args:
            world_x: 世界x坐标
            world_y: 世界y坐标
            
        Returns:
            (screen_x, screen_y): 屏幕坐标
        """
        return world_x - self.x, world_y - self.y

    def screen_to_world(self, screen_x, screen_y):
        """
        屏幕坐标转世界坐标
        
        Args:
            screen_x: 屏幕x坐标
            screen_y: 屏幕y坐标
            
        Returns:
            (world_x, world_y): 世界坐标
        """
        return screen_x + self.x, screen_y + self.y
