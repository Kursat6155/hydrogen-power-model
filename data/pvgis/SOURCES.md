# PVGIS data sources

Hourly PV output for the v0.2.0 global solar hydrogen study, downloaded
from the European Commission Joint Research Centre PVGIS v5.3
`seriescalc` API.

- **Requested radiation database:** `PVGIS-ERA5` for every site
- **Date fetched:** 2026-12-16
- **Licence / attribution:** PVGIS © European Union, 2001-2026
- **Request parameters:** 1 kWp c-Si, 14 % system loss, optimal tilt and
  azimuth per site (`optimalangles=1`), hourly year 2020 output
  (8784 hours, leap year). `P_W` is AC output in W for 1 kWp peak power.
- The radiation database actually reported in each response's
  `inputs.meteo_data.radiation_db` is recorded per site below.

## Sites

### genova_it — Genova, Italy

- Coordinates: 44.41, 8.93
- Request URL: <https://re.jrc.ec.europa.eu/api/v5_3/seriescalc?lat=44.41&lon=8.93&pvcalculation=1&peakpower=1&loss=14&startyear=2020&endyear=2020&outputformat=json&optimalangles=1&raddatabase=PVGIS-ERA5>
- Database reported in response: `PVGIS-ERA5`
- Date fetched: 2026-12-16
- Licence / attribution: PVGIS © European Union, 2001-2026
- Cached file: `genova_it_2020.csv`

### istanbul_tr — Istanbul, Türkiye

- Coordinates: 41.01, 28.98
- Request URL: <https://re.jrc.ec.europa.eu/api/v5_3/seriescalc?lat=41.01&lon=28.98&pvcalculation=1&peakpower=1&loss=14&startyear=2020&endyear=2020&outputformat=json&optimalangles=1&raddatabase=PVGIS-ERA5>
- Database reported in response: `PVGIS-ERA5`
- Date fetched: 2026-12-16
- Licence / attribution: PVGIS © European Union, 2001-2026
- Cached file: `istanbul_tr_2020.csv`

### phoenix_us — Phoenix, United States

- Coordinates: 33.45, -112.07
- Request URL: <https://re.jrc.ec.europa.eu/api/v5_3/seriescalc?lat=33.45&lon=-112.07&pvcalculation=1&peakpower=1&loss=14&startyear=2020&endyear=2020&outputformat=json&optimalangles=1&raddatabase=PVGIS-ERA5>
- Database reported in response: `PVGIS-ERA5`
- Date fetched: 2026-12-16
- Licence / attribution: PVGIS © European Union, 2001-2026
- Cached file: `phoenix_us_2020.csv`

### ordos_cn — Ordos (Inner Mongolia), China

- Coordinates: 39.6, 109.78
- Request URL: <https://re.jrc.ec.europa.eu/api/v5_3/seriescalc?lat=39.6&lon=109.78&pvcalculation=1&peakpower=1&loss=14&startyear=2020&endyear=2020&outputformat=json&optimalangles=1&raddatabase=PVGIS-ERA5>
- Database reported in response: `PVGIS-ERA5`
- Date fetched: 2026-12-16
- Licence / attribution: PVGIS © European Union, 2001-2026
- Cached file: `ordos_cn_2020.csv`

### kashgar_cn — Kashgar (Xinjiang), China

- Coordinates: 39.47, 75.99
- Request URL: <https://re.jrc.ec.europa.eu/api/v5_3/seriescalc?lat=39.47&lon=75.99&pvcalculation=1&peakpower=1&loss=14&startyear=2020&endyear=2020&outputformat=json&optimalangles=1&raddatabase=PVGIS-ERA5>
- Database reported in response: `PVGIS-ERA5`
- Date fetched: 2026-12-16
- Licence / attribution: PVGIS © European Union, 2001-2026
- Cached file: `kashgar_cn_2020.csv`

### antofagasta_cl — Antofagasta, Chile

- Coordinates: -23.65, -70.4
- Request URL: <https://re.jrc.ec.europa.eu/api/v5_3/seriescalc?lat=-23.65&lon=-70.4&pvcalculation=1&peakpower=1&loss=14&startyear=2020&endyear=2020&outputformat=json&optimalangles=1&raddatabase=PVGIS-ERA5>
- Database reported in response: `PVGIS-ERA5`
- Date fetched: 2026-12-16
- Licence / attribution: PVGIS © European Union, 2001-2026
- Cached file: `antofagasta_cl_2020.csv`

### neom_sa — NEOM region, Saudi Arabia

- Coordinates: 27.95, 35.3
- Request URL: <https://re.jrc.ec.europa.eu/api/v5_3/seriescalc?lat=27.95&lon=35.3&pvcalculation=1&peakpower=1&loss=14&startyear=2020&endyear=2020&outputformat=json&optimalangles=1&raddatabase=PVGIS-ERA5>
- Database reported in response: `PVGIS-ERA5`
- Date fetched: 2026-12-16
- Licence / attribution: PVGIS © European Union, 2001-2026
- Cached file: `neom_sa_2020.csv`

### pilbara_au — Pilbara, Australia

- Coordinates: -20.7, 117.2
- Request URL: <https://re.jrc.ec.europa.eu/api/v5_3/seriescalc?lat=-20.7&lon=117.2&pvcalculation=1&peakpower=1&loss=14&startyear=2020&endyear=2020&outputformat=json&optimalangles=1&raddatabase=PVGIS-ERA5>
- Database reported in response: `PVGIS-ERA5`
- Date fetched: 2026-12-16
- Licence / attribution: PVGIS © European Union, 2001-2026
- Cached file: `pilbara_au_2020.csv`
