# Real parts inside the slim case

**To buy: use [SHOPPING.md](SHOPPING.md)** (every part, link, price and total). This page explains sizes, wiring and what is not proven.

Every part in `model.py` is drawn at the size of a part you can buy. Prices checked December 2026, without VAT or postage unless noted. "Drawing" = size from the maker. "Listing" = size from a shop page. "Allowance" = no exact size found, so extra space is kept. **Nothing has been measured on a real part yet.**

## Board and storage

|Part|What to buy|Why|Price|
|---|---|---|---|
|Main board|[FriendlyElec NanoPC-T6 LTS](https://www.friendlyelec.com/index.php?route=product/product&product_id=292), **4 GB** + 64 GB storage, bare board|Two camera ports, video encoder and AI chip on one board. 8 GB costs US$90 more. Our estimate is about 2 GB in use, not measured. Memory cannot be added later|US$179|
|Wi-Fi card|RTL8822CE, option on the same page|The card the maker supports. Its aerial plugs are MHF4, same as our aerials|US$7.90|
|Bench adapter|12 V 4 A, same page|For testing without the battery|US$10|

**No SSD (24 Dec).** The board has 64 GB built in. Both cameras at 25 Mbit/s each plus the follow cam at 6 make 25 GB an hour, so about 2 hours fit beside the system (its size is not measured yet): one match. The page refuses to start a recording with less than 10 minutes of room. Follow cam goes live to YouTube, the files go to the cloud over Wi-Fi afterwards and are deleted from the camera once they have arrived. **The upload is not written yet.** For two matches in a day add a 256 GB microSD card in the board's own slot, before closing the case. The SSD socket on the board stays free (`USE_SSD` in `model.py` draws one again).

There is **no 4G slot** that we can confirm on the LTS board. Live needs a phone hotspot or club Wi-Fi. A 4G USB stick would be the next step; no room is drawn for one.

## Power and controls

|Part|What to buy|Size in the model|Size from|Price|
|---|---|---|---|---|
|Power button|[EAO 82-4151.1123](https://ie.rs-online.com/web/p/push-button-switches/2478762) (12 V blue ring; the link is the 24 V twin, .1124). 16 mm steel, IP67, push to make|Head 18 x 2 on top; 16 hole; 37 deep under the lid (its deepest version; this one is 32.5)|Drawing|EUR 18.80|
|Charge socket|[Tensility 54-00526](https://www.digikey.com.br/en/products/detail/tensility-international-corp/54-00526/27685459), 5.5 x 2.1 mm, IP67, 7.5 A|Flange 20 x 2.5; 13.9 hole with two flats; 17.6 long with nut|Drawing|US$7.64|
|Socket cap|Silicone cap for a 5.5 mm jack|Outside, not drawn|-|about EUR 1|
|On/off switch board|[Pololu 2809](https://www.pololu.com/product/2809), 4.5-32 V|15.2 x 17.8 x 3|Drawing|US$4.95|
|12 V converter (fan, button light)|[Pololu 2834](https://www.pololu.com/product/2834), 1 A. Fan and light need about 0.15 A|Part is 12.7 x 17.8 x 3.6; the drawing keeps the larger 17.8 x 17.8 x 8 space|Shop page|US$12.95|
|Fuse holder and 5 A fuse|[Littelfuse 0FHM0003ZXJT-F5](https://www.farnell.com/datasheets/3185899.pdf), sealed|56 long, 17 x 22|Drawing|about EUR 6, stock not confirmed|
|Heat cut-out on the battery|KSD9700, 60 C, normally closed, 5 A|20 x 7.5 x 3.8|Listing (they vary)|EUR 1.22|
|Ground connector|WAGO 221-415|30 x 18.6 x 8.4|Drawing|EUR 0.80 with VAT|
|Battery|Ansmann 2447-3035-60, 75 Wh|71 x 74.5 x 37.5|Drawing|EUR 77.40 with VAT|
|Charger|[Fuyuang 16.8 V, 5.5 x 2.1 mm plug](https://www.akkuteile.de/en/fuyuang-14-4v-14-8v-16-8v-li-ion-charger-4s-dc-plug-5-5mm-2-1mm_400614_2360)|Outside|-|about EUR 25|
|Plug into the board|[Solder plug 5.5 x 2.1 mm](https://www.berrybase.de/dc-stecker-hohlstecker-5-5x2-1mm-mit-knickschutz-loetmontage) with strain relief|10.8 x 45 with its strain relief|Allowance|EUR 0.30 with VAT|
|Button in-line plug|4-way JST-SM pair, so the lid comes off|30 x 9 x 11|Allowance|about EUR 2|

## Cameras, sound, radio

|Part|What to buy|Size in the model|Size from|Price|
|---|---|---|---|---|
|2 cameras|FriendlyElec CAM415|32 x 32 board, 28 hole pitch, drawn 23.3 from board to front of the new lens|Maker's STEP file|US$41 each|
|2 low-light lenses|2.8 mm **F1.0**, M12 x 0.5, 1/2.7", 650 nm infrared filter, replace the CAM415 lens|Head 16.8 across, 22.5 long to the sensor|[Shop page](https://www.camemaker.com/shop/cm-lens-10640-lens-2-8mm-f-1-0-1-2-7-m12-board-lens-camemake-3070) for one such lens|about US$25 each|
|2 lens washers|Black EVA foam, 1.5 mm, cut to 34 mm outside and 16 mm hole, stretched over the lens. Hides the inside|34 x 1.5|Cut to size|about EUR 2|
|Left camera cable|[Wurth 687730200002](https://www.digikey.fi/en/products/detail/w%C3%BCrth-elektronik/687730200002/2811316): 30-way, 0.5 mm, **200 mm**, contacts on **opposite** sides. The near-identical 687**6**30200002 has them on the same side: wrong|16 wide, drawn at 193 mm|Listing|about EUR 2.55|
|Right camera cable|[Wurth 687730100002](https://www.digikey.fr/fr/products/detail/w%C3%BCrth-elektronik/687730100002/4573449): same, **100 mm**. A longer one leaves spare cable under the lid|16 wide, drawn at 99 mm|Listing|GBP 2.85|
|2 microphones|[Adafruit 3421](https://www.adafruit.com/product/3421), 3.3 V, both on one set of board pins|16.7 x 12.7 x 1.8|Drawing|US$6.95 each|
|2 aerials|Right: [Linx ANT-W63-FPC-LH100M4](https://www.digikey.ie/en/products/detail/te-connectivity-linx/ANT-W63-FPC-LH100M4/16629901), 100 mm cable. Left: the 200 mm one is out of stock (9 weeks), so any stick-on laptop Wi-Fi aerial with an **MHF4** plug and 20 to 30 cm of cable|45 x 7 x 0.1, stick-on|Drawing (right)|EUR 2.83; left about EUR 10|
|40-pin plug on the board|2 x 20 ribbon (IDC) plug|51 x 6.6, 11 high|Allowance|about EUR 2|
|Fan|[Sunon GF60151B6](https://www.digikey.nl/en/products/detail/sunon-fans/GF60151B6-1E00U-AE9/20195614), 12 V (runs from 4.5 to 13.8 V), IP68|60 x 60 x 15|Drawing|EUR 28.45 with VAT|
|Heatsink|FriendlyElec T6HS|8 high|**Estimated from a photo**|US$2|

## Printed pieces, screws and gluing

- **Filament:** white ASA for everything, about 0.45 kg before supports. The black and orange pieces are printed in the same white and painted, or printed in coloured ASA.
- **Tripod thread:** bought brass insert, [ruthex 1/4"-20, 12.7 mm long](https://www.3djake.de/ruthex/gewindeeinsatz-1-4-20-stueck), 8.7 mm knurl in an 8.0 mm hole. It goes in **from inside**, with a soldering iron, down onto a 0.8 mm ledge, so the tripod screw pulls it against solid plastic and can never pull it out. Put a blob of silicone over its top end: it is the one hole in the floor that leads inside. **There is no custom metal part any more.**
- **Lid:** 9 brass inserts, [CNC Kitchen M3 x 3.0 short](https://cnckitchen.store/products/heat-set-insert-m3-x-3-short-version-100-pieces) (4.0 mm hole), and 9 cap screws M3 x 55 from below.
- **Other screws**, straight into the plastic: fan 4 x M3 x 18, camera holder 2 x M3 x 8, board 2 x M2.5 x 8 and 2 x M2.5 x 16. The two long ones pass a printed 8 mm spacer, flat side towards the slot. An M3 head on the board would touch the 40-pin plug. Cameras 8 x M2 x 6.
- **Ring under the case:** 1 mm black self-adhesive rubber, cut with the 1:1 paper template (`FootTrim.dxf` is the same outline). It hides the nine lid screws. Drawn 0.4 mm thick, so the case ends up 0.6 mm taller.
- **Microphone holes:** a waterproof acoustic vent sticker, about 6 mm, behind each 1.2 mm hole.
- **Foam:** [black EPDM tape, 10 x 3 mm](https://de.rs-online.com/web/p/schaumstoff-klebebander/6191720). Inner walls 1 layer, over the network socket and other plugs 2 to 5 layers, battery 3 layers. One 10 m roll does it all.
- **Windows:** two flat mineral watch glasses, 34.8 x 2.0 mm ([Masar](https://masar-shop.com/en/collections/flat-watch-glass), EUR 8.95 each, check the size is in stock), set in black neutral-cure silicone. Not the vinegar-smelling kind: it attacks electronics.
- **Test slice** (PrusaSlicer, 0.4 mm nozzle, 0.2 mm layers, 4 walls, 40% fill, supports): every piece slices without errors. Body 296 g and 26.5 h, lid 93 g and 5.5 h, everything else about 65 g and 6 h. Nothing has been printed yet.

## Cameras are mounted upside down

Turn both cameras so the cable leaves at the **top**, and turn the picture in software. With the cable leaving at the bottom, pin 1 of the camera would meet pin 30 of the board, and pins 1 and 2 carry 5 V. Read from the photos in FriendlyElec's [connection guide](https://wiki.friendlyelec.com/wiki/images/6/64/CAM415_howto.pdf), which show the T6 Plus board. **Before the first power-up, check with a meter that pin 1 reaches pin 1.**

Both cables are drawn at their full length. The spare hangs in a loop behind each camera, so nothing is folded or pressed by the lid. Room between cable and lid: 1.4 mm at the tightest point. Right camera goes to socket CSI1, left to CSI0. **Not confirmed:** how long the stiff end of the Wurth cable is (3.6 mm drawn outside the plug).

## How it is wired

- Battery + -> heat cut-out -> fuse -> switch board. The charge socket joins on the battery side of the switch board, so it charges with the camera off.
- The board accepts 5 to 20 V, so the 11 to 16.8 V battery feeds it directly. The battery allows 5.2 A; the camera uses about 1 A.
- Switch board -> main board and the 12 V converter -> fan and button light. All grounds meet in the WAGO.
- **Button:** wire it from pin A of the switch board to **ground**, which can only turn it on. Do not wire it from A to B: then a second press cuts the power in the middle of a recording.
- While on, the same press also reaches the main board through one diode. Software then stops recording, saves, and turns the switch board off with a pulse on its OFF pin.
- If the battery gets hot, the cut-out disconnects it. If the chip gets hot, the board shuts itself down.
- **To check on the bench before closing the case:** charge current (Ansmann does not publish a limit; the charger gives up to 2 A), button logic, shutdown on heat, and that the socket still charges after a cut-out reset. The software for the button is not written yet.
- **Never plug a 19 V laptop charger into the socket.** It fits, and it is too much for the battery. Label the charger.

## Measure when the parts arrive

Heatsink height, 40-pin plug height, length of the power plug (45 mm of room), KSD9700 size, and pin 1 to pin 1 on both camera cables.

## Low-light lens: now in the model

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
