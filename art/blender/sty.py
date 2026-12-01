# ================= v0.43: the stylized remake (the owner's Path A, UI pass step 3) =================
# Cat between _head2.py and exp_tail.py:  cat _head2.py sty.py exp_tail.py > exp.py && python3 exp.py -- /tmp/b 1
# Read from straight above: thick walls with dark tops draw each room's outline, floors are light and warm, and each room
# holds a few big, clean shapes (the bed, the monitor, the counter, a chair, a bin) instead of dozens of small parts.
# The names, sizes and placements the game relies on stay as they were (room width 3.8 or 4.3, depth 3.8 or 4.6).

def bmat(name, rgb, rough=.75):   # a matte, saturated material: stylized, not photographic
    return mat(name, rgb, rough)

WALL = bmat('wall', (.80, .80, .78), .9); CAP = bmat('cap', (.10, .12, .17), .7)
FLOOR = bmat('floor', (.86, .83, .76), .85); HALL = bmat('hall', (.72, .74, .76), .85)
BASE = bmat('baseboard', (.55, .57, .60))
PLW = bmat('plastic_white', (.95, .95, .94), .5); PLG = bmat('plastic_grey', (.55, .58, .62), .6); PLD = bmat('plastic_dark', (.14, .15, .18), .6)
STEEL = bmat('steel', (.70, .72, .75), .5); CHROME = STEEL
MATT = bmat('mattress', (.95, .96, .97), .6); SHEET = bmat('sheet', (.97, .97, .98), .8); BLANK = bmat('blanket', (.05, .48, .55), .85)
CURT = bmat('curtain', (.12, .55, .62), .9); NAVY = bmat('navy', (.12, .20, .42), .8)
RED = bmat('sharps', (.85, .16, .14), .6); YEL = bmat('yellow', (.98, .78, .16), .6); GRN = bmat('o2', (.18, .70, .36), .6)
WOOD = bmat('wood', (.70, .50, .30)); WOOD2 = bmat('wood2', (.66, .47, .30)); FABRIC = bmat('fabric', (.95, .55, .18), .85)
SCREEN_ON = mat('screen_sty', (.05, .2, .1), .3, emit=(.25, 1, .5), estr=2.2)

def rbox(name, size, loc, m, r=.04, rot=(0, 0, 0)):   # a soft-edged block: a two-segment bevel reads as "toy", not "CAD"
    o = box(name, size, loc, m, 0, rot)
    if r:
        b = o.modifiers.new('bev', 'BEVEL'); b.width = min(r, min(size) / 2.2); b.segments = 2; b.limit_method = 'ANGLE'
    return o

