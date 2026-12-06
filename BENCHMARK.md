# PetroLens: Volve research calibration (v0.8)

Source: Equinor and Volve licence partners' open field dataset, operator-interpreted curves distributed via [SPWLA Volve repository](https://github.com/andymcdgeo/spwla_volve). Review the original data licence before reuse. No raw field data are redistributed here.

## Data and protocol

Input curves GR, RT and RHOB matched to reference VSH, SW and PHIF at identical measured depths (depth rounded to 4 decimals). Exclude null values (-999.25/-9999), missing values, invalid RT <= 0, RHOB outside 1.2–3.3 g/cm³ and computed density porosity outside 0.001–0.65. Reference fractions must be within [0,1]. Metrics use all valid pairs, without applying prospect cutoffs or excluding caliper/QC flags. Consequently these are property-curve errors, not prospect classification scores.

Files: each directory below contains WLC_PETRO_COMPUTED_INPUT_1.LAS and WLC_PETRO_COMPUTED_OUTPUT_1.LAS, branch main.

| Well directory | Role | Matched depths | Input blob SHA | Output blob SHA |
|---|---|---:|---|---|
| 15_9-F-1B | Calibration | 2610 | 2c3732d5ce215d56a94bedb4d5fdbf78f3bd5f65 | 310ff0d77618395dfb9341769daaa81b9bace6ab |
| 15_9-F12 | Held-out well | 2650 | 674dbfa05bbbea29e6b22f590b215af9ec6d1186 | 88361f90840a55c4a9a0a6bf1d6c6175269e3097 |
| 15_9-F-1A | Held-out related wellbore | 3240 | 1ab5bc9805d10a93893f84c733abd3701b063bd3 | 9586093fc222bb7b3b66aa7ec58a61186febf18b |

Baseline: GR clean/shale 25/120 API; Rw=0.08 ohm-m; Archie a=1, m=n=2; matrix/fluid density 2.65/1.0 g/cm³. Equivalent calculation: Vsh=clip((GR-GRclean)/(GRshale-GRclean),0,1); density porosity=(2.65-RHOB)/1.65; Sw=clip(sqrt(Rw/(RT*porosity^2)),0,1). An equivalent implementation of these equations was evaluated, not an end-to-end test of the deployed app.

Calibrate only F-1 B: minimize valid-pair VSH MAE over integer GRclean 0–50 API and GRshale 85–170 API; minimize SW MAE over Rw 0.001–0.160 ohm-m in 0.001 steps. Freeze optimum GRclean=12, GRshale=134, fitted Rw=0.017 before evaluating F-12 and F-1 A. Other parameters unchanged. Fitted Rw is not a measured water property.

## Results

MAE and RMSE are percentage points. R² is not percentage accuracy.

| Well | Property | Valid pairs | Baseline MAE | Calibrated MAE | Baseline RMSE | Calibrated RMSE | Calibrated R² |
|---|---|---:|---:|---:|---:|---:|---:|
| F-1 B | VSH | 2532 | 5.252 | 1.873 | 6.306 | 2.640 | 0.9877 |
| F-1 B | Archie SW | 2015 | 7.709 | 1.826 | 14.774 | 3.454 | 0.9852 |
| F-12 | VSH | 2647 | 9.162 | 7.063 | 10.095 | 9.476 | 0.7694 |
| F-12 | Archie SW | 2594 | 10.265 | 3.832 | 16.212 | 5.091 | 0.9818 |
| F-1 A | VSH | 3165 | 8.075 | 3.362 | 10.868 | 7.822 | 0.9335 |
| F-1 A | Archie SW | 2180 | 3.762 | 1.676 | 9.273 | 3.342 | 0.8884 |

Density porosity was unchanged. Comparison to the operator's PHIF curve yielded MAE of 1.042, 1.407 and 0.630 pp respectively, but PHIF definitions/corrections may differ from density porosity, so these are exploratory comparisons, not core validation.

## Limitations

Reference curves are operator interpretations, not independent core or fluid measurements. Adjacent depth samples are correlated. F-1 A is a related wellbore, not independent evidence of transfer to a different field. F-12 is a separate held-out well. The results do not establish gas/oil classification accuracy, commercial pay, physical Rw, performance of Simandoux or universal applicability. The optional Volve research preset is deliberately not the default for arbitrary user uploads. Calibrate locally and validate on held-out wells before operational use. Live Streamlit deployment has not been independently tested.
