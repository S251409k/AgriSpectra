"""Create a clearly synthetic 5-band GeoTIFF for exercising the app."""
from pathlib import Path
import numpy as np
import rasterio
from rasterio.transform import from_origin
out=Path('sample_data'); out.mkdir(exist_ok=True)
rng=np.random.default_rng(7); h=w=180; bands=np.zeros((5,h,w),dtype='uint16')
for row in range(h):
    for col in range(w):
        cls=(row//60+col//60)%3
        signatures=[(900,2100,700,6500,3200),(1800,4200,1100,5200,3000),(1100,3300,2400,6100,3900)]
        bands[:,row,col]=np.clip(np.array(signatures[cls])+rng.normal(0,180,5),0,10000)
with rasterio.open(out/'synthetic_multispectral.tif','w',driver='GTiff',height=h,width=w,count=5,dtype='uint16',crs='EPSG:32643',transform=from_origin(500000,2100000,10,10),nodata=0) as dst: dst.write(bands)
print('Created sample_data/synthetic_multispectral.tif (synthetic values, not satellite observations).')