def build_room(BH, SH, W=3.8, D=3.8):
    X0, X1, Y0, Y1, LOW, T = -W / 2, W / 2, -D / 2, D / 2, .95, .18
    resus = W > 4
    box('floor_room', (X1 - X0, Y1 - Y0, .02), (0, 0, -.01), FLOOR, 0)
    # the walls: thick, with dark tops (the outline you see from above)
    for name, size, loc in [('right', (T, Y1 - Y0 + T, SH), (X1 + T / 2, 0, SH / 2)), ('left', (T, Y1 - Y0 + T, SH), (X0 - T / 2, 0, SH / 2)),
                            ('back', (X1 - X0 + 2 * T, T, BH), (0, Y1 + T / 2, BH / 2))]:
        box('wall_' + name, size, loc, WALL, 0); box('cap_' + name, (size[0] + .004, size[1] + .004, .03), (loc[0], loc[1], size[2]), CAP, 0)
    for a, b in [(X0 - T, -.55), (.75, X1 + T)]:   # the front: a low wall each side of a wide doorway
        box('wall_front', (b - a, T, LOW), ((a + b) / 2, Y0 - T / 2, LOW / 2), WALL, 0); box('cap_front', (b - a + .004, T + .004, .03), ((a + b) / 2, Y0 - T / 2, LOW), CAP, 0)
    # the bed bay: a darker inset under the bed; resus bays get red floor tape around it
    SX, SY = -.25, .35
    box('bay', (1.5, 2.6, .006), (SX, SY + .05, .003), bmat('bay', (.74, .71, .64), .9), 0)
    if resus:
        for (sx, sy, lx, ly) in [(0, 1.45, 2.4, .08), (0, -1.35, 2.4, .08), (-1.16, .05, .08, 2.88), (1.16, .05, .08, 2.88)]:
            box('tape', (lx, ly, .008), (SX + sx, SY + sy, .006), bmat('tape', (.86, .14, .12), .7), 0)
    # the stretcher: one white base, one big mattress, a pillow, the blanket on the foot half
    rbox('base_shroud', (.62, 1.7, .4), (SX, SY + .05, .2), PLG, .06)
    rbox('mattress_back', (.82, 2.06, .22), (SX, SY + .05, .52), MATT, .08)
    rbox('pillow', (.56, .34, .12), (SX, SY + .82, .68), SHEET, .05)
    rbox('blanket_foot', (.86, 1.05, .08), (SX, SY - .4, .65), BLANK, .03)
    for side in (-1, 1): rbox('rail', (.06, .9, .08), (SX + side * .45, SY + .25, .72), PLW, .03)
    # IV pole and bag beside the head of the bed
    cyl('iv_pole', .025, 1.9, (SX + .55, SY + .9, .95), STEEL, v=12); rbox('iv_bag', (.16, .06, .22), (SX + .55, SY + .9, 1.85), bmat('bag', (.80, .92, .98), .3), .03)
    # the monitor on the headwall: a bright screen that reads from above as "this room is monitored"
    rbox('headwall', (2.4, .1, .5), (SX + .05, Y1 - .05, 1.42), bmat('headwall', (.22, .30, .42), .6), .03)
    rbox('monitor', (.62, .34, .44), (SX + .78, Y1 - .3, 1.55), PLD, .04, rot=(-25, 0, 0))
    box('screen', (.52, .02, .34), (SX + .78, Y1 - .48, 1.53), SCREEN_ON, 0, rot=(-25, 0, 0))
    for i, c in enumerate((GRN, YEL, PLW)): cyl('gas', .07, .06, (SX - .75 + i * .2, Y1 - .13, 1.42), c, rot=(90, 0, 0), v=12)
    # the counter and sink along the left wall, with a sharps box and a glove rack
    LX = X0 + .32
    rbox('cabinet', (.6, 1.3, .86), (LX, -.55, .43), bmat('cab', (.18, .36, .62), .6), .04)
    rbox('counter', (.66, 1.36, .06), (LX, -.55, .89), bmat('counter', (.93, .92, .88), .5), .02)
    rbox('basin', (.38, .44, .03), (LX, -.55, .925), STEEL, .02)
    rbox('sharps', (.18, .24, .3), (X0 + .1, -1.35, 1.2), RED, .04)
    rbox('gloves', (.14, .5, .16), (X0 + .08, .05, 1.4), bmat('gloves', (.42, .52, .86), .6), .03)
    # the supply cart in the back corner
    rbox('cart', (.55, .6, .95), (X0 + .38, 1.35, .48), bmat('cartc', (.88, .24, .2), .6), .05)
    # the computer on wheels and a visitor chair on the right
    CX, CY = 1.25, -.35
    rbox('cow', (.6, .46, .06), (CX, CY, 1.05), PLW, .03); cyl('cow_pole', .04, 1.0, (CX, CY, .5), STEEL, v=12)
    rbox('cow_screen', (.52, .06, .34), (CX, CY + .12, 1.3), PLD, .03, rot=(-15, 0, 0))
    rbox('cow_disp', (.46, .01, .28), (CX, CY + .085, 1.3), mat('ehr', (.85, .9, .95), .3, emit=(.8, .88, .96), estr=1.4), .0, rot=(-15, 0, 0))
    VX, VY = 1.3, .95
    rbox('seat', (.6, .56, .2), (VX, VY, .45), FABRIC, .08); rbox('chair_back', (.6, .16, .5), (VX, VY + .26, .75), FABRIC, .07)
    cyl('trash', .19, .55, (1.55, -1.5, .275), PLD, v=16); cyl('linen', .19, .6, (1.1, -1.55, .3), bmat('linen', (.70, .78, .86), .8), v=16)
    # the privacy curtain, drawn back to the front corner: one soft panel
    rbox('curtain', (1.1, .08, 1.8), (X0 + .6, Y0 + .25, 1.25), CURT, .04)
