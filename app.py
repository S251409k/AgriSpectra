import io
import numpy as np
import pandas as pd
import streamlit as st
import matplotlib.pyplot as plt
import rasterio
from rasterio.io import MemoryFile

st.set_page_config(page_title="AgriSpectra AI", page_icon="🌱", layout="wide")
st.title("AgriSpectra AI")
st.caption("Multispectral & hyperspectral crop-health analysis | individual analysis + image comparison")

st.info(
    "Upload a multi-band GeoTIFF (.tif/.tiff). This demo estimates vegetation health from spectral "
    "indices and compares reflectance curves. It is a screening tool, not a laboratory diagnosis."
)

DEFAULT_WAVELENGTHS = [ "450", "560", "665", "705", "740", "783", "842", "865", "945", "1610", "2190" ]

def load_raster(upload):
    raw = upload.getvalue()
    with MemoryFile(raw) as mem:
        with mem.open() as ds:
            arr = ds.read(masked=True).astype("float32")
            profile = ds.profile.copy()
            descriptions = list(ds.descriptions)
    arr = np.asarray(arr.filled(np.nan), dtype=np.float32)
    return arr, profile, descriptions

def safe_band(arr, idx):
    band = arr[idx]
    valid = np.isfinite(band)
    if not valid.any():
        return np.zeros_like(band)
    return band

def percentile_stretch(band):
    valid = band[np.isfinite(band)]
    if valid.size == 0:
        return np.zeros_like(band)
    lo, hi = np.nanpercentile(valid, [2, 98])
    if hi <= lo:
        return np.zeros_like(band)
    return np.clip((band - lo) / (hi - lo), 0, 1)

def make_rgb(arr):
    # Common Sentinel-2 order: B, G, R, red-edge, NIR...
    if arr.shape[0] >= 4:
        r, g, b = arr[2], arr[1], arr[0]
    elif arr.shape[0] == 3:
        r, g, b = arr[0], arr[1], arr[2]
    else:
        r = g = b = arr[0]
    return np.dstack([percentile_stretch(r), percentile_stretch(g), percentile_stretch(b)])

def band_index(wavelengths, target):
    if not wavelengths:
        return None
    return int(np.argmin(np.abs(np.asarray(wavelengths) - target)))

def calculate_indices(arr, wavelengths):
    # Prefer wavelengths; fallback to common Sentinel-2 band positions (0-based B04=2, B08=3).
    red_i = band_index(wavelengths, 665) if wavelengths else (2 if arr.shape[0] > 2 else 0)
    nir_i = band_index(wavelengths, 842) if wavelengths else (3 if arr.shape[0] > 3 else 0)
    red = arr[red_i]
    nir = arr[nir_i]
    denom = nir + red
    ndvi = np.divide(nir-red, denom, out=np.full_like(red, np.nan), where=np.abs(denom) > 1e-8)
    return ndvi, red_i, nir_i

def health_summary(ndvi):
    vals = ndvi[np.isfinite(ndvi)]
    if vals.size == 0:
        return 0.0, "No valid data", 0.0, 0.0, 0.0
    mean = float(np.mean(vals))
    healthy = float(np.mean(vals >= 0.50) * 100)
    stressed = float(np.mean((vals >= 0.20) & (vals < 0.50)) * 100)
    damaged = float(np.mean(vals < 0.20) * 100)
    label = "Healthy vegetation" if mean >= 0.50 else ("Moderate / possibly stressed" if mean >= 0.20 else "Low vegetation signal / possibly damaged")
    return mean, label, healthy, stressed, damaged

def wavelength_curve(arr, wavelengths, max_samples=12000):
    pixels = arr.reshape(arr.shape[0], -1)
    valid_cols = np.all(np.isfinite(pixels), axis=0)
    pixels = pixels[:, valid_cols]
    if pixels.shape[1] == 0:
        return np.array([]), np.array([])
    if pixels.shape[1] > max_samples:
        rng = np.random.default_rng(7)
        chosen = rng.choice(pixels.shape[1], max_samples, replace=False)
        pixels = pixels[:, chosen]
    # Median spectrum is less affected by outlier pixels.
    return np.asarray(wavelengths), np.nanmedian(pixels, axis=1)

