"""Draws the board in KiCad (7): real footprints at the places of our case, every wire from the maker's pin list.
Front = top of the camera (USB-C, button, camera plugs). The computer module and both cards hang on the back.
  python3 kicad_board.py place      places everything and writes hauk_board.kicad_pcb and .dsn for the router
  python3 kicad_board.py finish     takes the routed .ses, fills the ground and saves"""
import json, os, sys, pathlib, pcbnew as K
H = pathlib.Path(__file__).parent; LIB = os.environ['KICAD7_FOOTPRINT_DIR']
P = json.load(open(H/'cm3588_pins.json')); S = json.load(open(H.parent/'viewer/board.json'))
mm = K.FromMM; V = lambda x, y: K.VECTOR2I(mm(100+x), mm(100-y))          # our case: x right, y to the back
F, B, G, W = K.F_Cu, K.B_Cu, K.In1_Cu, K.In2_Cu
OUT = str(H/'hauk_board.kicad_pcb')

# ---- what goes where: module pin -> wire
N = {c: {int(p): ('GND' if s.startswith('GND') else None) for p, s in P[c].items()} for c in P}
def n(c, **k):
    for net, p in k.items(): N[f'CON{c}'][p] = net
for i in range(1, 11): N['CON1'][i] = 'VSYS'
CSI = lambda s, off: {f'CAM{s}_{a}_{b}': p+off+q for a, p in (('D3', 41), ('D2', 47), ('CLK', 53), ('D1', 59), ('D0', 65)) for b, q in (('P', 0), ('N', 2))}
n(1, **CSI('L', 1), **CSI('R', 0), CAML_RST=21, CAMR_RST=23, CAM_PDN=25, CAML_CLK33=71, CAMR_CLK33=75, KEY_L=17, KEY_MODE=18, RAILS_EN=19, DEBUG_TX=20, DEBUG_RX=22, RECOVERY=15, RESET_L=16)
n(2, CAML_SCL=7, CAML_SDA=5, USB_P=90, USB_N=92)
n(3, CAMR_SCL=43, CAMR_SDA=45, WIFI_TX_P=3, WIFI_TX_N=5, WIFI_RX_P=9, WIFI_RX_N=11, WIFI_CK_P=15, WIFI_CK_N=17, WIFI_PERST=63, WIFI_WAKE=65, WIFI_CLKREQ=67, LTE_EN=51, LTE_RST_H=53, PWR_SCL=86, PWR_SDA=88, PWR_INT=78, RTC_BAT=100, LIGHT1=73, LIGHT2=75, LIGHT3=77, LIGHT4=79)
n(4, BT_P=16, BT_N=18, LTE_P=22, LTE_N=24, MIC_SCLK_M=89, MIC_LRCK_M=91, MIC_DATA=95, FAN_PWM=82, FAN_TACH=84)

b = K.BOARD(); b.SetCopperLayerCount(4); b.SetLayerType(G, K.LT_POWER); b.SetLayerType(W, K.LT_SIGNAL)
nets = {}
def net(s):
    if s not in nets: nets[s] = K.NETINFO_ITEM(b, s); b.Add(nets[s])
    return nets[s]
def put(fp, ref, val, x, y, rot=0, side=F, pins={}):
    fp.SetReference(ref); fp.SetValue(val); b.Add(fp); fp.SetPosition(V(x, y))
    if side == B: fp.Flip(fp.GetPosition(), False)
    fp.SetOrientationDegrees(rot)
    for p in fp.Pads():
        s = pins.get(p.GetNumber())
        if s: p.SetNet(net(s))
    fp.Reference().SetTextSize(K.VECTOR2I(mm(.7), mm(.7))); fp.Reference().SetTextThickness(mm(.12)); fp.Value().SetVisible(False)
    return fp
