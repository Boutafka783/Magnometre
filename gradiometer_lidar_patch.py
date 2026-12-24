# طبقات LiDAR وطنية مفتوحة إضافية: إنجلترا، هولندا، إسبانيا، فرنسا، سويسرا، النرويج
import os, sys
ROOT = sys.argv[1] if len(sys.argv) > 1 else "."
F = os.path.join(ROOT, "app/src/main/java/io/mycompany/gradiometer/map/MapLayers.kt")
with open(F, encoding="utf-8") as f: c = f.read()

WMS = "?SERVICE=WMS&VERSION=1.3.0&REQUEST=GetMap&STYLES=&CRS=EPSG:3857&BBOX={bbox-epsg-3857}&WIDTH=256&HEIGHT=256&FORMAT=image/png&LAYERS="

def layer(key, ar, en, url, attr):
    return f'''RasterLayerDef(
        id = "lidar-{key}",
        titleAr = "{ar}", titleEn = "{en}",
        noteAr = "تغطي هذا البلد فقط. تظهر عند التكبير 10 فأكثر",
        noteEn = "Covers this country only. Shows at zoom 10+",
        color = Color(0xFF6D4C41),
        tileUrl = "{url}",
        minZoom = 10f, maxZoom = 17f, opacity = 0.75f, aboveId = "sat",
        attribution = "{attr}"
    ),
    '''

LAYERS = [
    ("en", "تظليل LiDAR: إنجلترا", "LiDAR hillshade: England",
     "https://environment.data.gov.uk/spatialdata/lidar-composite-digital-terrain-model-dtm-2m/wms" + WMS + "Lidar_Composite_Hillshade_DTM_2m", "Environment Agency (OGL)"),
    ("nl", "ارتفاعات LiDAR: هولندا", "LiDAR elevation: Netherlands",
     "https://service.pdok.nl/rws/ahn/wms/v1_0" + WMS + "dtm_05m", "AHN (CC0)"),
    ("es", "تظليل التضاريس: إسبانيا", "Terrain relief: Spain",
     "https://servicios.idee.es/wms-inspire/mdt" + WMS + "Relieve", "IGN España"),
    # WMTS لأن خدمة WMS الفرنسية ترفض الطلبات الكثيرة (429)
    ("fr", "تظليل LiDAR: فرنسا", "LiDAR hillshade: France",
     "https://data.geopf.fr/wmts?SERVICE=WMTS&VERSION=1.0.0&REQUEST=GetTile&LAYER=IGNF_LIDAR-HD_MNT_ELEVATION.ELEVATIONGRIDCOVERAGE.SHADOW&STYLE=normal&TILEMATRIXSET=PM_0_18&TILEMATRIX={z}&TILEROW={y}&TILECOL={x}&FORMAT=image/png", "IGN LiDAR HD"),
    ("ch", "تظليل التضاريس: سويسرا", "Terrain hillshade: Switzerland",
     "https://wmts.geo.admin.ch/1.0.0/ch.swisstopo.swissalti3d-reliefschattierung/default/current/3857/{z}/{x}/{y}.png", "© swisstopo"),
    ("no", "تظليل التضاريس: النرويج", "Terrain hillshade: Norway",
     "https://wms.geonorge.no/skwms1/wms.hoyde-dtm-nhm-topobathy-25833" + WMS + "NHM_DTM_TOPOBATHY_25833:skyggerelieff", "© Kartverket"),
]

anchor = 'RasterLayerDef(\n        id = "old-na"'
if c.count(anchor) != 1: sys.exit("lidar patch: anchor not found")
new = "".join(layer(*x) for x in LAYERS if f'id = "lidar-{x[0]}"' not in c)
if new:
    with open(F, "w", encoding="utf-8") as f: f.write(c.replace(anchor, new + anchor))
print(">> LiDAR layers ready:", ", ".join(x[0] for x in LAYERS))