def parse_wavelengths(text, bands):
    try:
        vals = [float(x.strip()) for x in text.split(",") if x.strip()]
        if len(vals) != bands:
            raise ValueError(f"Enter exactly {bands} wavelength values, one for each band.")
        if any(v <= 0 for v in vals):
            raise ValueError("Wavelengths must be positive numbers in nanometres.")
        return vals
    except Exception as e:
        raise ValueError(str(e))

def analyze(upload, wavelength_text):
    arr, profile, desc = load_raster(upload)
    if arr.ndim != 3:
        raise ValueError("Expected a multi-band raster image.")
    wavelengths = parse_wavelengths(wavelength_text, arr.shape[0])
    ndvi, red_i, nir_i = calculate_indices(arr, wavelengths)
    mean, label, healthy, stressed, damaged = health_summary(ndvi)
    return {
        "name": upload.name, "arr": arr, "profile": profile, "descriptions": desc,
        "wavelengths": wavelengths, "ndvi": ndvi, "red_i": red_i, "nir_i": nir_i,
        "mean_ndvi": mean, "label": label, "healthy": healthy,
        "stressed": stressed, "damaged": damaged
    }

def show_analysis(result, prefix):
    a, b, c = st.columns(3)
    a.metric("Mean NDVI", f"{result['mean_ndvi']:.3f}")
    b.metric("Healthy pixels", f"{result['healthy']:.1f}%")
    c.metric("Possibly damaged pixels", f"{result['damaged']:.1f}%")
    st.write("**Interpretation:**", result["label"])
    left, right = st.columns(2)
    with left:
        st.subheader("False-colour / RGB preview")
        st.image(make_rgb(result["arr"]), clamp=True, use_container_width=True)
    with right:
        st.subheader("NDVI vegetation-health map")
        fig, ax = plt.subplots()
        im = ax.imshow(result["ndvi"], vmin=-1, vmax=1, cmap="RdYlGn")
        ax.set_axis_off()
        fig.colorbar(im, ax=ax, label="NDVI")
        st.pyplot(fig)
        plt.close(fig)
    st.caption(f"Red band: band {result['red_i']+1} ({result['wavelengths'][result['red_i']]:g} nm); "
               f"NIR band: band {result['nir_i']+1} ({result['wavelengths'][result['nir_i']]:g} nm).")
    st.subheader("Spectral reflectance / intensity by wavelength")
    x, y = wavelength_curve(result["arr"], result["wavelengths"])
    fig, ax = plt.subplots()
    ax.plot(x, y, marker="o")
    ax.set_xlabel("Wavelength (nm)")
    ax.set_ylabel("Band value (input units)")
    ax.set_title("Median spectrum across valid pixels")
    ax.grid(True, alpha=.3)
    st.pyplot(fig)
    plt.close(fig)
    st.subheader("Band-wise statistics")
    rows = []
    for i, wl in enumerate(result["wavelengths"]):
        band = result["arr"][i]
        rows.append({"Band": i+1, "Wavelength (nm)": wl,
                     "Median": float(np.nanmedian(band)),
                     "Mean": float(np.nanmean(band))})
    st.dataframe(pd.DataFrame(rows), use_container_width=True)

st.sidebar.header("Wavelength settings")
st.sidebar.write("Use the centre wavelength of each band from your satellite/sensor metadata.")
st.sidebar.caption("Example only for Sentinel-2 11-band stack: 443, 490, 560, 665, 705, 740, 783, 842, 865, 1610, 2190 nm.")
mode = st.sidebar.radio("Analysis mode", ["Single image", "Compare two images"])

