"""Makes the package for the board designer: connection list, checks, board picture, brief. Pins come from the maker's list (cm3588_pins.json)."""
import json, csv, collections, pathlib
H = pathlib.Path(__file__).parent; P = json.load(open(H/'cm3588_pins.json')); B = json.load(open(H.parent/'viewer/board.json'))
N = []   # group, net, module connector, pin, exact name at the maker, goes to, rule
def a(g, net, con, pin, to, rule=''): N.append([g, net, con, pin, P['CON%d' % con][str(pin)], to, rule])
D = 'pair, 100 ohm, matched'
for i in range(1, 11): a('Power', 'VSYS', 1, i, 'battery line after fuse and protection', 'copper area, all 10 pins')
for s, x, off in (('L', 0, 1), ('R', 1, 0)):
    for n, p in (('D3', 41), ('D2', 47), ('CLK0', 53), ('D1', 59), ('D0', 65)):
        for q, r in (('P', 0), ('N', 2)): a('Camera '+s, f'CAM{s}_{n}_{q}', 1, p+off+r, f'camera socket {s}', D)
a('Camera L', 'CAML_SCL', 2, 7, 'camera socket L', '1.8 V, level shift if the camera is 3.3 V'); a('Camera L', 'CAML_SDA', 2, 5, 'camera socket L', '1.8 V, level shift if the camera is 3.3 V')
a('Camera R', 'CAMR_SCL', 3, 43, 'camera socket R', '1.8 V (I2C3_M0), level shift if the camera is 3.3 V'); a('Camera R', 'CAMR_SDA', 3, 45, 'camera socket R', '1.8 V (I2C3_M0), level shift if the camera is 3.3 V')
a('Camera L', 'CAML_RESET', 1, 21, 'camera socket L', '1.8 V'); a('Camera R', 'CAMR_RESET', 1, 23, 'camera socket R', '1.8 V'); a('Camera L', 'CAM_POWER_EN', 1, 25, 'camera supply switch', '1.8 V')
for n, p, q in (('TX', 3, 5), ('RX', 9, 11), ('REFCLK', 15, 17)):
    a('Wi-Fi', f'WIFI_{n}_P', 3, p, 'Wi-Fi card socket', 'PCIe pair, matched'); a('Wi-Fi', f'WIFI_{n}_N', 3, q, 'Wi-Fi card socket', 'PCIe pair, matched')
a('Wi-Fi', 'WIFI_PERST_L', 3, 63, 'Wi-Fi card socket', '3.3 V'); a('Wi-Fi', 'WIFI_WAKE_L', 3, 65, 'Wi-Fi card socket', '3.3 V'); a('Wi-Fi', 'WIFI_CLKREQ_L', 3, 67, 'Wi-Fi card socket', '3.3 V')
a('Wi-Fi', 'BT_USB_P', 4, 16, 'Wi-Fi card socket', 'USB pair, 90 ohm'); a('Wi-Fi', 'BT_USB_N', 4, 18, 'Wi-Fi card socket', 'USB pair, 90 ohm')
a('4G', 'LTE_USB_P', 4, 22, '4G card socket', 'USB pair, 90 ohm'); a('4G', 'LTE_USB_N', 4, 24, '4G card socket', 'USB pair, 90 ohm')
a('4G', 'LTE_POWER_EN', 3, 51, '4G supply', '3.3 V'); a('4G', 'LTE_RESET', 3, 53, '4G card socket', 'through a transistor: many cards want 1.8 V')
a('Sound', 'MIC_SCLK', 4, 89, 'both microphone plugs', '33 ohm at the module'); a('Sound', 'MIC_LRCK', 4, 91, 'both microphone plugs', '33 ohm at the module'); a('Sound', 'MIC_DATA', 4, 95, 'both microphone plugs', 'one line, left and right')
a('Control', 'FAN_PWM', 4, 82, 'fan driver', 'PWM9'); a('Control', 'FAN_TACH', 4, 84, 'fan plug', 'pull-up to 3.3 V, never to the battery')
a('Control', 'PWR_SCL', 3, 86, 'charger, battery gauge, heat sensors', '3.3 V, I2C8'); a('Control', 'PWR_SDA', 3, 88, 'charger, battery gauge, heat sensors', '3.3 V, I2C8'); a('Control', 'PWR_INT_L', 3, 78, 'charger and gauge', '3.3 V')
a('Control', 'KEY_L', 1, 17, 'button on top', '4 V signal: no pull-up to 5 V'); a('Control', 'KEY_MODE', 1, 18, 'tie to ground', 'then it starts only with the button')
a('Control', 'RAILS_EN', 1, 19, 'on-pin of the 5 V and 3.3 V supplies', '4 V signal'); a('Control', 'RTC_BAT', 3, 100, '3 V clock battery', '')
for i, p in enumerate((73, 75, 77, 79), 1): a('Control', f'LIGHT_{i}', 3, p, f'light {i} on the back', 'with resistor')
a('Service', 'DEBUG_TX', 1, 20, 'test pad', '3.3 V'); a('Service', 'DEBUG_RX', 1, 22, 'test pad', '3.3 V'); a('Service', 'RECOVERY', 1, 15, 'test pad, to ground for recovery', ''); a('Service', 'RESET_L', 1, 16, 'test pad', '1.8 V')
a('Service', 'USBC_P', 2, 90, 'USB-C on the back', 'USB pair, 90 ohm'); a('Service', 'USBC_N', 2, 92, 'USB-C on the back', 'USB pair, 90 ohm')
for g, net, to, r in (('Power', 'BAT+', 'battery plug > fuse > switch', 'wide copper'), ('Power', 'VBUS', 'USB-C > protection > charger', 'wide copper'), ('Power', 'BAT_NTC', 'heat sensor in the battery > charger', 'charging only 0 to 45 C'),
    ('Power', '5V', '5 V supply > cameras, lights', ''), ('Power', '3V8_LTE', 'own supply > 4G card', 'short peaks: big capacitors at the card'), ('Power', '3V3', '3.3 V supply > Wi-Fi card, microphones, sensors', ''),
    ('4G', 'SIM_CLK / DATA / RST / VCC', '4G card socket > SIM holder', 'short, protection at the holder'), ('Service', 'USB-C CC1 / CC2', 'USB-C > charging controller', '')): N.append([g, net, '', '', '', to, r])
