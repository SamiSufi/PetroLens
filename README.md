# PetroLens — Subsurface Intelligence

Experimental explainable petrophysical screening application. Streamlit entry point: `streamlit_app.py`. Run locally with `pip install -r requirements.txt` then `streamlit run streamlit_app.py`.

Synthetic demo is explicitly labelled. LAS, CSV and Excel (.xlsx) uploads supported. For CSV/Excel, use a header row and one sample per measured depth; select worksheet, depth units, and curve mappings. Required: depth, GR (API), deep RT (ohm-m), RHOB (g/cm³ or kg/m³). Optional: NPHI (fraction or percent) and CALI (in or mm). A synthetic sample CSV is downloadable in the sidebar. Verify units, curve mapping and assumptions. Upload only authorized data. Uses transparent rules, not a trained AI model. No confirmed oil/gas identification or commercial net pay. Pore graphics are explanatory, not a measured image. Screening assumptions: linear GR shale index, density porosity and Archie clean-rock saturation. See in-app methodology.
