import os
base = r"C:\Users\kdksa\.qclaw\workspace\lawn-mower-game"
with open(os.path.join(base, "game_core.py"), encoding="utf-8") as f1, \
     open(os.path.join(base, "game_rest.py"), encoding="utf-8") as f2, \
     open(os.path.join(base, "game.py"), "w", encoding="utf-8") as fout:
    fout.write(f1.read())
    fout.write(f2.read())
print("Done")