# checks: every pin used once, both halves of a pair are the maker's P and N of the same line, camera lines on the right input
use = collections.Counter((n[2], n[3]) for n in N if n[2]); assert max(use.values()) == 1, use.most_common(3)
by = {n[1]: n for n in N}
for k, n in by.items():
    if k.endswith('_P'):
        m = by[k[:-1]+'N']; x, y = n[4].split('/')[0], m[4].split('/')[0]; assert len(x) == len(y) and [c for c in zip(x, y) if c[0] != c[1]] in ([('P', 'N')], [('P', 'M')]), (x, y)
        assert abs(n[3]-m[3]) == 2
    if k.startswith('CAM') and n[4].startswith('MIPI'): assert n[4].startswith('MIPI_CSI%d' % (k[3] == 'R')) and k[5:-2]+k[-1] in n[4], (k, n[4])
ground = [(int(c[3]), int(p)) for c in P for p, s in P[c].items() if s.startswith('GND')]
with open(H/'connections.csv', 'w', newline='') as f:
    w = csv.writer(f); w.writerow(['Group', 'Wire', 'Module connector', 'Pin', 'Name at FriendlyElec', 'Goes to', 'Rule']); w.writerows([[*n[:2], n[2] and 'CON%d' % n[2], *n[3:]] for n in N]); w.writerows([['Ground', 'GND', f'CON{c}', p, P[f'CON{c}'][str(p)], 'ground layer', 'own hole at every pin'] for c, p in ground])
wide = lambda i, dt=10, k=.048: (i/(k*dt**.44))**(1/.725)/1.378*.0254     # mm at 35 um copper on the outside (IPC-2221)
S = 5.2; X = lambda x: (x+32)*S; Y = lambda y: (79-y)*S
poly = lambda o: ' '.join(f'{X(x):.1f},{Y(y):.1f}' for x, y in o)
col = {'Cameras': '#F4AD32', 'Power': '#e25a1f', '4G and SIM': '#7fd1c1', 'Wi-Fi': '#b9a6ff', 'Sound': '#9ad36a', 'Control': '#fdf7f0'}
R = [('Cameras', 5, [(-12, -61), (-12, -45.5), (-1, -34.5), (-1, 6), (4.7, 6)]), ('Cameras', 5, [(8, -62), (1.8, -56), (1.8, 2), (4.7, 5)]), ('Power', 9, [(-6.5, 53), (-6.5, 47), (4.7, 38)]), ('Power', 6, [(-7, 65.6), (-7, 61)]), ('Power', 6, [(35, 49), (32, 54.5), (20, 57), (16, 64)]), ('Power', 5, [(13, 50), (13, -12), (22, -21)]),
     ('4G and SIM', 3, [(54.6, -1.5), (50, -6), (14, -42), (8, -42)]), ('4G and SIM', 3, [(-1.4, 64), (1.6, 61), (1.6, 20), (3.4, 17), (3.4, -20), (5, -23)]), ('Wi-Fi', 4, [(54.6, 44), (59, 48), (62, 55)]), ('Sound', 3, [(56.3, 2), (65, -7), (65, -57)]), ('Sound', 3, [(54.6, 0), (47, -7), (47, -47), (12, -54), (-19, -47)]), ('Control', 2, [(3, 66.5), (3, 46), (5, 44.6), (52.9, 44.6)]), ('Control', 2, [(9, 73), (9, 48), (11.5, 45.6), (52.9, 45.6)]), ('Control', 2, [(0, -59), (0.4, -56), (0.4, 8), (2.6, 11), (2.6, 24), (4.7, 24)])]
