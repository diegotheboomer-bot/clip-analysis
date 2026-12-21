# ARC prototype • dimension register

Millimetres. **mfr** means published by the manufacturer. **calc** means derived. **assumed** means a design choice or trial envelope. **TODO: measure** means no verified purchased-part dimension. All untagged literals in the scripts are assumed construction geometry or numerical sampling settings. Never order from a placeholder. Part numbers are identifiers.

## Board

[mfr NanoPC-T6 LTS layout](https://wiki.friendlyelec.com/wiki/index.php/NanoPC-T6#Diagram,_Layout_and_Dimension) · [mfr LTS 2310 DXF](https://wiki.friendlyelec.com/wiki/images/0/08/NanoPC-T6_LTS_2310_DXF.zip) · [mfr labelled photo](https://wiki.friendlyelec.com/wiki/images/thumb/8/8c/NanoPC-T6LTS_Layout-L.jpg/1100px-NanoPC-T6LTS_Layout-L.jpg)

Top view, origin lower left with Ethernet along the upper edge. PCB 110 × 80 mfr. PCB[2] 1.6 owner input, TODO: measure. Origin in enclosure (−55,−41,58.9) assumed. HOLES at (3,3), (107,3), (3,57), (107,57) calc from DXF keepout centres, not hole dimensions. HOLE_R 1.6 assumed, TODO: measure bore, keepouts and usable holes. Outline simplifies edge tabs and small details. Check board revision.

| Group | XY centres relative to PCB, calc from rounded DXF outlines and layout | Trial height above or below PCB, assumed, TODO: measure |
|---|---|---|
| RK3588 | 41.26,36.74 | DIE_H 3.4 |
| Ethernet | 19.23 and 36.74 at 71.975 | RJ_H 14 |
| HDMI group | 51.21, 62.59, 73.99 at 71 | HDMI_H 14 |
| USB stacks | 88.47,74 and 68.28,7.32 | USB_H 16 |
| USB-C and SD | 85.27,4.02 and 103.27,44 | C_H 4 and 3 |
| DC | 102.34,76.35 | DC_H 11 |
| CSI outer and inner | 3.5 and 9.2 at 39.7 | FPC_H 3 |
| M-key 2280 and E-key 2230 below | sockets near 5.55,18.1 and 104.25,42.8 | DRIVE_H and CARD_H 5 each |

Plan rectangles in top() are simplified keepouts, not mating drawings. No verified vertical dimensions from the planar file. **TODO: measure** plug overhangs, underside components, headers, battery connector, cable exits and insertion access. CSI mouths both assumed toward −X on top. Verify latch motion and contact side before choosing flex. M-key extends +X and E-key −X underneath, per mfr layout. SSD and wireless nominal formats mfr, exact cards TODO. Sink 66 × 21 × 1.8 assumed, check electrical insulation. ANT 36 × 1 × 9 assumed per side on plastic beyond the lid footprint, TODO: measure ground clearances and coax.

## Camera and power

- [mfr Matrix CAM415](https://wiki.friendlyelec.com/wiki/index.php/Matrix_-_CAM415). IMX415, fixed M12, 32 × 32, 106.9° H / 56.9° V / 127.9° D, EFL 3.18, F1.61. CAM thickness 1.6, CAM_PITCH square 26, DEPTH pupil to PCB 17, barrel radius 8, PUPIL_R 1.6, FLAT_T 0.25 and rear-centre exit assumed, **TODO: measure** all, including STOCK length. The mechanical barrel is a keepout. Entrance pupil position needs optical confirmation.
- Ansmann 2447-3035-60. Owner listing, no verified product drawing or listing URL. PACK 71 × 74.5 × 37.5 assumed orientation. **TODO: confirm with datasheet/calipers** including sleeves, lead exit and swelling allowance. Assumed from brief 4S2P, BMS, 14.4 V, 5.2 Ah, 75.6 Wh. Voltage × capacity gives 74.88 Wh calc, check actual label. Nominal cradle clearance 1 per side, rear lead reserve 30 assumed. PowerLead and ThermistorLead are local routes only. Provide strain relief, padding, a restraint and independent temperature cutoff.
- Board DC 5–20 V and barrel 5.5 × 2.1 mfr, see board link. Validate supply transients, polarity and current. Use a pack-approved external charger, protected fused harness and a hardware charge/record interlock. No live charging. Piezo is a control input and needs a power latch circuit. These circuits and harnesses are not supplied.
- **TODO: measure** selected IP67 charge connector and optional sealed USB-C data bulkhead. Assumed PORT_R 8, CAP_R 11, depth 19. DataBlank closes the optional position in CAD. Verify recovery wiring before cutting. Piezo assumed radius 8 behind continuous aluminium, orange SWITCH_R 9. Adhesive ePTFE vent assumed radius 6 over radius 2 hole. Confirm supplier membrane area, water entry pressure and adhesive land.

## Sealing, metalwork and mounting

- [Parker ORD 5700, static face seal, chart 4-3](https://www.parker.com/content/dam/Parker-com/Literature/O-Ring-Division-Literature/ORD-5700.pdf). Liquid face gland mfr section 0.103 ±0.003 inch, depth 0.074–0.080 inch, width 0.136–0.142 inch. Assumed solid silicone CORD 2.62 nominal, depth GD 1.965 and WIDTH 3.55 at hard stops. Confirm splice, compound and tolerance. CAD cord is a compressed space marker, not a deformation model. Finish gland corners per handbook after coating. Squeeze must stay within the requested 20–30% including warpage.
- Windows assumed glass Ø34.8 × 2, bore Ø35.2, front clear Ø31.2, flat silicone annulus OD 34.8 ID 29.2 compressed from assumed 2 to 1.5 against retainer. Specify captive internal lock ring or thread and stop before manufacture. Insert from inside with cameras out. Exterior replacement would compromise the continuous front lip in this version. All retaining features, stock glass and gasket sizes **TODO: measure**.
- Assumed CNC 6061 lid, thickness 5 plus integral 24 × 24 × 14.5 post, 23 × 23 compressed pad. Screw pattern assumed M3 on blind inserts outside cord, bore Ø3.4 and bottom counterbore Ø6.4 × 3.5. Assumed screw grip to lid 75.9 and thread engagement 3.0. The blind pocket Ø4.4 × 3.4 leaves 1.6 roof (calc). Verify real insert depth, drill point, screw availability, creep and clamp load. Sleeve nominal radius 5 leaves 3.3 radial wall below the skirt around the through bore and 1.8 around the head (calc). Assumed single adhesive trim thickness 0.4 including adhesive. DXF in mm. Check flat seating around the tripod plate. M2.5 trial board and carrier screws, M2 camera screws and dowel envelopes. TODO: measure actual threads, heads, torque and screw grips. Pins need dedicated fits.
- SmallRig ball head and Arca plate **TODO: part and measure**. Assumed 1/4-20 blind insert with 6.4 depth envelope in 47 × 38 × 8 metal foot, hex anti-rotation. Model shows thread major bore, not thread detail. Specify captive shoulder and perimeter seal, verify plate contact and actual thread engagement. Four internal screw envelopes pull into the metal. Backing web under screw heads needs structural review. Tether hole assumed Ø6.4, proof-test both load paths. Mount (0,0) is an assumed balance target. Actual centre of gravity needs weighed components and a suspension check before pole use.

- Assumed window recess 1.0, front radial land 1.8 and printed flush paint allowance 0.12. Confirm coating, lens location and glass stock before ordering. Diameter includes a calculated tolerance-case radial margin above 1. Verify manufactured dimensions. Lead exit at assumed X +3 and antenna centres to Y +4 for boss and wall clearance. **TODO: measure** the harness and coax.

- **Assumed** pack centre Y +3, base Z 11.6. The millimetre below it is a pad allowance, not a restraint. The 3 mm gap to the drive sink needs thermal validation. Use the actual insulated pack dimensions.
- **Assumed** solid stepped studs under the two PCB holes nearest the M.2 sockets. Each has an 8 mm shoulder with a flat 1.6 mm from the axis facing its socket. Orient and lock the flat before placing the board. The CAD shows a simplified head and thread envelope. **TODO: measure** shoulder contact, anti-rotation, screw seating and available stock. Check the shallow mount screw heads and blind insert depths before ordering.