if mode == "Single image":
    up = st.file_uploader("Upload multispectral or hyperspectral GeoTIFF", type=["tif", "tiff"], key="single")
    if up:
        try:
            # Load once to know band count, then ask for matching wavelength list.
            arr, _, _ = load_raster(up)
            default = ([ "490", "560", "665", "842" ] if arr.shape[0] == 4 else DEFAULT_WAVELENGTHS[:arr.shape[0]])
            if len(default) < arr.shape[0]:
                default += [str(450 + i*10) for i in range(len(default), arr.shape[0])]
            text = st.text_input("Band centre wavelengths (nm), comma-separated", value=", ".join(default))
            if st.button("Analyze crop health", type="primary"):
                result = analyze(up, text)
                show_analysis(result, "single")
        except Exception as e:
            st.error(f"Could not read image: {e}")
else:
    c1, c2 = st.columns(2)
    with c1:
        up1 = st.file_uploader("Upload Image A (reference / healthy)", type=["tif", "tiff"], key="a")
    with c2:
        up2 = st.file_uploader("Upload Image B (comparison / damaged)", type=["tif", "tiff"], key="b")
    if up1 and up2:
        try:
            arr1, _, _ = load_raster(up1)
            arr2, _, _ = load_raster(up2)
            if arr1.shape[0] != arr2.shape[0]:
                st.error("Both images must contain the same number of bands.")
            else:
                defaults = ([ "490", "560", "665", "842" ] if arr1.shape[0] == 4 else DEFAULT_WAVELENGTHS[:arr1.shape[0]])
                if len(defaults) < arr1.shape[0]:
                    defaults += [str(450+i*10) for i in range(len(defaults), arr1.shape[0])]
                text = st.text_input("Shared band centre wavelengths (nm)", value=", ".join(defaults))
                if st.button("Compare crop health", type="primary"):
                    r1, r2 = analyze(up1, text), analyze(up2, text)
                    st.header("Image A — individual analysis")
                    show_analysis(r1, "A")
                    st.divider()
                    st.header("Image B — individual analysis")
                    show_analysis(r2, "B")
                    st.divider()
                    st.header("A vs B comparison")
                    comp = pd.DataFrame([
                        {"Metric": "Mean NDVI", "Image A": r1["mean_ndvi"], "Image B": r2["mean_ndvi"],
                         "Difference (B-A)": r2["mean_ndvi"]-r1["mean_ndvi"]},
                        {"Metric": "Healthy pixels (%)", "Image A": r1["healthy"], "Image B": r2["healthy"],
                         "Difference (B-A)": r2["healthy"]-r1["healthy"]},
                        {"Metric": "Possibly damaged pixels (%)", "Image A": r1["damaged"], "Image B": r2["damaged"],
                         "Difference (B-A)": r2["damaged"]-r1["damaged"]},
                    ])
                    st.dataframe(comp, use_container_width=True)
                    x1, y1 = wavelength_curve(r1["arr"], r1["wavelengths"])
                    x2, y2 = wavelength_curve(r2["arr"], r2["wavelengths"])
                    fig, ax = plt.subplots()
                    ax.plot(x1, y1, marker="o", label="Image A")
                    ax.plot(x2, y2, marker="s", label="Image B")
                    ax.set_xlabel("Wavelength (nm)")
                    ax.set_ylabel("Band value (input units)")
                    ax.set_title("Spectral curve comparison")
                    ax.legend()
                    ax.grid(True, alpha=.3)
                    st.pyplot(fig)
                    plt.close(fig)
                    delta = r2["mean_ndvi"] - r1["mean_ndvi"]
                    if delta < -0.05:
                        st.warning(f"Image B has a lower mean NDVI by {abs(delta):.3f}; this may indicate reduced vegetation vigour.")
                    elif delta > 0.05:
                        st.success(f"Image B has a higher mean NDVI by {delta:.3f}.")
                    else:
                        st.info("The mean NDVI values are relatively similar (difference within 0.05).")
        except Exception as e:
            st.error(f"Could not compare images: {e}")

st.divider()
st.caption("Important: NDVI thresholds are approximate. For defensible healthy/damaged classification, use labelled field samples and train/validate a model. "
           "Compare images captured by the same sensor, with similar calibration, atmosphere, season, crop stage and spatial alignment.")
