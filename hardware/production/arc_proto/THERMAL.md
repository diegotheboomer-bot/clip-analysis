# ARC • hot day screening

Calculated, untested. All inputs below are assumptions except the projected area calculated from CAD. This is a steady state warning, not a component rating.

- Ambient 40 °C, direct sun 800 W/m² normal to lid, solar absorptance 0.20 for a light finish. Confirm on the actual coating.
- Effective exposed area 0.02637 m² (calc gross uninterrupted lid plan, ignoring relief, mark and button). Solar load 4.22 W (calc). Combined convection and radiation coefficient 16 W/m²K assumed. Wind, solar heating of the rest of the shell and internal recirculation are unknown.
- Assume all stated electronics heat goes through the lid. Lid temperature = ambient + (electronics + absorbed sunlight)/(area × coefficient). Assume package-to-lid 1 K/W including contact and spreading. This includes roughly 0.63 K/W calculated through a compressed 1 mm pad of assumed 3 W/mK over 23 × 23 mm. Package estimate excludes junction rise.

| Assumed heat W | Calc exposed lid °C | Calc package °C | Calc lid if fully shaded °C |
|---:|---:|---:|---:|
|8|69.0|77.0|59.0|
|10|73.7|83.7|63.7|
|13|80.8|93.8|70.8|

Hot surface and throttling risk. No battery temperature prediction follows from this model. Prefer a removable white shade with an assumed 9 mm ventilated air gap for testing. Omitted from the shell to retain ARC's profile. Test with and without shade, including still air. Log processor, SSD, lid, cell surface and ambient temperatures throughout a full recording and heat soak. Set independent shutdown limits from the actual cell and electronics documentation. Never charge in recording mode or when hot.
