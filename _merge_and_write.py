base = r"C:\Users\kdksa\.qclaw\workspace\lawn-mower-game"
try:
    with open(base + "\\game_core.py", "r", encoding="utf-8") as f1:
        c1 = f1.read()
    with open(base + "\\game_rest.py", "r", encoding="utf-8") as f2:
        c2 = f2.read()
    combined = c1 + "\n" + c2
    with open(base + "\\game.py", "w", encoding="utf-8") as fout:
        fout.write(combined)
    print(f"OK: wrote {len(combined)} chars")
except Exception as e:
    print(f"ERROR: {e}")
