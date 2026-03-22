# data.py - 配置和数据
MW, MH = 2800, 2000
GRASS_N = 2500
BASE_EN = 18
HP_SCL = 1.45
XP_TBL = [8,25,50,85,130,190,260,350,460,600,760,940,1150,1400,1680,2000,2360,2760,3200,3700]

def clamp(v,lo,hi): return max(lo,min(hi,v))
def d2(a,b): return ((a[0]-b[0])**2+(a[1]-b[1])**2)**0.5