def lib(l, name): f = K.FootprintLoad(f'{LIB}/{l}.pretty', name); assert f, name; return f
def pad(fp, num, x, y, w, h, side=B, hole=0):     # x, y on the board
    p = K.PAD(fp); p.SetNumber(str(num))
    if hole: p.SetAttribute(K.PAD_ATTRIB_NPTH if not num else K.PAD_ATTRIB_PTH); p.SetShape(K.PAD_SHAPE_CIRCLE); p.SetDrillSize(K.VECTOR2I(mm(hole), mm(hole))); p.SetLayerSet(p.UnplatedHoleMask() if not num else p.PTHMask())
    else: p.SetAttribute(K.PAD_ATTRIB_SMD); p.SetShape(K.PAD_SHAPE_RECT); s = K.LSET(); [s.AddLayer(l) for l in ((B, K.B_Mask, K.B_Paste) if side == B else (F, K.F_Mask, K.F_Paste))]; p.SetLayerSet(s)
    p.SetSize(K.VECTOR2I(mm(w), mm(h))); p.SetPosition(V(x, y)); p.SetPos0(p.GetPosition()-fp.GetPosition()); fp.Add(p); return p
def custom(ref, val, x, y):
    fp = K.FOOTPRINT(b); fp.SetReference(ref); fp.SetValue(val); fp.SetPosition(V(x, y)); fp.SetLayer(B); b.Add(fp); fp.Reference().SetLayer(K.B_SilkS); fp.Reference().SetMirrored(True); fp.Reference().SetTextSize(K.VECTOR2I(mm(.7), mm(.7))); fp.Reference().SetTextThickness(mm(.12)); fp.Reference().SetPosition(V(x, y)); fp.Value().SetVisible(False); return fp
# the four module sockets: pads measured from the maker's drawing, pin 1 checked against the copper picture of the maker's own board
for ref, con, xe, xo, y1 in (('J1', 'CON1', 4.5, 7.2, -6.075), ('J2', 'CON2', 53.8, 56.5, -6.075), ('J3', 'CON3', 4.5, 7.2, 18.025), ('J4', 'CON4', 53.8, 56.5, 18.025)):
    f = custom(ref, 'DF40HC(3.0)-100DS-0.4V(51) '+con, (xe+xo)/2, y1+9.8)
    for i in range(50):
        for q, x in ((1, xo), (2, xe)):
            p = pad(f, 2*i+q, x, y1+.4*i, 1.143, .203); s = N[con].get(2*i+q)
            if s: p.SetNet(net(s))
# M.2 sockets: pad places from the maker's drawing (M key), other keys leave other pins out
def m2(ref, val, x0, y0, d, gone, nm):      # d = +1: the card goes to the right
    f = custom(ref, val, x0, y0)
    for i in range(1, 76):
        if i in gone: continue
        odd = i % 2; y = 9.25-.25*(i-1); y = y0+(y if d > 0 else -y)
        p = pad(f, i, x0-d*(3.775 if odd else -3.775), y, 1.55, .3)
        if nm.get(i): p.SetNet(net(nm[i]))
E = {i: 'GND' for i in (1, 7, 18, 33, 39, 45, 51, 57, 63, 69, 75)}; E.update({i: '3V3' for i in (2, 4, 72, 74)})
E.update({3: 'BT_P', 5: 'BT_N', 35: 'WIFI_TX_P', 37: 'WIFI_TX_N', 41: 'WIFI_RX_P', 43: 'WIFI_RX_N', 47: 'WIFI_CK_P', 49: 'WIFI_CK_N', 52: 'WIFI_PERST', 53: 'WIFI_CLKREQ', 55: 'WIFI_WAKE'})
m2('J5', 'M.2 E socket, Wi-Fi card', 61.8, 62.0, -1, range(24, 32), E)
L = {i: 'GND' for i in (3, 5, 11, 27, 33, 39, 45, 51, 57, 71, 73)}; L.update({i: 'VLTE' for i in (2, 4, 70, 72, 74)})
L.update({6: 'LTE_ON', 7: 'LTE_P', 9: 'LTE_N', 30: 'SIM_RST', 32: 'SIM_CLK', 34: 'SIM_DATA', 36: 'SIM_VCC', 67: 'LTE_RST_L'})
m2('J6', 'M.2 B socket, 4G card', 6.5, -33.9, 1, range(12, 20), L)
CAM = lambda s: {**{str(i): 'GND' for i in (3, 13, 15, 18, 21, 24, 27, 30)}, '1': '5V', '2': '5V', '6': '1V8', '9': f'CAM{s}_SCL', '10': f'CAM{s}_SDA', '11': f'CAM{s}_RST', '12': 'CAM_PDN', '14': f'CAM{s}_MCLK',
    **{str(p+q): f'CAM{s}_{a}_{c}' for a, p in (('D3', 16), ('D2', 19), ('D1', 22), ('CLK', 25), ('D0', 28)) for c, q in (('P', 0), ('N', 1))}, 'MP': 'GND'}
