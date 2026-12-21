# HAUK Arc · low-profile field camera

The pack lives under the board, keeping the mass close to the pole. The rear has charging contacts and membrane ports. Charge on the dry dock and transfer recordings over Wi-Fi. Routine recording and charging leave the main joint closed. Opening the lower tub exposes the battery for workshop replacement.

![Arc front](renders/front.png)

## What is modelled

- CAD envelope **172.50 × 155.16 × 64.42 mm**, excluding the bonded mounting plate. All dimensions below are provisional, in mm. The printed fit parts are Crown and Keel. The visor, orange reveal and rim marks represent surface finishes or overmoulds. Apply matte graphite on the cylindrical lens collars and lips to avoid glare.
- The nominal custom RK3588 board is 90 × 62 × 1.6. A 23 × 23 package on the upper side couples through a 0.8 interface pad to a 24 × 24 aluminium thermal post. A bonded silver anodized aluminium lid sheds heat without fan ducts. The lid is exposed to sun and touch. Check recording temperature, solar heating, skin temperature and battery limits together.
- The 32 × 32 cameras face ±32.5°. The 75° nominal horizontal fields give 140° total and 10° overlap. Each 28 × 2 window sits behind a 24 clear aperture. An internal retainer loads the soft face ring. The rear retainer, bushing and camera clamp need final thread, torque, alignment and pull-out details. Camera flex routing and connector access remain to be designed against vendor drawings.
- Protected flat 4S1P pack allowance 86 × 76 × 22 with a rear 30 × 9 × 11 XT30 envelope. Confirm the pack includes insulation, balancing, fusing and temperature cut-off. The tray, soft pads and removable strap are a retention concept. Verify the strap anchors and wire slack before service trials.
- The recessed 52 × 40 landing accepts the provisional 50 × 38 quick plate with a 0.5 recess and 0.3 grooves. The floor retains 3.2 at the grooves. Print locally solid. Balance, bond durability and overload resistance require test with the actual plate. Independently tether the enclosure before use at height.

## Build and sealing concept

1. Use UV-stabilised PC/ASA as the moulding candidate. Print the two STL fit shells in ASA for dry assembly first. Housing geometry is closed in CAD. Tooling still needs draft, cored bosses, undercut strategy, flatness and shrink allowances. The printed material and layer interfaces have no verified water rating.
2. Fit windows from inside the Crown. Compress each annular gasket to 0.6 against the outer lip using the internal retainer. Install the camera modules and check framing. Bond the lid on its continuous 0.5 seal and qualify differential expansion. Use a single sealed translucent key overmould with an opaque centre. The visible ring boundary must have no path through the membrane.
3. Pot the four feedthroughs individually. Keep exposed charging contacts de-energized until dry, correctly mated and authenticated by the power controller. Fit separate bonded acoustic and pressure equalization membranes inside the rear ports. Validate both against jets, immersion and condensation. A pressure equalizer is not a cell fault vent.
4. Fit antenna elements on the two nonmetal shoulders with validated RF keep-outs. Connect modules and fasten the board from below on four M2.5 seats. Check interface compression before closing. Fit the battery into the Keel, secure the strap, route and connect the keyed lead. Check for trapped wires.
5. The split uses a continuous 3 wide closed-cell silicone ring compressed from 0.8 to 0.6 nominal, with eight hard-stop sleeves. Use bonded sealing washers under every M3 head because these bores are inside the perimeter seal. Tighten in opposing steps. The washer seats, sleeve bearing stress, insert pullout, tolerance stack and torque remain unqualified. Replace seals and leak-test after service.

IP66 and IP67 are separate test targets. Neither has been demonstrated. Prototype with inert loads first, including hot-to-cold cycling and leak checks of all penetrations. The STEP is a packaging study. It omits finished electronics, radio matching, detailed fastening threads, charger control, wire harness, safety interlocks and production tolerances.
