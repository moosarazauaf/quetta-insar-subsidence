# How fast is Quetta sinking? Sentinel-1 InSAR, 2019 to 2025, and why the answer depends on the interferograms

Quetta sits on a valley-fill aquifer that has been pumped for decades, and GPS has measured the ground sinking by about 10 cm a year since 2006. This study builds Sentinel-1 time series of ground motion from 2019 to 2025 with public COMET LiCSAR interferograms and LiCSBAS. It uses an ascending and a descending track, splits the motion into vertical and east components, checks the result against the published GPS, and counts the buildings and roads on the fastest-sinking ground.

The main finding is about method. The same interferograms, combined in two standard ways, give peak rates that differ by a factor of 1.6, and areas of fast sinking that differ by a factor of four. Neither combination is right everywhere, and the study shows where each one fails.

## Summary

- **The centre of the valley is sinking at 12 to 19 cm a year.** The two networks give a peak vertical rate of 121 and 192 mm/yr. Continuous GNSS at QTIT measured 166 mm/yr for 2016 to 2022 (Kakar et al. 2024), which falls inside that range.
- **Interferograms spanning about a year see half the motion that short ones see.** At the three fastest GPS stations, single near-annual pairs (330 to 400 days) give 63 to 79 mm/yr. Single pairs of 6 to 24 days give 117 to 169 mm/yr (`outputs/pair_rates.json`).
- **Mixing both kinds, as LiCSBAS does by default, masks the fastest ground.** Within 1 km of QTIT, QTAG and JHAK, only 63 to 97 of 295 pixels survive in that network, against 286 to 293 with short pairs only. The surviving pixels are the slower ones, so the peak and the area of fast sinking come out too small.
- **Short pairs alone carry a bias tied to elevation.** Stable bedrock 500 m above the reference band appears to rise by 5 to 7 mm/yr, and the valley floor sinks by about 6 mm/yr on top of any real motion (figure 7). This is most likely a stratified atmosphere or a short-pair phase bias, and it was not corrected.
- **Exposure depends on the network as much as on the ground.** Buildings on ground sinking faster than 5 cm/yr: 68,145 with all pairs, 256,765 with short pairs. Faster than 10 cm/yr: 2,257 against 144,981.

## Data

- **Interferograms:** COMET LiCSAR (Lazecký et al. 2020), frames 042A_05933_131313 (ascending) and 151D_06038_131313 (descending), clipped to the valley and the surrounding hills. Every public unwrapped pair from 2019 to 2025 spanning at most 24 days, plus every near-annual pair (330 to 400 days): 393 ascending and 326 descending pairs listed, of which 392 and 321 were readable. Before 2019 almost no unwrapped pairs are public for these frames.
- **GPS:** five stations with rates printed in Kakar et al. (2020), to January 2016, and the QTIT rate for 2016 to 2022 from Kakar et al. (2024).
- **Buildings:** Google Open Buildings v3 (Sirko et al. 2021), confidence at least 0.7, 535,806 centroids in the box.
- **Roads:** OpenStreetMap trunk, primary, secondary and tertiary roads (Overpass snapshot of 27 November 2026).
- **Groundwater:** GRACE/GRACE-FO JPL mascons minus GLDAS soil, snow and canopy water, for a 1 x 1 degree box around Quetta.

## Method

1. **Clip** each interferogram and its coherence over HTTP range requests (`src/get_licsar_clips.py`), so the full frames are never downloaded.
2. **Time series** with LiCSBAS (Morishita et al. 2020; commit 7976736 of comet-licsar/LiCSBAS), steps 02 and 11 to 16, run twice per track (`src/run_licsbas.sh`):
   - *all pairs*: short and near-annual pairs together (369 ascending and 247 descending used after the coverage and loop-closure checks);
   - *short pairs*: only pairs of at most 24 days (283 and 162 used).
3. **Reference** each track to bedrock foothills between 1,900 and 2,300 m, outside the alluvial valley floor.
4. **Rates** by least squares over the period both tracks share, then **vertical and east** components from the two line-of-sight directions, assuming no north motion (`src/analyse.py`, self-check in `src/insar_lib.py`).
5. **Compare** with GPS using the median within 300 m of each station, and **count exposure** at each building centroid and along each road every 10 m.
6. **Check single pairs** without any inversion: the rate each interferogram alone implies at each station (`src/pair_rates.py`).

## Results

### 1. Two networks, two maps (`outputs/results_short.json`, `outputs/results_all.json`)