FH = ('Connector_FFC-FPC', 'Hirose_FH12-30S-0.5SH_1x30-1MP_P0.50mm_Horizontal')
put(lib(*FH), 'J7', 'FH12-30S-0.5SH left camera', -11.6, -69.2, 45-90, F, CAM('L')); put(lib(*FH), 'J8', 'FH12-30S-0.5SH right camera', 11.6, -69.2, -45+90, F, CAM('R'))
U = {k: 'GND' for k in ('A1', 'A12', 'B1', 'B12', 'S1')}; U.update({k: 'VBUS' for k in ('A4', 'A9', 'B4', 'B9')}); U.update(A5='CC1', B5='CC2', A6='USB_P', B6='USB_P', A7='USB_N', B7='USB_N')
put(lib('Connector_USB', 'USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal'), 'J9', 'USB4105', -7, 69.6, 180, F, U)
put(lib('Connector_JST', 'JST_VH_B2P-VH-B_1x02_P3.96mm_Vertical'), 'J10', 'battery plug', -11, 57, 0, F, {'1': 'BAT', '2': 'GND'})
put(lib('Fuse', 'Fuse_1812_4532Metric'), 'F1', 'fuse, value from the engineer', -10, 48, 0, F, {'1': 'BAT', '2': 'VSYS'})
JS = lambda k: ('Connector_JST', f'JST_SH_SM0{k}B-SRSS-TB_1x0{k}-1MP_P1.00mm_Horizontal')
put(lib(*JS(4)), 'J11', 'fan', 3, 68.5, 180, B, {'1': 'GND_FAN', '2': 'VSYS', '3': 'FAN_TACH', '4': 'FAN_PWM_O', 'MP': 'GND'})
MIC = {'1': '3V3', '2': 'GND', '3': 'MIC_SCLK', '4': 'MIC_LRCK', '5': 'MIC_DATA', 'MP': 'GND'}
put(lib(*JS(5)), 'J12', 'left microphone', -20.5, -47.5, 0, F, MIC); put(lib(*JS(5)), 'J13', 'right microphone', 62.3, -60, 90, B, MIC)
put(lib('Button_Switch_SMD', 'Panasonic_EVQPUJ_EVQPUA'), 'SW1', 'power button, part open', 0, -57, 0, F, {'1': 'KEY_L', '2': 'GND'})
cnt = {}
def two(k, val, x, y, a, c, rot=0, side=F, size='0402_1005'):
    cnt[k] = cnt.get(k, 0)+1; l = {'R': 'Resistor_SMD', 'C': 'Capacitor_SMD', 'D': 'LED_SMD'}[k]; k2 = 'LED' if k == 'D' else k
    return put(lib(l, f'{k2}_{size}Metric'), f'{k}{cnt[k]}', val, x, y, rot, side, {'1': a, '2': c})
