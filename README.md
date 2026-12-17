# AgriSpectra AI

A beginner-friendly Streamlit web application for multispectral and hyperspectral crop-health screening.

## Features
- Upload multi-band GeoTIFF (`.tif` / `.tiff`)
- Analyze one image or compare two images
- RGB/false-colour preview
- NDVI map and approximate healthy / stressed / possibly damaged pixel percentages
- Median spectral curve against wavelength (nm)
- Band-wise mean and median table
- Side-by-side image health comparison and spectral curve comparison

## Requirements
- Windows 10/11
- Python 3.10 or 3.11 recommended
- VS Code

## Run on Windows (PowerShell)
Open this folder in VS Code. Open Terminal > New Terminal, then run:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
streamlit run app.py
```

If PowerShell blocks activation, run this once in the same terminal:
```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

If Python 3.11 is not installed, use `python -m venv .venv` instead of `py -3.11 -m venv .venv`.

## Wavelength values
Enter one centre wavelength (in nanometres) for every band, in the same order as the TIFF bands. Example 11-band Sentinel-2 values:

`443, 490, 560, 665, 705, 740, 783, 842, 865, 1610, 2190`

This is only an example. Check your product metadata; do not assume every TIFF uses this band order.

For a hyperspectral image with 100 bands, enter 100 wavelength values. The application requires one wavelength per band so the x-axis is meaningful.

## What the health labels mean
The app calculates NDVI = (NIR - Red) / (NIR + Red). Current screening thresholds:
- NDVI >= 0.50: healthy-like vegetation signal
- 0.20 to < 0.50: moderate / possibly stressed
- < 0.20: low vegetation signal / possibly damaged or non-vegetated

These are rough thresholds, not a trained crop disease detector. Soil, shadows, crop type, growth stage, atmosphere, sensor calibration and irrigation can change NDVI. Use labelled ground-truth samples for a scientifically valid classifier.

## Input notes
- Use a multi-band GeoTIFF with red and near-infrared bands.
- The spectral plot currently shows median band values. If your input is raw digital numbers, the y-axis is DN, not calibrated reflectance. Use surface-reflectance products or apply the sensor's scale/offset metadata for reflectance.
- For fair comparison, use the same sensor/band definitions and preprocessing; images should be co-registered and acquired under comparable conditions.
- This starter version does not train a crop-type model and does not diagnose a particular disease.

## Suggested next development steps
1. Add sensor-specific metadata parsing and reflectance calibration.
2. Add NDRE, SAVI and other indices when the required bands exist.
3. Collect labelled healthy/stressed/damaged crop pixels.
4. Train and validate Random Forest or another classifier using spatially independent train/test areas.
5. Add GIS area statistics and downloadable PDF/CSV reports.
