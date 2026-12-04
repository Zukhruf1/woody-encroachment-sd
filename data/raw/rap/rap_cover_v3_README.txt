rangeland cover v3.0
====================
These data represent an update to the rangeland cover estimates described in
Allred et al. (2021).

Band 1 - annual forb and grass
Band 2 - bare ground
Band 3 - litter
Band 4 - perennial forb and grass
Band 5 - shrub
Band 6 - tree

No Data value = 255

Although these data were produced across a broad region, they are primarily
intended for rangeland ecosystems. Cover estimates may not be suitable in other
ecosystems, e.g., forests, agricultural lands.

Coordinate reference system
===========================
Data are in WGS84 Geographic Coordinate System (EPSG:4326); spatial resolution
is approximately 30m.

Google Earth Engine
===================
Data are available in the 'projects/rap-data-365417/assets/vegetation-cover-v3'
ImageCollection.

Download tip
============
To download a specific location, use the GDAL virtual file system. For example,
the following gdal_translate command will retrieve a small section of Montana
(see the gdal_translate documentation for more information):

gdal_translate -co compress=lzw -co tiled=yes \
/vsicurl/http://rangeland.ntsg.umt.edu/data/rap/rap-vegetation-cover/v3/vegetation-cover-v3-2020.tif \
-projwin -108 48 -107 47 out.tif

Contacts
========
RAP inquires: Sarah McCord (sarah.mccord@usda.gov)
Archive inquires: Scott Morford (scott.morford@ntsg.umt.edu)

Terms of use
============
This work is licensed under the Creative Commons CC0 1.0 
Universal License. To view a copy of this license, visit
https://creativecommons.org/publicdomain/zero/1.0/
Data are provided "as is" without warranty of any kind, express or implied.

Please attribute these data to:

Allred, B.W., B.T. Bestelmeyer, C.S. Boyd, C. Brown, K.W. Davies, M.C. Duniway,
L.M. Ellsworth, T.A. Erickson, S.D. Fuhlendorf, T.V. Griffiths, V. Jansen, M.O.
Jones, J. Karl, A. Knight, J.D. Maestas, J.J. Maynard, S.E. McCord, D.E. Naugle,
H.D. Starns, D. Twidwell, and D.R. Uden. 2021. Improving Landsat predictions of
rangeland fractional cover with multitask learning and uncertainty. Methods in
ecology and evolution. http://dx.doi.org/10.1111/2041-210x.13564

Changelog
========
2021-12-09 Data release, version 3.0
2023-03-16 2022 data release; update contact
2024-02-23 2023 data release
2024-05-03 Updated license and contacts
2025-02-05 2024 data release
2025-03-14 Fixed CRS issues in 2023 and 2024 data
2026-02-24 2025 data release
