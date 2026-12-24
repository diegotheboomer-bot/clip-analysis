# Shopping list, prototype v2

**Parts about EUR 633, postage about EUR 45: about EUR 680 in total, from 5 online shops and one local shop.** EUR 537 of it are prices seen on a shop page in December 2026; lines marked *about* are estimates. Dollar prices use the ECB rate of 23 December and 23 % VAT; customs can add a little. White ASA, paint and the microSD card from the Raspberry Pi are not counted: already owned.

**First order about EUR 640:** everything except the lines marked CAN WAIT (about EUR 37). The rest is needed to make it work or keep it safe. What each part is for, and every step in 3D: the build guide in `guide/`.

**Soldering: 8 joints**, about 40 minutes: four wires on the button, two on the microphone, two on the charging board. **One small circuit board**, for USB-C charging. Everything else is levers and plugs.

Everything is a bought part or a printed piece. No custom metal.

## FriendlyElec

China, 1 to 3 weeks. Order this first. Postage about EUR 20.

|Part|Amount|Price with VAT|
|---|---|---|
|[NanoPC-T6 LTS, 4 GB + 64 GB, bare board](https://www.friendlyelec.com/index.php?route=product/product&product_id=292): the computer|1|EUR 206.19|
|RTL8822CE Wi-Fi card: option on the same page|1|EUR 9.10|
|Heatsink T6HS: option on the same page|1|EUR 2.30|
|[CAM415 camera](https://www.friendlyelec.com/index.php?route=product/product&product_id=313): on its own page, set the amount to 2. Do not also tick it on the page of the board|2|EUR 94.46|

## DigiKey

The small parts. Free postage from EUR 75 before VAT; this basket is about EUR 78. Below 75 they charge EUR 25, so do not leave anything out.

|Part|Amount|Price with VAT|
|---|---|---|
|[Adafruit 6069 USB-C socket](https://www.digikey.pt/en/products/detail/adafruit-industries-llc/6069/25897275): not used any more (24 Dec: the charging board has its own port). Leave it in: without it the basket drops under EUR 75 and postage costs EUR 25|1|EUR 5.09|
|[Tensility 10-01063 plug with wires](https://www.digikey.pt/en/products/detail/tensility-international-corp/10-01063/3507711): 5.5 x 2.1 mm, power into the board|1|EUR 5.60|
|[NMB 06015VE-24P-CT-00 fan, waterproof](https://www.digikey.pt/en/products/detail/nmb-technologies-corporation/06015VE-24P-CT-00/15214706): the only fan. 24P in the number, not 12P: the 12P would break on a full battery|1|EUR 22.76|
|[MPD BF353 fuse holder with wires](https://www.digikey.pt/en/products/detail/mpd-memory-protection-devices/BF353/8119223): takes a normal 5 A car fuse|1|EUR 4.67|
|[WAGO 221-412 lever connector, 2-way](https://www.digikey.pt/en/products/detail/wago-corporation/221-412/13175703): 3 needed, 1 spare|4|EUR 2.80|
|[WAGO 221-413 lever connector, 3-way](https://www.digikey.pt/en/products/detail/wago-corporation/221-413/13549610)|4|EUR 3.44|
|[Molex 2042811200 Wi-Fi aerial, 200 mm](https://www.digikey.pt/en/products/detail/molex/2042811200/8020428)|2|EUR 8.64|
|[Wurth 687730200002 flat cable, 200 mm](https://www.digikey.pt/en/products/detail/w%C3%BCrth-elektronik/687730200002/2811316): left camera. Must start 6877, not 6876|1|EUR 3.53|
|[Wurth 687730100002 flat cable, 100 mm](https://www.digikey.pt/en/products/detail/w%C3%BCrth-elektronik/687730100002/4573449): right camera. Must start 6877, not 6876|1|EUR 3.53|
|[Soberton EM4015LW microphone](https://www.digikey.pt/en/products/detail/soberton-inc/EM4015LW-38C10NF/7069647): 1 spare, it is tiny and easy to overheat|2|EUR 5.06|
|[Adafruit 261 plug lead](https://www.digikey.pt/en/products/detail/adafruit-industries-llc/261/5353586): joins the microphone to the board|1|EUR 0.85|
|[Adafruit 4256 brass threads, M3 x 3 mm, 50 pieces](https://www.digikey.pt/en/products/result?keywords=1528-4256-ND): 9 in the lid. The 3 mm ones, not 4 mm|1 pack|EUR 6.73|
|[Chip Quik RASWLF.031 .7OZ solder, lead-free, 0.8 mm](https://www.digikey.pt/en/products/detail/chip-quik-inc/RASWLF-031-7OZ/9682010): the 8 joints|1|EUR 10.95|
|[Adafruit 4559 shrink tube set](https://www.digikey.pt/en/products/detail/adafruit-industries-llc/4559/12396896): 2 to 12 mm|1|EUR 11.24|
|[Littelfuse 0287005 car fuse, 5 A](https://www.digikey.pt/en/products/result?keywords=0287005.PXCN): 1 spare|2|EUR 1.01|

## Reichelt

Germany. Ships the battery to Portugal in 6 to 9 days. Postage about EUR 13.

|Part|Amount|Price with VAT|
|---|---|---|
|[Ansmann 2447-3035-60 battery, 75 Wh](https://www.reichelt.com/de/en/shop/product/lithium-ion_rechargeable_battery_pack_14_54_v_5200_mah_4s2p-414382): price with 23 % VAT|1|EUR 80.00|
|[40-pin ribbon cable, 30 cm](https://www.reichelt.com/de/en/shop/product/raspberry_pi_-_gpio_cable_40-pin_30cm_grey-293579): two of its wires bring 5 V to the light in the button|1|EUR 2.41|
|[ruthex 1/4 inch camera thread, 12.7 mm long](https://www.reichelt.com/de/en/shop/product/3d_printing_threaded_inserts_1_4_x12_7_pack_of_20-332222): the tripod thread|1 pack|EUR 10.33|
|[Limitor LIM-P-82-60 heat cut-out, 60 C](https://www.reichelt.com/de/en/shop/product/temperature_limiter_60_c_nc_250_v_-351657): opens at 60 C and closes again when cool. 14.5 x 8 x 3.6 mm, wires already on it, up to 2.5 A. 1 spare|2|EUR 4.22|

## PTRobotics

Portugal. 3 in stock on 24 December. Postage about EUR 5 is a guess. Postage about EUR 5.

|Part|Amount|Price with VAT|
|---|---|---|
|[SparkFun on/off button, white ring, 16 mm (PTR006582)](https://www.ptrobotics.com/push-button/6582-metal-pushbutton-latching-16mm-branco.html): stainless steel, IP65, stays in when pressed (Latching). Not the one called Momentaneo, that one springs back|1|EUR 9.84|
|[Wire 20 AWG (0.5 mm2), red, 1 m](https://www.ptrobotics.com/fio-electrico/5428-wire-20awg-vermelho-1m.html): power wires|2|EUR 1.72|
|[Wire 20 AWG (0.5 mm2), black, 1 m](https://www.ptrobotics.com/fio-electrico/5425-wire-20awg-black-1m.html)|2|EUR 1.72|
|[Black electrical tape](https://www.ptrobotics.com/fita-isoladora/4524-electrical-tape-black-19mm-10m.html): holds the cut-out on the battery|1|EUR 0.74|

## Masar

Germany. The two windows. Postage about EUR 7.

|Part|Amount|Price with VAT|
|---|---|---|
|[Flat mineral watch glass 34.8 x 2.0 mm](https://masar-shop.com/en/products/verre-de-montre-premium-plat-cristal-mineral-rond-epaisseur-2-0mm-2mm-watch-glass): exactly this size: 34.8 across, 2.0 thick|2|EUR 17.90|

## Amazon.es, one order with the small things

Free postage to Portugal from EUR 29, otherwise EUR 2.99, for things sold or sent by Amazon. A DIY shop has the foam tape and silicone too.

|Part|Amount|Price with VAT|
|---|---|---|
|[USB-C charging board, IP2368, 4S (16.8 V), 48 x 34 mm](https://www.amazon.es/dp/B0DZGYGGKF): choose the 4S version. Its price and stock could not be seen, EUR 15 is a guess. Same board from another seller: B0BLN9DFNQ. Charge with a normal 20 to 30 W USB-C phone charger, not a 65 or 100 W laptop charger|1|about EUR 15|
|[Rubber USB-C dust plugs, flat head](https://www.amazon.es/s?k=tapon+silicona+usb+c+hembra): keeps rain out of the charging port. Head at most 14 x 7.5 mm, and a flat one|1 pack|about EUR 5|
|[M3 x 50 cap screws, stainless](https://www.amazon.es/s?k=tornillos+M3x50+allen+inoxidable): lid. Head at most 5.5 mm wide|10|about EUR 8|
|Screws: 4 x M3 x 20, 2 x M3 x 8, 2 x M2.5 x 8, 2 x M2.5 x 16, 6 x M2 x 6: fan, camera holder, board, cameras. An assorted box is cheapest|1 box|about EUR 12|
|Black foam tape, 10 x 3 mm (window seal, EPDM): air walls and battery|1 roll|about EUR 6|
|Black neutral silicone: windows and tripod thread. Not the kind that smells of vinegar|1|about EUR 8|
|Silicone cord 1.8 mm, 1 m: lid seal. Or skip it and cast the seal in the groove with neutral silicone, cling film over the lid|1|about EUR 5|
|Glue for ABS/ASA: CAN WAIT. A dot on each coloured piece|1|about EUR 8|
|Protective spray for circuit boards: CAN WAIT, but must be on the computer and the charging board before any rain|1|about EUR 12|
|Clock battery for the board (3 V coin cell on wires, 2-pin 1.25 mm plug): CAN WAIT. Keeps the time without internet|1 each|about EUR 5|
|Tripod plate, Arca style, with 1/4 inch screw: CAN WAIT, or skip it if you have one|1|about EUR 12|

## Second order, after the first test

The CAM415 comes with a lens (F1.6, 107 degrees wide) that fits the case, so do not wait for this. For night matches a 2.8 mm F1.0 lens (M12 x 0.5, 1/2.7 inch, 650 nm infrared filter, head at most 16.8 mm wide) lets in about 2.6 times more light: about EUR 60 for two. No shop found so far shows price, filter and size together, so ask the seller for a size drawing first. Not known yet: whether the lens on the CAM415 is glued in. Ask FriendlyElec in the order note.

Two matches on one day, or slow internet at the club: a 256 GB microSD card. Put it in before you close the case, the slot is inside.

## Tools

Only if you do not own them: soldering iron with a fine tip (about EUR 25), simple multimeter (about EUR 12), wire stripper (about EUR 8).

## Not in the price, but good to know

- A USB-C phone charger of 20 to 30 W and its cable, if you have none.
- Printer: the case needs a bed of at least 235 x 235 mm, and ASA wants a closed printer. Brass threads go in with the soldering iron.
- Primer for plastic, under the paint.
- A tripod that is tall and steady enough for about 1.2 kg.
- A card reader for the PC, and a network cable to the router for the first start. The microSD card needs 8 GB or more and is wiped.
- A short screw for the Wi-Fi card (M2 or M3), if none comes with it: not stated on the shop page.
- Internet at the pitch for live: about 3 GB an hour from a phone.
- A YouTube channel: switch on live streaming at least a day before, YouTube takes up to 24 hours the first time.
- Online storage for the club website: 10 GB free, about four matches, then a few cents a month.
- Customs or a handling fee on the parcel from China, if the carrier asks one.
- There is no battery warning: charge fully before every match.

## Not needed now

Switch board, 12 V converter, SSD, its cooler, 4G stick, wall adapter for the board, second microphone, printed spacers. The camera records to the board's own 64 GB, about 3 hours, and makes room by itself once a match has arrived.