| | Short pairs only | All pairs |
|---|---|---|
| Period both tracks share | 25 Nov 2020 to 11 Nov 2025 | 12 Mar 2019 to 11 Nov 2025 |
| Peak vertical rate (3 x 3 median) | -191.5 mm/yr | -121.2 mm/yr |
| Where | 30.164 N, 66.997 E, 0.8 km from QTIT | 30.200 N, 67.004 E, 4 km to the north |
| Lowering at the peak over the shared period | 95 cm | 81 cm |
| Area sinking faster than 1 / 5 / 10 cm/yr | 283 / 98 / 41 km2 | 97 / 26 / 0.8 km2 |
| Median of all valid pixels in the valley box | -6.5 mm/yr | -0.2 mm/yr |
| Scatter of the bedrock reference | 3.8 mm/yr | 1.6 mm/yr |

![Vertical velocity from the two networks](figures/fig1_vertical_velocity_map.png)

In the all-pairs map the fastest part of the city is grey: those pixels fail the LiCSBAS quality masks. The short-pairs map keeps them and shows a single bowl centred near the university, where the GPS stations QTIT and QTAG stand.

### 2. Against GPS (`outputs/gps_comparison_short.csv`, `outputs/gps_comparison_all.csv`)

| Station | GPS to 2016 | Short pairs, 2020 to 2025 | All pairs, 2019 to 2025 | Pixels within 300 m (short / all) |
|---|---|---|---|---|
| QTIT | -120.2 | -182.6 | -72.4 | 27 / 7 |
| QTAG | -106.8 | -182.0 | -63.3 | 27 / 5 |
| JHAK | -88.3 | -149.6 | -78.9 | 25 / 7 |
| SBKW | -29.0 | -18.7 | -6.8 | 26 / 26 |
| KHAL | -35.1 | -37.6 | -2.4 | 25 / 5 |

All values are vertical, in mm/yr. QTIT continuous GNSS gives -166 mm/yr for 2016 to 2022 (Kakar et al. 2024).

![GPS against InSAR](figures/fig5_gps_comparison.png)

The GPS rates end in 2016 and the InSAR starts in 2019 or 2020, so the two cannot be compared one to one. Kakar et al. (2024) report that sinking accelerated after 2016 at every station, which is consistent with the short-pairs rates being well above the pre-2016 GPS. The only overlapping measurement, QTIT 2016 to 2022, sits 17 mm/yr below the short-pairs rate and 94 mm/yr above the all-pairs rate.

### 3. Single interferograms (`outputs/pair_rates.json`)

Median sinking rate implied by single pairs at the stations, mm/yr:

| Track and pairs | QTIT | QTAG | JHAK |
|---|---|---|---|
| Ascending, 293 short | 169 | 160 | 137 |
| Ascending, 100 near-annual | 71 | 67 | 79 |
| Descending, 200 short | 160 | 167 | 117 |
| Descending, 101 near-annual | 78 | 63 | 72 |

The split appears before any time-series inversion, so it lies in the interferograms themselves. The likely reason is that over a year, coherence in the fast-moving, built-up centre falls so far that the unwrapping loses whole cycles of phase (each cycle is 28 mm of motion along the line of sight). That would make long pairs see too little. This explanation was not tested directly. At the slow stations (SBKW, KHAL), single short pairs disagree between the two tracks by up to 38 mm/yr, so single pairs are too noisy to judge slow motion.

### 4. The bias in the short-pairs network

![Velocity against elevation](figures/fig7_velocity_vs_elevation.png)

Bedrock should not move however high it is. With all pairs, the median velocity stays within 1 mm/yr of zero from 1,800 to 2,800 m. With short pairs only, it climbs from 0 in the reference band to about +7 mm/yr at 2,700 m, and falls below the reference band. Part of the valley floor signal is therefore not ground motion. The short-pairs time series also has gaps (figure 3), across which LiCSBAS assumes a constant rate, so part of its rate is assumed rather than measured. Only 162 descending short pairs passed the checks, and that track starts in November 2020.

![Time series at the fastest point of each network](figures/fig3_centre_timeseries.png)

### 5. Exposure (`exposure` in the results files)

| | Short pairs | All pairs |
|---|---|---|
| Buildings with an InSAR value | 440,378 | 263,507 |
| Buildings sinking faster than 5 cm/yr | 256,765 | 68,145 |
| Buildings sinking faster than 10 cm/yr | 144,981 | 2,257 |
| Primary roads sinking faster than 5 cm/yr | 112.4 km | 28.5 km |
| Secondary roads sinking faster than 5 cm/yr | 46.7 km | 8.3 km |

