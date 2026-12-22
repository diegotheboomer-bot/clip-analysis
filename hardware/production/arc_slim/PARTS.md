# Real parts inside the slim case

Every part in `model.py` is drawn at the size of a part you can buy. Prices checked December 2026, without VAT or postage unless noted. "Drawing" = size from the maker. "Listing" = size from a shop page. "Allowance" = no exact size found, so extra space is kept. **Nothing has been measured on a real part yet.**

## Power and controls

|Part|What to buy|Size in the model|Size from|Price|
|---|---|---|---|---|
|Power button|[EAO 82-4151.1123](https://ie.rs-online.com/web/p/push-button-switches/2478762) (12 V blue ring; the link is the 24 V twin, .1124). 16 mm steel, IP67, push to make|Head 18 x 2 on top; 16 hole; 37 deep under the lid (its deepest version; this one is 32.5)|Drawing|EUR 18.80|
|Charge socket|[Tensility 54-00526](https://www.digikey.com.br/en/products/detail/tensility-international-corp/54-00526/27685459), 5.5 x 2.1 mm, IP67, 7.5 A|Flange 20 x 2.5; 13.9 hole with two flats; 17.6 long with nut|Drawing|US$7.64|
|Socket cap|Silicone cap for a 5.5 mm jack|Outside, not drawn|-|about EUR 1|
|On/off switch board|[Pololu 2809](https://www.pololu.com/product/2809), 4.5-32 V|15.2 x 17.8 x 3|Drawing|US$4.95|
|12 V converter (fan, button light)|[Pololu 2855](https://www.pololu.com/product/2855)|17.8 x 17.8 x 8|Drawing|US$19.95|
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
|2 cameras|FriendlyElec CAM415|32 x 32 board, 28 hole pitch, 23.3 from board to lens front|Maker's STEP file|US$41 each|
|2 lens washers|Black EVA foam, 1.5 mm, cut to 34 mm outside and 12 mm hole, stretched over the lens. Hides the inside|34 x 1.5|Cut to size|about EUR 2|
|2 camera cables|[4D Systems 4D-FFC-150](https://uk.rs-online.com/web/p/ribbon-cable/0649325), 30-way, 0.5 mm, contacts on opposite sides|16 wide. Drawn path: left 126 mm, right 83 mm, connectors included|Drawing|GBP 2.21 each|
|2 microphones|Adafruit 3421|16.7 x 12.7 x 1.8|Drawing|not checked|
|2 aerials|[Linx ANT-W63-FPC-LH](https://uk.rs-online.com/web/p/wifi-antennas/2493320): 100 mm cable right, 200 mm left|45 x 7 x 0.1, stick-on|Drawing|not checked|
|40-pin plug on the board|2 x 20 ribbon (IDC) plug|51 x 6.6, 11 high|Allowance|not checked|
|Fan|Sunon GF60151B6, 12 V|60 x 60 x 15|Drawing|EUR 19.68|
|Heatsink|FriendlyElec T6HS|8 high|**Estimated from a photo**|US$2|

## Printed pieces and gluing

|Part|What to buy|Notes|Price|
|---|---|---|---|
|White, black and orange ASA|1 kg white, small amounts of black and orange|About 0.4 kg of white if printed solid, under 40 g of the others, before supports|not checked|
|Glue for the coloured pieces|Glue made for ASA/ABS|Test on a scrap|not checked|
|2 window glasses|Flat mineral watch glass, 34.8 mm across, 2.0 mm thick, sold in 0.1 mm steps, for example [Masar](https://masar-shop.com/en/collections/flat-watch-glass)|Check the 34.8 size is in stock|EUR 8.95 each|
|Tripod plate|47 x 38 x 8 mm metal, one 1/4"-20 thread, four M3 holes|**The only custom metal part.** Local machine shop or CNC service|EUR 30-60, guess|
|Outlet mesh|Black steel, 0.5 mm, 3 mm holes at 3.8 mm, cut to 56.6 mm round|Cut to size|not checked|
|Screws, 1.8 mm silicone cord, foot strip, thermal pad|M3 x 55 for the lid; the rest are in `model.py`|-|EUR 40-60 with glue, foam and board coating, guess|
|Window seal|Black neutral-cure silicone|Glass and window frame|not checked|

Test slice (PrusaSlicer, 0.4 mm nozzle, 0.2 mm layers, 4 walls, 40% fill, supports): all pieces slice without errors. White 394 g, black about 34 g, orange about 5 g. Body about 27 h, lid 5.5 h, the rest about 4 h. Print the lid top-down. Nothing has been printed yet.

## How it is wired

- Battery + -> heat cut-out -> fuse -> switch board. The charge socket joins on the battery side of the switch board, so it charges with the camera off.
- Switch board -> main board and the 12 V converter -> fan and button light. All grounds meet in the WAGO.
- **Press the button:** the switch board turns on. While on, the same press also reaches the main board through one diode. Software then stops recording, saves, and tells the switch board to cut the power.
- If the battery gets hot, the cut-out disconnects it. If the chip gets hot, the board shuts itself down.
- **To check on the bench before closing the case:** button logic, shutdown on heat, and that the socket still charges after a cut-out reset. The software for the button is not written yet.
- **Never plug a 19 V laptop charger into the socket.** It fits, and it is too much for the battery. Label the charger.

## Measure when the parts arrive

Heatsink height, 40-pin plug height, moulded power plug length, KSD9700 size, the Wi-Fi card's aerial connector (the aerials use MHF4), and whether the camera cable contacts face the right way.