def buck(ref, x, y, out, L_, part):          # Diodes AP6320x, values from its datasheet
    put(lib('Package_TO_SOT_SMD', 'TSOT-23-6'), ref, part, x, y, 0, F, {'1': out, '2': 'RAILS_EN', '3': 'VSYS', '4': 'GND', '5': ref+'_SW', '6': ref+'_BST'})
    put(lib('Inductor_SMD', 'L_6.3x6.3_H3'), 'L'+ref[1:], L_, x+7, y, 0, F, {'1': ref+'_SW', '2': out})
    two('C', '10u 35V', x-1.2, y-3.2, 'VSYS', 'GND', 0, F, '0805_2012'); two('C', '100n', x+1.6, y+2.3, ref+'_BST', ref+'_SW')
    two('C', '22u 10V', x+12.2, y+1.5, out, 'GND', 90, F, '0805_2012'); two('C', '22u 10V', x+14.4, y+1.5, out, 'GND', 90, F, '0805_2012')
buck('U1', 13, 37, '5V', '4.7u', 'AP63205WU'); buck('U2', 34, 37, '3V3', '3.9u', 'AP63203WU')
# supply of the 4G card, 3.3 V 3.5 A, values from the AP64350 datasheet
put(lib('Package_SO', 'SOIC-8-1EP_3.9x4.9mm_P1.27mm_EP2.29x3mm_ThermalVias'), 'U3', 'AP64350SP', 24, -14, 0, F, {'1': 'U3_BST', '2': 'VSYS', '3': 'LTE_EN', '4': 'U3_RT', '5': 'U3_FB', '6': 'U3_COMP', '7': 'GND', '8': 'U3_SW', '9': 'GND'})
put(lib('Inductor_SMD', 'L_6.3x6.3_H3'), 'L3', '4.7u 5A', 34, -14, 0, F, {'1': 'U3_SW', '2': 'VLTE'})
for a in ((19, -8.6, 'VSYS', 'GND', '10u 35V'), (40.6, -12.5, 'VLTE', 'GND', '22u 10V'), (42.8, -12.5, 'VLTE', 'GND', '22u 10V'), (45, -12.5, 'VLTE', 'GND', '100u 6.3V')): two('C', a[4], a[0], a[1], a[2], a[3], 90 if a[0] > 30 else 0, F, '0805_2012')
two('C', '100n', 24, -9.8, 'U3_BST', 'U3_SW'); two('R', '69.8k 1%', 28.5, -19, 'VLTE', 'U3_FB'); two('R', '22.1k 1%', 28.5, -20.4, 'U3_FB', 'GND'); two('R', '9.31k', 24.5, -19, 'U3_COMP', 'U3_CC'); two('C', '3.3n', 24.5, -20.4, 'U3_CC', 'GND'); two('R', '200k 1%', 19.6, -18, 'U3_RT', 'GND'); two('R', '100k', 17.6, -14.5, 'LTE_EN', 'GND', 90)
put(lib('Package_TO_SOT_SMD', 'SOT-23-5'), 'U4', 'AP2127K-1.8', 12, -58, 0, F, {'1': '3V3', '2': 'GND', '3': '3V3', '5': '1V8'}); two('C', '1u', 8.8, -58, '3V3', 'GND', 90); two('C', '1u', 15, -58, '1V8', 'GND', 90)
for i, x in enumerate((5, 8, 11, 14), 1): two('D', f'light {i}', x, 72.6, 'GND', f'LED{i}', 0, F, '0603_1608'); two('R', '1k', x, 70.4, f'LED{i}', f'LIGHT{i}')
for x, a, c in ((49.5, 'MIC_SCLK_M', 'MIC_SCLK'), (48, 'MIC_LRCK_M', 'MIC_LRCK')): two('R', '33', x, 36.5, a, c, 90, B)
for s, x in (('L', -4.5), ('R', -0.5)): two('R', '100', x, -51, f'CAM{s}_CLK33', f'CAM{s}_MCLK', 0); two('R', '120', x, -52.6, f'CAM{s}_MCLK', 'GND', 0)
for s, x in (('L', -8), ('R', 6)): two('R', '2.2k', x, -54.6, '1V8', f'CAM{s}_SCL', 0); two('R', '2.2k', x, -56, '1V8', f'CAM{s}_SDA', 0)
S23 = ('Package_TO_SOT_SMD', 'SOT-23')
put(lib(*S23), 'Q1', '2N7002', 14.5, -52, 0, F, {'1': 'LTE_RST_H', '2': 'GND', '3': 'LTE_RST_L'}); two('R', '100k', 18.5, -51.2, 'LTE_RST_H', 'GND'); two('R', '10k', 18.5, -49, 'VLTE', 'LTE_ON')
put(lib(*S23), 'Q2', '2N7002', 8.5, 62, 0, F, {'1': 'FAN_PWM', '2': 'GND', '3': 'FAN_PWM_O'}); two('R', '10k', 8.5, 65, '3V3', 'FAN_TACH'); two('R', '0', 3.5, 63, 'GND_FAN', 'GND', 0, F, '0603_1608')
two('R', '0', 1.5, -9.5, 'KEY_MODE', 'GND', 0); two('R', '4.7k', 47.3, 50.3, '3V3', 'PWR_SCL', 90, B); two('R', '4.7k', 45.8, 50.3, '3V3', 'PWR_SDA', 90, B)
def pads(ref, val, x, y, dx, dy, names, d=1.3):
    f = K.FOOTPRINT(b); f.SetReference(ref); f.SetValue(val); f.SetPosition(V(x, y)); b.Add(f); f.Reference().SetTextSize(K.VECTOR2I(mm(.7), mm(.7))); f.Reference().SetPosition(V(x-dx*.9-(1.6 if dy else 0), y-dy*.0+(0 if dy else 0))); f.Value().SetVisible(False)
    for i, s in enumerate(names):
        p = pad(f, i+1, x+dx*i, y+dy*i, d, d, F); p.SetNet(net(s)); t = K.PCB_TEXT(b); t.SetText(s); t.SetLayer(K.F_SilkS); t.SetTextSize(K.VECTOR2I(mm(.7), mm(.7))); t.SetTextThickness(mm(.11)); t.SetPosition(V(x+dx*i+(0 if dx else 3.8), y+dy*i-(1.3 if dx else 0))); b.Add(t)
