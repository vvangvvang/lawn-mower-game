# 运行此脚本会自动合并并启动游戏
import os, subprocess, sys

base = os.path.dirname(os.path.abspath(__file__))
try:
    c1 = open(os.path.join(base, "game_core.py"), encoding="utf-8").read()
    c2 = open(os.path.join(base, "game_rest.py"), encoding="utf-8").read()
    combined = c1 + "\n" + c2
    open(os.path.join(base, "game.py"), "w", encoding="utf-8").write(combined)
    print(f"合并完成 ({len(combined)} 字符), 启动游戏...")
    subprocess.run([sys.executable, "game.py"], cwd=base, env=os.environ.update({"PYTHONPATH": base}))
except Exception as e:
    print(f"错误: {e}")
    input("按回车退出")
