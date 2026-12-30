#!/bin/bash
# Makes the files a factory asks for out of hauk_board.kicad_pcb (needs KiCad 7): factory/
cd "$(dirname "$0")"; rm -rf factory; mkdir -p factory/gerbers; B=hauk_board.kicad_pcb
kicad-cli pcb export gerbers $B -o factory/gerbers/ -l F.Cu,In1.Cu,In2.Cu,B.Cu,F.Mask,B.Mask,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,Edge.Cuts >/dev/null
kicad-cli pcb export drill $B -o factory/gerbers/ --format excellon --excellon-separate-th >/dev/null
kicad-cli pcb export pos $B -o factory/positions.csv --format csv --units mm --side both >/dev/null
/usr/bin/python3 - <<'P'
import pcbnew as K, csv, collections
g = collections.defaultdict(list)
for f in K.LoadBoard('hauk_board.kicad_pcb').GetFootprints():
    if f.GetReference()[0] != 'H' and not f.GetReference().startswith('TP'): g[f.GetValue(), str(f.GetFPID().GetLibItemName()) or 'own'].append(f.GetReference())
w = csv.writer(open('factory/parts.csv', 'w')); w.writerow(['Places', 'Part', 'Footprint', 'How many'])
for (v, p), r in sorted(g.items(), key=lambda x: x[1][0]): w.writerow([' '.join(sorted(r)), v, p, len(r)])
P
ls factory factory/gerbers