pads('TP1', 'charging part goes here, drawn by the engineer', 30, 70, 0, -1.9, ['VBUS', 'CC1', 'CC2', 'BAT', 'PWR_SCL', 'PWR_SDA', 'PWR_INT', 'GND']); pads('TP2', 'SIM holder, part open', -12.6, 42.5, 2.4, 0, ['SIM_VCC', 'SIM_RST', 'SIM_CLK', 'SIM_DATA']) if 0 else pads('TP2', 'SIM holder, part open', 0.6, 58.5, 0, -1.9, ['SIM_VCC', 'SIM_RST', 'SIM_CLK', 'SIM_DATA'])
pads('TP3', 'service', 61, 24, 0, -1.9, ['DEBUG_TX', 'DEBUG_RX', 'RECOVERY', 'RESET_L', 'RTC_BAT', '1V8', 'GND'])
# edge, holes, ground
def line(o):
    for (x, y), (u, v) in zip(o, o[1:]+o[:1]):
        s = K.PCB_SHAPE(b); s.SetShape(K.SHAPE_T_SEGMENT); s.SetLayer(K.Edge_Cuts); s.SetWidth(mm(.1)); s.SetStart(V(x, y)); s.SetEnd(V(u, v)); b.Add(s)
def slim(o):          # leave out points on a straight line
    r = [p for a, p, c in zip(o[-1:]+o[:-1], o, o[1:]+o[:1]) if abs((p[0]-a[0])*(c[1]-p[1])-(p[1]-a[1])*(c[0]-p[0])) > .004]
    return [p for i, p in enumerate(r) if p != r[i-1]]
line(slim(S['outline'])); [line(slim(c)) for c in S['cut']]
for i, (x, y, d) in enumerate(S['holes']):
    f = K.FOOTPRINT(b); f.SetReference(f'H{i+1}'); f.SetPosition(V(x, y)); b.Add(f); f.Reference().SetVisible(False); f.Value().SetVisible(False); pad(f, '', x, y, d, d, F, d)
