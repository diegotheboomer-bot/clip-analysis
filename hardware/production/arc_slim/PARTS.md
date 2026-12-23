# Real parts inside the slim case

Every part in `model.py` is drawn at the size of a part you can buy. Prices checked December 2026, without VAT or postage unless noted. "Drawing" = size from the maker. "Listing" = size from a shop page. "Allowance" = no exact size found, so extra space is kept. **Nothing has been measured on a real part yet.**

## Board and storage

|Part|What to buy|Why|Price|
|---|---|---|---|
|Main board|[FriendlyElec NanoPC-T6 LTS](https://www.friendlyelec.com/index.php?route=product/product&product_id=292), **4 GB** + 64 GB storage, bare board|Two camera ports, video encoder and AI chip on one board. 8 GB costs US$90 more. Our estimate is about 2 GB in use, not measured. Memory cannot be added later|US$179|
|Wi-Fi card|RTL8822CE, option on the same page|The card the maker supports. Its aerial plugs are MHF4, same as our aerials|US$7.90|
|SSD: **left out** (24 Dec), only if the built-in storage proves too small|Any brand-name 250 GB M.2 2280 NVMe with chips on **one side only**, for example [WD Blue SN580](https://www.tomshardware.com/reviews/wd-blue-sn580-ssd)|Two 4K videos at 30 Mbit/s each are 27 GB an hour, so about 9 hours. 500 GB is not needed if matches upload. Two-sided ones do not take the cooler below|[EUR 54.20](https://arvutitark.ee/en/pc-components/hard-drives-hddssd/pooljuhtkettad-ssd/wd-blue-sn580-nvme-ssd-250gb-m2-1280093), date of that price unknown|
|SSD cooler: only with an SSD|[Akasa A-M2HS01-BK](https://aio.lv/en/product--akasa-a-m2hs01-bk--1015783.md), aluminium with fins, sticks on with its own thermal tape|71 x 22 x 6.4 on the shop page. The fin shape in the model is assumed|EUR 8.99|
|Bench adapter|12 V 4 A, same page|For testing without the battery|US$10|

**Storage without an SSD.** The board has 64 GB built in. The software records both cameras at 25 Mbit/s each plus the follow cam at 6, together 25 GB an hour, so about 2 hours fit beside the system (its size is not measured yet): one match. The page already refuses to start a recording with less than 10 minutes of room. Follow cam goes live to YouTube, the files go to the cloud over Wi-Fi afterwards and are deleted from the camera once they have arrived. **The upload is not written yet.** For two matches in a day add a 256 GB microSD card in the board's own slot (put it in before closing the case). The SSD and its cooler are still drawn in the model and counted in the heat runs, so the space stays free and the real camera should run slightly cooler.

There is **no 4G slot** that we can confirm on the LTS board. Live needs a phone hotspot or club Wi-Fi. A 4G USB stick would be the next step; no room is drawn for one.

## Power and controls

|Part|What to buy|Size in the model|Size from|Price|
|---|---|---|---|---|
|Power button|[EAO 82-4151.1123](https://ie.rs-online.com/web/p/push-button-switches/2478762) (12 V blue ring; the link is the 24 V twin, .1124). 16 mm steel, IP67, push to make|Head 18 x 2 on top; 16 hole; 37 deep under the lid (its deepest version; this one is 32.5)|Drawing|EUR 18.80|
|Charge socket|[Tensility 54-00526](https://www.digikey.com.br/en/products/detail/tensility-international-corp/54-00526/27685459), 5.5 x 2.1 mm, IP67, 7.5 A|Flange 20 x 2.5; 13.9 hole with two flats; 17.6 long with nut|Drawing|US$7.64|
|Socket cap|Silicone cap for a 5.5 mm jack|Outside, not drawn|-|about EUR 1|
|On/off switch board|[Pololu 2809](https://www.pololu.com/product/2809), 4.5-32 V|15.2 x 17.8 x 3|Drawing|US$4.95|
|12 V converter (fan, button light)|[Pololu 2834](https://www.pololu.com/product/2834), 1 A. Fan and light need about 0.15 A|Part is 12.7 x 17.8 x 3.6; the drawing keeps the larger 17.8 x 17.8 x 8 space|Shop page|US$12.95|
|Fuse holder and 5 A fuse|[Littelfuse 0FHM0003ZXJT-F5](https://www.farnell.com/datasheets/3185899.pdf), sealed|56 long, 17 x 22|Drawing|not checked|
|Heat cut-out on the battery|KSD9700, 60 C, normally closed, 5 A|20 x 7.5 x 3.8|Listing (they vary)|not checked|
|Ground connector|WAGO 221-415|30 x 18.6 x 8.4|Drawing|not checked|
|Battery|Ansmann 2447-3035-60, 75 Wh|71 x 74.5 x 37.5|Drawing|EUR 77.40 with VAT|
|Charger|[Fuyuang 16.8 V, 5.5 x 2.1 mm plug](https://www.akkuteile.de/en/fuyuang-14-4v-14-8v-16-8v-li-ion-charger-4s-dc-plug-5-5mm-2-1mm_400614_2360)|Outside|-|about EUR 25|
|Plug into the board|Straight moulded 5.5 x 2.1 mm plug with wires|10.8 x 45 with its strain relief|Allowance|not checked|
|Button in-line plug|4-way JST-SM pair, so the lid comes off|30 x 9 x 11|Allowance|not checked|

## Cameras, sound, radio

|Part|What to buy|Size in the model|Size from|Price|
|---|---|---|---|---|
|2 cameras|FriendlyElec CAM415|32 x 32 board, 28 hole pitch, drawn 23.3 from board to front of the new lens|Maker's STEP file|US$41 each|
|2 low-light lenses|2.8 mm **F1.0**, M12 x 0.5, 1/2.7", 650 nm infrared filter, replace the CAM415 lens|Head 16.8 across, 22.5 long to the sensor|[Shop page](https://www.camemaker.com/shop/cm-lens-10640-lens-2-8mm-f-1-0-1-2-7-m12-board-lens-camemake-3070) for one such lens|about US$25 each|
|2 lens washers|Black EVA foam, 1.5 mm, cut to 34 mm outside and 16 mm hole, stretched over the lens. Hides the inside|34 x 1.5|Cut to size|about EUR 2|
|Left camera cable|[Wurth 687730200002](https://www.digikey.fi/en/products/detail/w%C3%BCrth-elektronik/687730200002/2811316): 30-way, 0.5 mm, **200 mm**, contacts on **opposite** sides. The near-identical 687**6**30200002 has them on the same side: wrong|16 wide, drawn at 193 mm|Listing|about EUR 2.55|
|Right camera cable|[Wurth 687730100002](https://www.digikey.fr/fr/products/detail/w%C3%BCrth-elektronik/687730100002/4573449): same, **100 mm**. A longer one leaves spare cable under the lid|16 wide, drawn at 99 mm|Listing|not checked|
|2 microphones|[Adafruit 3421](https://www.adafruit.com/product/3421), 3.3 V, both on one set of board pins|16.7 x 12.7 x 1.8|Drawing|US$6.95 each|
|2 aerials|[Linx ANT-W63-FPC-LH](https://uk.rs-online.com/web/p/wifi-antennas/2493320): 100 mm cable right, 200 mm left|45 x 7 x 0.1, stick-on|Drawing|not checked|
|40-pin plug on the board|2 x 20 ribbon (IDC) plug|51 x 6.6, 11 high|Allowance|not checked|
|Fan|[Sunon GF60151B6](https://www.digikey.nl/en/products/detail/sunon-fans/GF60151B6-1E00U-AE9/20195614), 12 V (runs from 4.5 to 13.8 V), IP68|60 x 60 x 15|Drawing|EUR 28.45 with VAT|
|Heatsink|FriendlyElec T6HS|8 high|**Estimated from a photo**|US$2|

## Printed pieces and gluing

|Part|What to buy|Notes|Price|
|---|---|---|---|
|White, black and orange ASA|1 kg white, small amounts of black and orange|About 0.4 kg of white if printed solid, under 40 g of the others, before supports|not checked|
|Glue for the coloured pieces|Glue made for ASA/ABS|Test on a scrap|not checked|
|2 window glasses|Flat mineral watch glass, 34.8 mm across, 2.0 mm thick, sold in 0.1 mm steps, for example [Masar](https://masar-shop.com/en/collections/flat-watch-glass)|Check the 34.8 size is in stock|EUR 8.95 each|
|Tripod plate|Round steel, 40 mm wide: 4.5 mm thick rim, 8 mm thick middle (27 mm wide), one 1/4"-20 thread, four M3 holes on 20 x 27.5 mm|**The only custom metal part.** Turned by a local machine shop or CNC service|EUR 30-60, guess|
|**Foam strip (new)**|[Black EPDM tape, 10 x 3 mm, 10 m roll](https://de.rs-online.com/web/p/schaumstoff-klebebander/6191720)|On the inner walls 1 layer, over the network socket and other plugs 2 to 5 layers, on the battery 3 layers. One roll does it all|EUR 17.23 plus VAT|
|Screws, 1.8 mm silicone cord, foot strip, thermal pad|M3 x 55 for the lid; the rest are in `model.py`|-|EUR 40-60 with glue, foam and board coating, guess|
|Window seal|Black neutral-cure silicone|Glass and window frame|not checked|

Test slice (PrusaSlicer, 0.4 mm nozzle, 0.2 mm layers, 4 walls, 40% fill, supports): all pieces slice without errors. White 394 g, black about 34 g, orange about 5 g. Body about 27 h, lid 5.5 h, the rest about 4 h. Print the lid top-down. Nothing has been printed yet.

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

Heatsink height, 40-pin plug height, moulded power plug length, KSD9700 size, and pin 1 to pin 1 on both camera cables.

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
