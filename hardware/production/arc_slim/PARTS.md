# Real parts inside the slim case

**To buy: use [SHOPPING.md](SHOPPING.md)** (every part, link, price and total). This page explains sizes, wiring and what is not proven.

Every part in `model.py` is drawn at the size of a part you can buy. Prices checked December 2026, without VAT or postage unless noted. "Drawing" = size from the maker. "Listing" = size from a shop page. "Allowance" = no exact size found, so extra space is kept. **Nothing has been measured on a real part yet.**

## Board and storage

|Part|What to buy|Why|Price|
|---|---|---|---|
|Main board|[FriendlyElec NanoPC-T6 LTS](https://www.friendlyelec.com/index.php?route=product/product&product_id=292), **4 GB** + 64 GB storage, bare board|Two camera ports, video encoder and AI chip on one board. 8 GB costs US$90 more. Our estimate is about 2 GB in use, not measured. Memory cannot be added later|US$179|
|Wi-Fi card|RTL8822CE, option on the same page|The card the maker supports. Its aerial plugs are MHF4, same as our aerials|US$7.90|
|Bench adapter|12 V 4 A, same page|For testing without the battery|US$10|

**No SSD (24 Dec).** The board has 64 GB built in. Both cameras at 16 Mbit/s each plus the follow cam at 6 make 17 GB an hour, so about 3 hours fit beside the system (its size is not measured yet): one match. The page refuses to start a recording with less than 10 minutes of room. Follow cam goes live to YouTube, the files go to the cloud over Wi-Fi afterwards. When the next match does not fit, the camera removes the oldest matches that have arrived. The upload is written (`pitchcam/upload.py`) and tested on a PC, not on this board. For two matches in a day add a 256 GB microSD card in the board's own slot, before closing the case. The SSD socket on the board stays free (`USE_SSD` in `model.py` draws one again).

There is **no 4G slot** that we can confirm on the LTS board. Live needs a phone hotspot or club Wi-Fi. A 4G USB stick would be the next step; no room is drawn for one.

## Power and controls

|Part|What to buy|Size in the model|Size from|Price|
|---|---|---|---|---|
|Power button|[SparkFun 16 mm, latching, white ring](https://www.ptrobotics.com/push-button/6582-metal-pushbutton-latching-16mm-branco.html) ([drawing](http://cdn.sparkfun.com/datasheets/Components/Switches/com-11966.pdf)), stays in when pressed, IP65, stainless steel, ring on 5 to 12 V, contacts 3 A at 250 V AC, no DC figure given. Replaces the Adafruit 917 (sold out at the shop on the list; it fits the same hole and wiring)|16 hole, head 18, about 36 long with its pins, head included. The drawing keeps 37 below the lid|Drawing|EUR 9.84|
|USB-C socket|[Adafruit 6069](https://www.digikey.pt/en/products/detail/adafruit-industries-llc/6069/25897275) ([drawing](https://cdn-shop.adafruit.com/product-files/6069/P6069+PCM-0726_TYPE_C___________F-M_L300MM.pdf)): M12 thread, rubber ring, nut, screw cap, 300 mm cable with a USB-C plug. Goes in from inside, before the computer board. No IP rating given: silicone round the ring, cap on in the rain. The cap sticks out about 17 mm|Hole 12.4 with a flat, collar 18 x 6, tail 10|Drawing|EUR 5.09 with VAT|
|Charging board|[IP2368 board, 4S, 16.8 V](https://www.amazon.es/dp/B0DZGYGGKF). USB-C in, battery on BT+ and BT-. Takes 5 to 20 V from the charger and makes the 16.8 V|48 x 33.9, coil and capacitors 8.2 high|Seller's pictures: **measure it**|not seen, about EUR 15|
|Fuse holder and 5 A fuse|[MPD BF353](https://www.digikey.pt/en/products/detail/mpd-memory-protection-devices/BF353/8119223), wires already on it, takes a car fuse|24 x 17 x 22 for the body|**Allowance: measure it**|EUR 4.67 with VAT|
|Heat cut-out on the battery|[Limitor LIM-P-82-60](https://www.reichelt.com/de/en/shop/product/temperature_limiter_60_c_nc_250_v_-351657), 60 C +-5, normally closed, resets by itself, 2.5 A at 250 V AC (no DC figure), VDE. Enough for the about 1 to 2 A of this camera, not for a much stronger load. Alternative: KSD9700, 5 A, 20 x 7.5 x 3.8|14.5 x 8 x 3.6|Maker's sheet|EUR 2.11|
|Lever connectors|WAGO 221: [2-way](https://www.digikey.pt/en/products/detail/wago-corporation/221-412/13175703) x 4 (1 spare), [3-way](https://www.digikey.pt/en/products/detail/wago-corporation/221-413/13549610) x 4|13.1 or 18.7 wide x 18.6 x 8.4|Drawing|EUR 6.24 with VAT|
|Battery|Ansmann 2447-3035-60, 75 Wh|71 x 74.5 x 37.5|Drawing|EUR 80.00 with 23 % VAT|
|Charger|A normal USB-C phone charger, 20 to 30 W: about 1.2 to 1.7 A into the battery, full in roughly 3 to 4 hours|Outside|-|owned?|
|Plug into the board|[Tensility 10-01063](https://www.digikey.pt/en/products/detail/tensility-international-corp/10-01063/3507711), wires already on it|10.8 x 45 with its strain relief|Allowance|EUR 5.60 with VAT|

## Cameras, sound, radio

|Part|What to buy|Size in the model|Size from|Price|
|---|---|---|---|---|
|2 cameras|FriendlyElec CAM415|32 x 32 board, 28 hole pitch, drawn 23.3 from board to front of the new lens|Maker's STEP file|US$41 each|
|2 low-light lenses|2.8 mm **F1.0**, M12 x 0.5, 1/2.7", 650 nm infrared filter, replace the CAM415 lens|Head 16.8 across, 22.5 long to the sensor|[Shop page](https://www.camemaker.com/shop/cm-lens-10640-lens-2-8mm-f-1-0-1-2-7-m12-board-lens-camemake-3070) for one such lens|about US$25 each|
|2 lens washers|Black EVA foam, 1.5 mm, cut to 34 mm outside and 16 mm hole, stretched over the lens. Hides the inside|34 x 1.5|Cut to size|about EUR 2|
|Left camera cable|[Wurth 687730200002](https://www.digikey.fi/en/products/detail/w%C3%BCrth-elektronik/687730200002/2811316): 30-way, 0.5 mm, **200 mm**, contacts on **opposite** sides. The near-identical 687**6**30200002 has them on the same side: wrong|16 wide, drawn at 193 mm|Listing|about EUR 2.55|
|Right camera cable|[Wurth 687730100002](https://www.digikey.fr/fr/products/detail/w%C3%BCrth-elektronik/687730100002/4573449): same, **100 mm**. A longer one leaves spare cable under the lid|16 wide, drawn at 99 mm|Listing|GBP 2.85|
|Microphone|[Soberton EM4015LW](https://www.digikey.pt/en/products/detail/soberton-inc/EM4015LW-38C10NF/7069647) on an [Adafruit 261](https://www.digikey.pt/en/products/detail/adafruit-industries-llc/261/5353586) lead, into the MIC socket of the board. One, behind the left side of the front|4 x 1.5|Drawing|EUR 3.38 with VAT|
|2 aerials|[Molex 2042811200](https://www.digikey.pt/en/products/detail/molex/2042811200/8020428), stick-on, 200 mm cable, MHF4L plug|Drawn as 45 x 7 x 0.1|Drawing|EUR 4.32 each with VAT|
|40-pin plug on the board|Ribbon cable for the Raspberry Pi, one end cut off; two of its wires are used (pin 2 = 5 V, pin 6 = minus)|51 x 6.6, 11 high|Allowance|EUR 2.41|
|Fan|[NMB 06015VE-24P-CT-00](https://www.digikey.pt/en/products/detail/nmb-technologies-corporation/06015VE-24P-CT-00/15214706), 24 V, works from 10 to 27.6 V, 0.07 A. **Waterproof (IP68/IP69K)**, ball bearings, 36.5 dB at 24 V. Not the 12P: that one takes 13.8 V at most, a full battery gives 16.8 V|60 x 60 x 15, holes 50 apart|[Data sheet](https://nmbtc.com/wp-content/uploads/parts/documents/06015VE%20data%20sheet.pdf)|EUR 22.76 with VAT|
|Heatsink|FriendlyElec T6HS|8 high|**Estimated from a photo**|US$2|

## Printed pieces, screws and gluing

- **Filament:** white ASA for everything, about 0.45 kg before supports. The black and orange pieces are printed in the same white and painted, or printed in coloured ASA.
- **Tripod thread:** bought brass insert, [ruthex 1/4"-20, 12.7 mm long](https://www.reichelt.com/de/en/shop/product/3d_printing_threaded_inserts_1_4_x12_7_pack_of_20-332222), 8.7 mm knurl in an 8.0 mm hole. It goes in **from inside**, with a soldering iron, down onto a 0.8 mm ledge, so the tripod screw pulls it against solid plastic and can never pull it out. Put a blob of silicone over its top end: it is the one hole in the floor that leads inside. **There is no custom metal part any more.**
- **Lid:** 9 brass inserts, [Adafruit 4256, M3 x 3.0](https://www.adafruit.com/product/4256) (4.5 mm knurl [by one shop](https://core-electronics.com.au/brass-heat-set-inserts-for-plastic-m3-x-3mm-50-pack.html), 4.0 mm hole), and 9 cap screws M3 x 55 from below ([Accu SSC-M3-55-A2](https://accu-components.com/us/metric-cap-head-screws/10638-SSC-M3-55-A2) is one by name). 50 is too short, 60 too long.
- **Other screws**, straight into the plastic: fan 4 x M3 x 20, camera holder 2 x M3 x 8, board 2 x M2.5 x 8 and 2 x M2.5 x 16 (the long ones go in the two corners with a raised spacer, on one diagonal). An M3 head on the board would touch the 40-pin plug. Cameras 6 x M2 x 6, three each: the fourth corner sits behind the middle post. The printed board spacers are gone.
- **No ring under the case:** the nine lid screws sit 0.1 mm deep in their holes underneath and stay visible from below. Printed instead of bought: black rings round the lenses. Still soft and bought, because hard plastic cannot do it: silicone cord in the lid, foam strips on the air walls, silicone round the glass.
- **Microphone hole:** 1.2 mm, in front of the microphone, which sits glued in its own pocket and closes the hole.
- **Foam:** [black EPDM tape, 10 x 3 mm](https://de.rs-online.com/web/p/schaumstoff-klebebander/6191720). Inner walls 1 layer, over the network socket and other plugs 2 to 5 layers, battery 3 layers. One 10 m roll does it all.
- **Windows:** two flat mineral watch glasses, 34.8 x 2.0 mm ([Masar](https://masar-shop.com/en/products/verre-de-montre-premium-plat-cristal-mineral-rond-epaisseur-2-0mm-2mm-watch-glass), EUR 8.95 each), set in black neutral-cure silicone. Not the vinegar-smelling kind: it attacks electronics.
- **Test slice** (PrusaSlicer, 0.4 mm nozzle, 0.2 mm layers, 4 walls, 40% fill, supports): every piece slices without errors. Body 296 g and 26.5 h, lid 93 g and 5.5 h, everything else about 65 g and 6 h. Nothing has been printed yet.

## Cameras are mounted upside down

Turn both cameras so the cable leaves at the **top**, and turn the picture in software. With the cable leaving at the bottom, pin 1 of the camera would meet pin 30 of the board, and pins 1 and 2 carry 5 V. Read from the photos in FriendlyElec's [connection guide](https://wiki.friendlyelec.com/wiki/images/6/64/CAM415_howto.pdf), which show the T6 Plus board. **Before the first power-up, check with a meter that pin 1 reaches pin 1.**

Both cables are drawn at their full length. The spare hangs in a loop behind each camera, so nothing is folded or pressed by the lid. Room between cable and lid: 1.4 mm at the tightest point. Right camera goes to socket CSI1, left to CSI0. **Not confirmed:** how long the stiff end of the Wurth cable is (3.6 mm drawn outside the plug).

## How it is wired

![Wiring](images/wiring.png)

**8 solder joints**, all at the table: 4 on the button, 2 on the microphone, 2 on the charging board. **One small circuit board**, for USB-C charging. The pins of the button are 1.7 mm wide, too narrow for common push-on plugs, so its wires are soldered.

- Battery + -> fuse -> heat cut-out -> LIVE. The charging board joins at LIVE, so it charges with the camera off.
- The board accepts 5 to 20 V, so the 11 to 16.8 V battery feeds it directly. The battery allows 5.2 A; the camera uses about 1 A.
- LIVE -> button (C to NO) -> ON -> main board. Pressed in: power. Pressed out: none.
- **Jumper J2 on the board must be on:** in the circuit diagram (page 15) it passes the first rise of the supply to the power chip, which starts the board without its own power button. Read from the diagram: test it on the table before closing the case, the board's own power button is inside.
- **First start:** the system goes on with a microSD card of 8 GB or more ([maker's page](https://wiki.friendlyelec.com/wiki/index.php/NanoPC-T6)).
- **The fan runs straight on the battery:** red to ON, black to 5 V MINUS (joined to battery minus through the board), white (speed signal) unused. It turns whenever the button is in, faster with a full battery.
- The button ring runs on the board's own 5 V (header pins 2 and 6). In the [board's circuit diagram](https://wiki.friendlyelec.com/wiki/images/4/44/NanoPC-T6_LTS_2310_SCH.pdf), page 20, that 5 V is enabled by a supply that goes off at shutdown, so the ring goes dark when it is safe to press the button out. Read from the diagram, not tried.
- Switch off on the phone page first: it stops, saves and shuts down. Pressing the button out in the middle of a match cuts the power at once; the last part of the recording can be lost.
- **Left out to keep it simple (24 Dec 2026):** the Pololu 2809 switch board (switches off by itself after saving, a knock cannot stop a match) and the Pololu 2834 12 V converter. The 3D files still show their place, so the 2809 can go in later: about EUR 10 plus postage, a button that springs back (Adafruit 558, same hole) and 5 more joints. The software for it is there (`pitchcam/box.py`). The final product has this on its own board.
- If the battery gets hot, the cut-out disconnects it at 60 C. It does **not** guard the 45 C limit for charging: do not charge in the sun. If the chip gets hot, the board shuts itself down.
- **To check on the bench before closing the case:** charge current (no limit found for this pack; with a 30 W charger about 1.7 A, under 1 A per cell string), that the battery stops at 16.8 V, that the board starts by itself when the button is pressed in, that the ring goes dark after "Save and switch off", shutdown on heat, and that the socket still charges after a cut-out reset.
- **USB-C charging (24 Dec, owner's wish):** the board asks the charger what it can give and charges with that. Left as sold it takes up to 100 W, about 5 A: more than we know the battery allows, and more than the 2.5 A of the heat cut-out. **So use a 20 to 30 W charger**, or have the current resistor on the board changed for a lower limit.
- **Battery temperature while charging:** the chip can watch it with a sensor, but we could not see whether this board has a place for one. Look when it arrives. Until then do not charge in the sun or below 0 C.

## Measure when the parts arrive

Heatsink height, 40-pin plug height, length of the power plug (45 mm of room), heat cut-out size, and pin 1 to pin 1 on both camera cables.

## Low-light lens: in the model, but a second order

**The first build uses the lens that comes with the CAM415** (F1.61, 3.18 mm, 107 degrees wide, infrared filter built in, from a [reseller's page](https://www.fabtolab.com/farm-4k-mipi-camera-cam415)). The two pictures then overlap about 19 degrees. It sits 1 mm deeper behind the window than the F1.0 one: it needs 13.9 of the 15.6 mm the window has as drawn, 16.7 if every tolerance goes the wrong way, so in the worst case the outermost corners get a little dark. Two or three M2 washers under each camera screw bring it forward again. Cut the hole in the foam washer to 12 mm instead of 16.

Why not order the F1.0 lens now: the shop page for the one in the model shows no price and answers filter and thread only on request (24 Dec 2026). [Towin](https://www.towinlens.com/product/wide-angle-lens-s02812711010f) makes a fitting one, on request too.

The owner wants the prototype good at night too, so the CAM415 gets the F1.0 lens. The cameras moved back 1 mm, the lens head is drawn 16.8 mm wide, the cables were re-routed and the lid pockets are 1.7 mm deep. All fit checks pass. The window needs 15.5 mm of the 15.6 mm there is, for an estimated 131 degree corner-to-corner view.

Not proven: sharpness (5 MP lens on an 8 MP sensor), focus reach and room behind the lens (3.26 mm optical back focus), whether the stock lens is glued, and the real view (109 to 114 degrees wide, estimated). It is a fisheye-type lens, so the stitching needs a new calibration. The airflow was not run again; the lens makes no heat.

## Night camera options compared

The CAM415 is the weak part under floodlights. Light per pixel, from pixel size and lens opening only, CAM415 = 1:

|Camera|Pixel, lens|Light|
|---|---|---|
|CAM415 (in the model)|1.45 um, F1.61|1|
|**CAM415 with an F1.0 lens screwed in (cheapest fix)**|1.45 um, F1.0|**2.6**|
|Waveshare IMX678 USB, US$65|2.0 um, F2.4|0.9|
|Likely Veo sensor, lens opening unknown|2.0 um, F1.6 to F2.0|1.9 to 1.2|
|**ELP IMX678 USB 3, F1.0 2.8 mm 110 degree lens**|2.0 um, F1.0|**4.9**|

Against the camera we use today (Raspberry Pi Camera Module 3 Wide, 1.4 um, F2.2) the CAM415 gets about 2 times the light per pixel, with the F1.0 lens about 5 times. Rough sum for dim floodlights (75 lux, 1/100 s, grass, before any software noise reduction): signal to noise about 6 for the Pi, 8 to 9 for the CAM415, 14 with the F1.0 lens. So grainy, not black. Not measured: we have no night footage yet. **Free test first: film one floodlit training with the Pi rig; the CAM415 should do better.** Faster movement needs a short shutter, so limit it at night (not in the live software yet).

- [ELP-U3CAM4K60-KF1L28](https://www.webcamerausb.com/elp-4k-imx678-usb30-camera-60fps-2160p-30-type-c-uvc-100-no-distortion-m12-lens-industrial-camera-for-machine-vision-inspection-p-571.html), page price US$97.76 for the default lens; price of the F1.0 lens version not confirmed. 4K at 60 fps as MJPEG. Works as a normal USB camera, no driver.
- [A version with H.264](https://www.elpcctv.com/elp-118-sony-imx678-sensor-4k-usb30-hdmi-camera-module-with-m16-low-light-28mm-lens-p-643.html) exists; price not shown.
- Against it: about 49 mm deep (CAM415: 23), so the front of the case must change. No sync between the two cameras. Two 4K 30 fps MJPEG streams use about 88% of the board's JPEG decoder (560 to 580 Mpixel/s). Very bright lenses are often softer.
- **Test one at a floodlit match on a laptop before changing the case.**

**Cheapest fix, preferred for the prototype:** keep the CAM415 (M12 x 0.5 lens thread) and fit a 2.8 mm F1.0 M12 lens, about US$25 on [eBay](https://www.ebay.com/itm/155411872840). Seen in search results only: that listing says 5 MP, so it may be soft at 4K. Not confirmed: real view (another seller says 110 degrees), lens size against the window, infrared filter, and whether the stock lens is glued in.

Cheap test on the Raspberry Pi we own: [Arducam IMX415 with an F1.0 lens](https://www.arducam.com/imx415-mipi-camera-module-for-rpi-arducam-opensource-camera.html), US$39.99, same sensor, 88 degrees wide. It is too narrow for the final camera and not made for the NanoPC board.

**Brightest cheap camera found, but it does not plug in:** [M5Stack SC850SL](https://shop.m5stack.com/products/camera-module-8mp-for-llm630-kit-sc850sl), US$32.90, 1/1.8", 2.0 um, 4K. Its lens code YT10151 is sold elsewhere as [F1.0](https://www.camemaker.com/shop/cm-lens-10151-lens-4mm-f-1-0-1-1-8-m16-board-lens-camemake-2582), so about 4.9 on the light table (calculated; M5Stack does not state the F-number).
- For it: the board maker's 6.1 kernel has an `sc850sl` driver at 4K 30 fps (not switched on in `nanopi6_linux_defconfig`), and Rockchip's own RK3588 AI box board file uses this sensor with 4 lanes.
- **Never connect it straight to the NanoPC-T6.** Both have 30 pins, but pin 6 is 1.8 V on the board and ground on the camera, and the data pins are in another order. The camera also needs 1.2 V and 2.8 V, which that socket does not give. It needs a small adapter board (not designed or priced).
- No public picture-tuning file for this sensor on RK3588 was found.
- The lens sees 93 degrees (CAM415: 107) and the camera is 33.9 mm on its longest side, so the case and coverage would change.
- Good candidate for the final product, where the camera connection is our own board anyway.

8 MP F1.0 lenses for the CAM415: found at 4 mm (about 88 degrees, too narrow). A 2.8 mm 8 MP F1.0 one is listed by one shop in Bangladesh; no size or price seen.