def zone(layer, name, prio=0):
    z = K.ZONE(b); z.SetLayer(layer); z.SetNet(net(name)); o = z.Outline(); o.NewOutline(); [o.Append(V(x, y)) for x, y in slim(S['outline'])]; z.SetLocalClearance(mm(.2)); z.SetMinThickness(mm(.15)); z.SetAssignedPriority(prio); z.SetPadConnection(K.ZONE_CONNECTION_THERMAL); z.SetThermalReliefGap(mm(.2)); z.SetThermalReliefSpokeWidth(mm(.2)); z.SetIslandRemovalMode(K.ISLAND_REMOVAL_MODE_ALWAYS); b.Add(z)
zone(G, 'GND')
ds = b.GetDesignSettings(); ds.m_TrackMinWidth = mm(.1); ds.m_ViasMinSize = mm(.4); ds.m_MinThroughDrill = mm(.2); ds.m_CopperEdgeClearance = mm(.3); ds.m_MinClearance = mm(.1); ds.m_HoleToHoleMin = mm(.2); ds.m_HoleClearance = mm(.15)
ns = ds.m_NetSettings; d = ns.m_DefaultNetClass
def cls(c, w, gap, via=.45, drill=.2): c.SetClearance(mm(gap)); c.SetTrackWidth(mm(w)); c.SetViaDiameter(mm(via)); c.SetViaDrill(mm(drill)); c.SetDiffPairWidth(mm(w)); c.SetDiffPairGap(mm(.13))
cls(d, .127, .1)
p = K.NETCLASS('Power'); cls(p, .2, .1); ns.m_NetClasses['Power'] = p          # the router uses this at the fine pins, finish() lays wide areas on top
for x in ('VSYS', 'BAT', '5V', '3V3', '1V8', 'VLTE', 'VBUS', 'SIM_VCC', 'U1_SW', 'U2_SW', 'U3_SW'):
    if x in nets: nets[x].SetNetClass(p)
k = 0; grown = {}
def shape(q, d):          # the pad itself made bigger, also when it stands at 45 degrees
    key = (q.GetLeft(), q.GetTop(), q.GetWidth(), d)
    if key not in grown: g = K.SHAPE_POLY_SET(); own[key[:3]].TransformShapeToPolygon(g, own[key[:3]].GetPrincipalLayer(), int(d), 5000); grown[key] = g
    return grown[key]