![Exposure](figures/fig6_exposure.png)

Neither column is a count of damaged buildings. Fast but uniform sinking is far less harmful than a sharp change in rate across a short distance, and that gradient was not mapped. The all-pairs column misses buildings in the masked centre, and the short-pairs column includes the elevation bias.

### 6. GRACE (`outputs/grace_trends.json`)

The groundwater storage anomaly over the 10,710 km2 box falls by 0.20 ± 0.03 cm/yr from 2002 to 2024, and by 0.16 ± 0.22 cm/yr from 2019 to 2024 (standard errors assuming independent months, so too small). The InSAR bowl covers 26 to 98 km2 at more than 5 cm/yr, under 1 % of the GRACE box, so GRACE cannot resolve the Quetta aquifer, and its trend should not be read as a measure of it.

![GRACE groundwater](figures/fig4_grace_groundwater.png)

![Line-of-sight velocity, short pairs](figures/fig2_los_velocity_asc_desc.png)

## Limits

- **No atmospheric correction.** GACOS or ERA5 corrections were not applied, and figure 7 suggests they are needed for the short-pairs network.
- **The north component is assumed to be zero.** With only two look directions, any north motion leaks into the vertical and east components.
- **GPS ends in 2016,** three years before the InSAR starts. The only overlapping GNSS rate is one station.
- **Rates are linear fits** over five to seven years. The time series bend (figure 3), so the rate depends on the period.
- **The reference band is assumed stable.** If the foothills move, every rate shifts by that amount.
- **LiCSAR products are about 100 m pixels,** so building-level statements are not possible.

## How to run

The scripts were run on Windows with a conda environment in `.env/` (GDAL, h5py, scipy, matplotlib) and LiCSBAS cloned into `tools/LiCSBAS`. `src/licsbas.py` adds two Windows shims; on Linux, call the LiCSBAS scripts directly.

```
python src/probe_licsar.py 042A_05933_131313            # list public pairs (also for 151D_06038_131313)
python src/get_licsar_clips.py 042A_05933_131313        # clip interferograms, resumable
bash src/run_licsbas.sh 042A_05933_131313               # all pairs
bash src/run_licsbas.sh 042A_05933_131313 short         # pairs of at most 24 days
python src/get_buildings.py && python src/get_roads.py  # needs Earth Engine for buildings
python src/grace_gws.py && python src/grace_trend.py    # needs Earth Engine
python src/analyse.py short && python src/analyse.py all
python src/pair_rates.py
python src/figures.py
```

Earth Engine is initialised in `src/common.py` from the author's own set-up; replace `init()` with your own `ee.Initialize()`.

## References

- Kakar, N., Kakar, D. M., Barrech, S. (2020). Land subsidence caused by groundwater exploitation in Quetta and surrounding region, Pakistan. Proceedings of IAHS, 382, 595-607. https://doi.org/10.5194/piahs-382-595-2020
- Kakar, N., Zhao, C., Li, G., Zhao, H. (2024). GNSS and Sentinel-1 InSAR Integrated Long-Term Subsidence Monitoring in Quetta and Mastung Districts, Balochistan, Pakistan. Remote Sensing, 16(9), 1521. https://doi.org/10.3390/rs16091521
- Lazecký, M., Spaans, K., González, P. J., Maghsoudi, Y., et al. (2020). LiCSAR: An Automatic InSAR Tool for Measuring and Monitoring Tectonic and Volcanic Activity. Remote Sensing, 12(15), 2430. https://doi.org/10.3390/rs12152430
- Morishita, Y., Lazecky, M., Wright, T. J., Weiss, J. R., et al. (2020). LiCSBAS: An Open-Source InSAR Time Series Analysis Package Integrated with the LiCSAR Automated Sentinel-1 InSAR Processor. Remote Sensing, 12(3), 424. https://doi.org/10.3390/rs12030424
- Sirko, W., et al. (2021). Continental-scale building detection from high resolution satellite imagery. arXiv:2107.12283. https://doi.org/10.48550/arXiv.2107.12283
- Li, B., Rodell, M., Kumar, S., et al. (2019). Global GRACE Data Assimilation for Groundwater and Drought Monitoring: Advances and Challenges. Water Resources Research, 55, 7564-7586. https://doi.org/10.1029/2018WR024618

## Licence

Code under the MIT licence. LiCSAR products are from COMET (see the COMET-LiCS portal for their terms), Open Buildings from Google (CC BY 4.0 and ODbL), roads from OpenStreetMap (ODbL).
