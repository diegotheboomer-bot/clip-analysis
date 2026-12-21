# ARC • hot day screening

Calculated, untested. All inputs below are assumptions except the projected area calculated from CAD. This is a steady state warning, not a component rating.

- Ambient 40 °C, direct sun 800 W/m² normal to lid, solar absorptance 0.20 for a light finish. Confirm on the actual coating.
- Effective exposed area 0.026624 m² (calc projected aluminium after subtracting the key and logo, ignoring extra edge and groove area). Gross plan 274.14 cm² and exposed projection 266.24 cm² (calc). Solar load 4.26 W (calc). Combined convection and radiation coefficient 16 W/m²K assumed. Wind, solar heating of the rest of the shell and internal recirculation are unknown.
- Assume all stated electronics heat goes through the lid. Lid temperature = ambient + (electronics + absorbed sunlight)/(area × coefficient). Assume package-to-lid 1 K/W including contact and spreading. This includes roughly 0.63 K/W calculated through a compressed 1 mm pad of assumed 3 W/mK over 23 × 23 mm. Package estimate excludes junction rise.

| Assumed heat W | Calc exposed lid °C | Calc package °C | Calc lid if fully shaded °C |
|---:|---:|---:|---:|
|8|68.8|76.8|58.8|
|10|73.5|83.5|63.5|
|13|80.5|93.5|70.5|

Hot surface and throttling risk. No battery temperature prediction follows from this model. Prefer a removable white shade with an assumed 9 mm ventilated air gap for testing. Omitted from the shell to retain ARC's profile. Test with and without shade, including still air. Log processor, SSD, lid, cell surface and ambient temperatures throughout a full recording and heat soak. Set independent shutdown limits from the actual cell and electronics documentation. Never charge in recording mode or when hot.

## Battery clearance

**The 3 mm air gap between the battery and SSD spreader is assumed and untested.** This is a reduced gap from the prior calculated 5.6 mm. It is not a thermal barrier. The assumed 1 mm lateral and underside allowances do not account for cell expansion, pad creep or pack vibration. Measure the assembled stack and log the cell face nearest the SSD during sustained writing and subsequent heat soak. Keep charging disabled throughout the trial. Increase separation or add insulation if supplier limits cannot be met. No cell temperature can be inferred from this lid calculation.