own = {}
def ground_holes(b, only=None):          # one hole for every ground pin, before the router starts
    global k, free, busy
    net = lambda s: next(v for q, v in b.GetNetsByName().items() if str(q) == s)
    # extra holes between the layers, only where nothing else is
    busy = [(t.GetStart(), t.GetEnd(), t.GetWidth()/2, t.GetNetname()) for t in b.GetTracks()]
    pd = [(p.GetBoundingBox(), p.GetNetname(), p.GetAttribute()) for f in b.GetFootprints() for p in f.Pads()]
    for f in b.GetFootprints():
        for p in f.Pads(): q = p.GetBoundingBox(); own[(q.GetLeft(), q.GetTop(), q.GetWidth())] = p
    edge = b.GetBoardEdgesBoundingBox(); poly = K.SHAPE_POLY_SET(); b.GetBoardPolygonOutlines(poly)
    near = lambda q, d, p: q.GetLeft()-d <= p.x <= q.GetRight()+d and q.GetTop()-d <= p.y <= q.GetBottom()+d and shape(q, d).Contains(p)
    def free(p, name, r=mm(.25)):
        if not poly.Contains(p) or poly.Outline(0).Distance(p, True) < mm(.7) or any(poly.Hole(0, i).Distance(p, True) < mm(.7) for i in range(poly.HoleCount(0))): return False
        for a, c, w, m in busy:
            if K.SEG(a, c).Distance(p) < r+w+mm(.13)+(mm(.2) if m == name and a == c else 0) and (m != name or a == c): return False
        return not any(near(bb, r+mm(.16), p) for bb, m, k in pd)
    # every ground pad gets its own way down to the ground layer
    def clear(a, c, name, own):
        g = K.SEG(a, c)
        if any(m != name and g.Distance(K.SEG(x, y)) < w+mm(.064+.12) for x, y, w, m in busy): return False
        for i in range(9):
            p = K.VECTOR2I(a.x+(c.x-a.x)*i//8, a.y+(c.y-a.y)*i//8)
            if any(m != name and near(bb, mm(.17), p) for bb, m, z in pd): return False
        return True
    import math
    for f in b.GetFootprints():
        for q in f.Pads():
            if q.GetNetname() != 'GND' or q.GetAttribute() != K.PAD_ATTRIB_SMD: continue
            a = q.GetPosition(); done = False
            if any(m == 'GND' and (x == a or y == a) for x, y, w, m in busy): continue
            for r in (.9, 1.1, 1.3, 1.6, 2, 2.4, 2.9, 3.5):
                for i in range(24):
                    c = K.VECTOR2I(int(a.x+mm(r)*math.cos(i*math.pi/12)), int(a.y+mm(r)*math.sin(i*math.pi/12)))
                    if free(c, 'GND', mm(.225)) and clear(a, c, 'GND', q):
                        v = K.PCB_VIA(b); v.SetPosition(c); v.SetWidth(mm(.45)); v.SetDrill(mm(.2)); v.SetNet(net('GND')); b.Add(v); busy.append((c, c, mm(.225), 'GND'))
                        l = K.PCB_TRACK(b); l.SetStart(a); l.SetEnd(c); l.SetWidth(mm(.127)); l.SetLayer(q.GetParent().GetLayer()); l.SetNet(net('GND')); l.SetLocked(True); v.SetLocked(True); b.Add(l); busy.append((a, c, mm(.064), 'GND')); done = True; k += 1; break
                if done: break
            if not done: print('no own hole', f.GetReference(), q.GetNumber())
if __name__ == '__main__':
    if sys.argv[1] == 'place':
        b.BuildConnectivity(); K.SaveBoard(OUT, b); print('parts', len(b.GetFootprints()), 'nets', len(nets), 'to connect', b.GetConnectivity().GetUnconnectedCount(False)); 
        ground_holes(b); K.SaveBoard(OUT, b); print('ground holes', k)
        # the router keeps no distance to the edge: it gets an outline that is .35 mm smaller
        poly = K.SHAPE_POLY_SET(); b.GetBoardPolygonOutlines(poly); poly.Inflate(-mm(.35), 16); [b.Remove(d) for d in list(b.GetDrawings()) if d.GetLayer() == K.Edge_Cuts]
        for i in range(poly.OutlineCount()):
            for c in [poly.Outline(i)]+[poly.Hole(i, h) for h in range(poly.HoleCount(i))]:
                p = [c.CPoint(j) for j in range(c.PointCount())]
                for a, e in zip(p, p[1:]+p[:1]): g = K.PCB_SHAPE(b); g.SetShape(K.SHAPE_T_SEGMENT); g.SetLayer(K.Edge_Cuts); g.SetWidth(mm(.05)); g.SetStart(K.VECTOR2I(a.x, a.y)); g.SetEnd(K.VECTOR2I(e.x, e.y)); b.Add(g)
        print('dsn', K.ExportSpecctraDSN(b, '/dev/shm/kc/hauk.dsn'))
    if sys.argv[1] == 'finish':
        b = K.LoadBoard(OUT); nets = {str(k): v for k, v in b.GetNetsByName().items()}
        net = lambda s: nets[s]
        # the wires of the router: tenths of a micrometre, y upwards, holes named after their size
        import re
        t = re.findall(r'"[^"]*"|[()]|[^\s()]+', open('/dev/shm/kc/hauk.ses').read()); pos = 0
        def tree():
            global pos; r = []; pos += 1
            while t[pos] != ')': r.append(tree() if t[pos] == '(' else t[pos].strip('"')); pos += 1
            return r
        ses = tree(); routes = next(x for x in ses if x[0] == 'routes'); res = next(x for x in routes if x[0] == 'resolution'); u = {'um': 1000, 'mm': 1000000}[res[1]]/int(res[2])
        pt = lambda x, y: K.VECTOR2I(round(float(x)*u), round(-float(y)*u)); cnt2 = [0, 0]; old = [v.GetPosition() for v in b.GetTracks() if v.Type() == K.PCB_VIA_T]
        for q in next(x for x in routes if x[0] == 'network_out')[1:]:
            for w in q[2:]:
                if w[0] == 'wire':
                    p = w[1]; c = list(zip(p[3::2], p[4::2]))
                    for a, e in zip(c, c[1:]): k = K.PCB_TRACK(b); k.SetStart(pt(*a)); k.SetEnd(pt(*e)); k.SetWidth(round(float(p[2])*u)); k.SetLayer(b.GetLayerID(p[1])); k.SetNet(net(q[1])); b.Add(k); k = 0; cnt2[0] += 1
                elif w[0] == 'via' and not any(abs(o.x-pt(w[2], w[3]).x)+abs(o.y-pt(w[2], w[3]).y) < 2000 for o in old): k = K.PCB_VIA(b); k.SetPosition(pt(w[2], w[3])); k.SetWidth(mm(.45)); k.SetDrill(mm(.2)); k.SetNet(net(q[1])); b.Add(k); k = 0; cnt2[1] += 1
        print('wires and holes', cnt2)
        def area(layer, name, x0, y0, x1, y1, prio):
            zone(layer, name, prio); z = list(b.Zones())[-1]; o = z.Outline(); o.RemoveAllContours(); o.NewOutline(); [o.Append(V(x, y)) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]; z.SetPadConnection(K.ZONE_CONNECTION_FULL)
        zone(W, 'VSYS'); zone(F, 'GND'); zone(B, 'GND')               # In2: the battery line over the whole board, around the few signals there
        area(F, 'BAT', -14.5, 44, -10.6, 59.5, 3); area(F, 'VSYS', -9.4, 42, 12.3, 50.5, 3); area(F, 'VSYS', 9, 32, 12.4, 38, 2)
        area(F, 'VLTE', 36, -46, 47.5, -9.5, 3); area(B, 'VLTE', 8.6, -46, 47.5, -15, 3); area(F, '5V', 21.5, 30, 29.5, 42, 3); area(F, '3V3', 42.5, 30, 51.5, 60, 3); area(B, '3V3', 42.5, 48, 57, 74, 3)
        area(F, 'U3_SW', 25.5, -17.6, 32.6, -10.8, 4); area(F, 'U1_SW', 13.8, 34.5, 18.8, 38.6, 4); area(F, 'U2_SW', 34.8, 34.5, 39.8, 38.6, 4)
        ground_holes(b)
        def stitch(name, x0, y0, x1, y1, step):
            global k; x = x0
            while x <= x1:
                y = y0
                while y <= y1:
                    p = V(x, y)
                    if free(p, name): v = K.PCB_VIA(b); v.SetPosition(p); v.SetWidth(mm(.5)); v.SetDrill(mm(.25)); v.SetNet(net(name)); b.Add(v); busy.append((p, p, mm(.25), name)); k += 1
                    y += step
                x += step
        stitch('VLTE', 37.5, -22, 46.5, -16, 1.2); stitch('VSYS', -7.5, 43, 2, 50, 1.3); stitch('VSYS', 9.4, 32.4, 11.8, 37, 1.1); stitch('3V3', 47, 49, 51, 59, 1.3); stitch('GND', -27, -89, 68, 74, 4.3)
        print('extra holes', k); K.ZONE_FILLER(b).Fill(b.Zones()); K.SaveBoard(OUT, b)