name = {'module': 'Computer module', 'wifi': 'Wi-Fi card', 'lte': '4G card', 'sim': 'SIM', 'usb': 'USB-C', 'fan': 'Fan', 'key': 'Button', 'lead': 'Battery'}
g = [f'<polygon points="{poly(B["outline"])}" fill="#14110f" stroke="#fdf7f0" stroke-width="2"/>'] + [f'<polygon points="{poly(c)}" fill="#0b0b0b" stroke="#fdf7f0" stroke-width="1.5"/>' for c in B['cut']]
for s in B['shapes']:
    big = s['n'] in ('Module', 'Wifi', 'LTE'); g.append(f'<polygon points="{poly(s["o"])}" fill="{"none" if big else "#3a332e"}" stroke="#8b8078" stroke-width="1.2" stroke-dasharray="{5 if big else 0}"/>')
for k, w, r in R: g.append(f'<polyline points="{poly(r)}" fill="none" stroke="{col[k]}" stroke-width="{w*1.3}" stroke-linejoin="round" stroke-linecap="round" opacity=".9"/>')
for x, y, d in B['holes']: g.append(f'<circle cx="{X(x)}" cy="{Y(y)}" r="{d/2*S}" fill="#0b0b0b" stroke="#fdf7f0"/>')
T = lambda x, y, t, a='middle': g.append(f'<text x="{X(x)}" y="{Y(y)}" fill="#fdf7f0" font-size="17" font-weight="650" text-anchor="{a}">{t}</text>')
T(31, 18, 'Computer module'); T(26, -25, '4G card'); T(45, 61, 'Wi-Fi card'); T(-13, 76.6, 'USB-C and SIM', 'end') if 0 else T(-31, 76.5, 'USB-C, SIM', 'start'); T(-31, 56, 'Battery', 'start'); T(-31, -75, 'Left camera', 'start'); T(23, -78, 'Right camera', 'start'); T(-31, -40, 'Mic', 'start'); T(68, -60, 'Mic', 'start')
W, HH = 107*S, 171*S; svg = f'<svg viewBox="0 0 {W} {HH}" xmlns="http://www.w3.org/2000/svg" font-family="Archivo,Arial,sans-serif">{"".join(g)}</svg>'
leg = ''.join(f'<span><i style="background:{c}"></i>{k}</span>' for k, c in col.items())
rows = ''.join(f'<tr><td>{n[1]}<td>{"CON%d.%s" % (n[2], n[3]) if n[2] else ""}<td>{n[4]}<td>{n[5]}<td>{n[6]}' for n in N if not (n[1] == 'VSYS' and n[3] > 1))
css = '@page{size:A4;margin:14mm}body{font:12px/1.38 Archivo,Arial,sans-serif;color:#111;margin:0}h1{font-size:25px;margin:0 0 4px}h2{font-size:15px;margin:12px 0 3px}p{margin:4px 0 8px}li{margin:3px 0}.b{background:#0b0b0b;border-radius:14px;padding:16px;color:#fdf7f0;text-align:center}.b svg{height:760px}.b span{margin:0 9px;white-space:nowrap}.b i{display:inline-block;width:18px;height:6px;border-radius:3px;margin-right:6px;vertical-align:middle}table{border-collapse:collapse;width:100%;font-size:10px}td,th{text-align:left;padding:2.5px 6px 2.5px 0;border-bottom:1px solid #ddd;vertical-align:top}.n{page-break-before:always}'
html = f'''<meta charset=utf8><style>{css}</style><h1>Hauk main board, revision A0: brief for the board designer</h1><p><b>Not for production.</b> Shape, places and connections are fixed as a proposal. The circuit diagram and the copper still have to be drawn and checked by an electronics engineer. Coloured lines show where the wiring runs, not real copper.</p><div class=b>{svg}<div>{leg}</div></div>
<div class=n><h2>What it is</h2><p>A carrier board for a ready-made computer module (FriendlyElec CM3588, RK3588, 4 GB, 64 GB). The module already holds the processor, memory and its power chips. Our board joins it to two cameras, 4G, Wi-Fi, two microphones, a fan, a button, four lights, a 4S battery and USB-C charging. Shape: hauk_board_outline.dxf, about 95 x 164 mm, 113 cm2, ten 2.7 mm holes.</p>
<h2>Main parts (starting points, the engineer confirms)</h2><ul><li>Module sockets: 4 x Hirose DF40HC(3.0)-100DS-0.4V(51), positions from FriendlyElec's DXF. Module 55 x 65 mm, 5 to 20 V, 20 W at most.</li><li>Charging: TI BQ25798 (1 to 4 cells) with a TI TPS25751 for USB-C. Never charge below 0 or above 45 C at the cell, in hardware, not only in software.</li><li>4G card: M.2 B socket. Wi-Fi card: M.2 E socket. SIM: push-push nano holder at the back edge.</li><li>Microphones: two digital I2S ones on small boards. Cameras: the sockets must follow the pin list of the camera that is finally chosen (today CAM415, IMX415). A swapped cable may never put 5 V on a data line.</li></ul>
<h2>Copper rules</h2><ul><li>Start with 4 layers, 1.6 mm: signals, ground, power, signals. FriendlyElec's own carrier with this module has 4 layers, 1.5 mm. Go to 6 if the camera and radio lines need it.</li><li>The ground layer stays whole under all camera, PCIe and USB pairs. Camera pairs change layers as little as possible, with ground holes beside every change. The factory calculates width and gap for the impedance from its real layers.</li><li>Length matching and maximum lengths: from Rockchip's RK3588 hardware design guide, not from this paper.</li><li>Power on the outside at 35 um copper, 10 C warmer (IPC-2221): 3 A at least {wide(3):.1f} mm, 5 A at least {wide(5):.1f} mm. Use areas, not lines. The battery line carries up to about 2 A at 12 V plus peaks; fuse and copper are sized for the worst case including charging.</li><li>Switching supplies stay away from the microphones, the antennas and the camera lines. No copper under antennas.</li><li>Test pads on every supply, the debug lines and recovery. Protection against static on USB-C, SIM, button and antennas.</li></ul>
<h2>Before the first five boards</h2><ol><li>Prototype V2 films and streams for a full match. Then camera, lens and 4G card are fixed.</li><li>Pin choice checked in Rockchip's pin tool and against FriendlyElec's circuit diagram (free on their wiki).</li><li>Circuit diagram checked by a second engineer. Layout checks without errors.</li><li>3D model of the filled board placed in our case: heights, plugs, screws, heatsink.</li></ol>
<h2>Before selling</h2><ol><li>Five boards: every voltage measured, both cameras together for 150 minutes, 4G upload, charging hot and cold, short circuit, button and safe stop.</li><li>Fix, second round of about 20 in real cases, outside in rain, sun and frost.</li><li>CE marking (radio, electrical noise, safety, RoHS), battery transport test UN 38.3 from the pack maker. A test lab says exactly what applies.</li><li>A test device for the factory: every board is powered, filmed with and given its number.</li></ol>
<h2>What the engineer must hand over</h2><p>Editable circuit diagram and layout (KiCad or Altium), Gerber and drill files, parts list with replacements, placement file, STEP model, layer and impedance sheet, test steps. All rights belong to us.</p></div>
<div class=n><h2>Wires ({len([n for n in N if n[2]])} module pins used, plus {len(ground)} ground pins)</h2><p>Pin numbers and names: FriendlyElec "CM3588 Pinout and Interfaces" V1.0. The full list with grounds is in connections.csv. VSYS is on CON1 pins 1 to 10.</p><table><tr><th>Wire<th>Pin<th>Name at the maker<th>Goes to<th>Rule</tr>{rows}</table></div>'''
(H/'brief.html').write_text(html); (H/'board.svg').write_text(svg)
print(len(N), 'wires,', len(ground), 'grounds', round(wide(3), 2), round(wide(5), 2))
