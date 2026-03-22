# test_imports.py - 测试导入
import sys
print("Python:", sys.version, flush=True)

print("Testing imports...", flush=True)

try:
    import pygame
    print("pygame OK", flush=True)
except Exception as e:
    print(f"pygame FAILED: {e}", flush=True)

try:
    from config import SCREEN_W
    print(f"config OK: SCREEN_W={SCREEN_W}", flush=True)
except Exception as e:
    print(f"config FAILED: {e}", flush=True)

try:
    from camera import Camera
    print("camera OK", flush=True)
except Exception as e:
    print(f"camera FAILED: {e}", flush=True)

try:
    from particles import ParticleSystem
    print("particles OK", flush=True)
except Exception as e:
    print(f"particles FAILED: {e}", flush=True)

try:
    from items import ItemKind
    print("items OK", flush=True)
except Exception as e:
    print(f"items FAILED: {e}", flush=True)

try:
    from skills import SkillTree
    print("skills OK", flush=True)
except Exception as e:
    print(f"skills FAILED: {e}", flush=True)

try:
    from enemy import Enemy
    print("enemy OK", flush=True)
except Exception as e:
    print(f"enemy FAILED: {e}", flush=True)

try:
    from map import GameMap
    print("map OK", flush=True)
except Exception as e:
    print(f"map FAILED: {e}", flush=True)

try:
    from player import Player
    print("player OK", flush=True)
except Exception as e:
    print(f"player FAILED: {e}", flush=True)

print("All imports done!", flush=True)
