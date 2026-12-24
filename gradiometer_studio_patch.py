# Archaeology & Heritage Studio — الجزء الأول: مقارنة Sentinel-2 بين فترتين
import os, sys
ROOT = sys.argv[1] if len(sys.argv) > 1 else "."
P = os.path.join(ROOT, "app/src/main/java/io/mycompany/gradiometer")
def sub(path, old, new):
    with open(path, encoding="utf-8") as f: c = f.read()
    if new in c: return
    if c.count(old) != 1: sys.exit("studio patch: anchor not found: " + old)
    with open(path, "w", encoding="utf-8") as f: f.write(c.replace(old, new))

KT = r'''package io.mycompany.gradiometer.pro

import android.graphics.BitmapFactory
import android.provider.Settings
import androidx.compose.foundation.Image
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import io.mycompany.gradiometer.billing.BillingConfig
import io.mycompany.gradiometer.net.ServerBases
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import org.json.JSONObject

object StudioState { var lat: Double? = null; var lon: Double? = null }

@Composable
fun StudioScreen(modifier: Modifier, onBack: () -> Unit) {
    val ctx = LocalContext.current
    val scope = rememberCoroutineScope()
    var lat by remember { mutableStateOf(StudioState.lat?.toString() ?: "") }
    var lon by remember { mutableStateOf(StudioState.lon?.toString() ?: "") }
    var from by remember { mutableStateOf("2019-03") }
    var to by remember { mutableStateOf("2026-03") }
    var bsi by remember { mutableStateOf(false) }
    var busy by remember { mutableStateOf(false) }
    var message by remember { mutableStateOf("") }
    var result by remember { mutableStateOf<Pair<android.graphics.Bitmap, String>?>(null) }

    fun run() {
        val y = lat.toDoubleOrNull(); val x = lon.toDoubleOrNull()
        if (y == null || x == null) { message = "حدد الموقع أولاً / Set a location"; return }
        busy = true; message = ""; result = null
        scope.launch {
            val id = Settings.Secure.getString(ctx.contentResolver, Settings.Secure.ANDROID_ID).orEmpty()
            val metric = if (bsi) "bsi" else "ndvi"
            val caption = "$metric · $y, $x · $from → $to · 2×2 km · Sentinel-2 (10–20 m)\nContains modified Copernicus Sentinel data"
            val body = JSONObject().put("deviceId", id).put("pkg", BillingConfig.PACKAGE_NAME)
                .put("lat", y).put("lon", x).put("from", from).put("to", to).put("metric", metric).toString()
            val (code, bitmap) = withContext(Dispatchers.IO) {
                runCatching {
                    val c = java.net.URL(ServerBases.ALL.first() + "/api/studio/change").openConnection() as java.net.HttpURLConnection
                    try {
                        c.requestMethod = "POST"; c.doOutput = true
                        c.connectTimeout = 12_000; c.readTimeout = 90_000
                        c.setRequestProperty("Content-Type", "application/json")
                        c.outputStream.use { it.write(body.toByteArray()) }
                        c.responseCode to if (c.responseCode == 200) c.inputStream.use { BitmapFactory.decodeStream(it) } else null
                    } finally { c.disconnect() }
                }.getOrDefault(0 to null)
            }
            busy = false
            if (bitmap != null) result = bitmap to caption
            else message = when (code) {
                402 -> "هذه الميزة لمشتركي Pro / Pro only"
                429 -> "بلغت الحد، حاول لاحقاً / Limit reached"
                400 -> "تحقق من الموقع والتاريخ (YYYY-MM، الأقدم أولاً) / Check inputs"
                else -> "تعذر التحليل ($code) / Failed"
            }
        }
    }

    Column(modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(12.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
        TextButton(onClick = onBack) { Text("← رجوع / Back") }
        Text("Archaeology & Heritage Studio", style = MaterialTheme.typography.titleLarge)
        Text("مقارنة الأقمار: الموقع هو مركز آخر عرض للخريطة، ويمكنك تعديله.")
        OutlinedTextField(lat, { lat = it }, Modifier.fillMaxWidth(), label = { Text("Latitude") })
        OutlinedTextField(lon, { lon = it }, Modifier.fillMaxWidth(), label = { Text("Longitude") })
        OutlinedTextField(from, { from = it.take(7) }, Modifier.fillMaxWidth(), label = { Text("الفترة الأقدم YYYY-MM (3 أشهر)") })
        OutlinedTextField(to, { to = it.take(7) }, Modifier.fillMaxWidth(), label = { Text("الفترة الأحدث (نفس الموسم أفضل)") })
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            FilterChip(!bsi, { bsi = false }, { Text("النبات NDVI") })
            FilterChip(bsi, { bsi = true }, { Text("التربة BSI") })
        }
        Button(onClick = { run() }, enabled = !busy) { Text(if (busy) "جارٍ التحليل…" else "قارن / Compare") }
        if (message.isNotEmpty()) Text(message)
        result?.let { (bitmap, caption) ->
            Image(bitmap.asImageBitmap(), "change map", Modifier.fillMaxWidth().aspectRatio(1f))
            Text("أحمر: نقص · أزرق: زيادة · رمادي: تغير ضعيف · شفاف: لا بيانات صافية")
            Text(caption, style = MaterialTheme.typography.bodySmall)
            Text("التغير قد يكون بسبب الزراعة أو المطر أو البناء. لا يثبت وجود أثر، ولا تُرى الأجسام المدفونة مباشرة.",
                style = MaterialTheme.typography.bodySmall)
        }
    }
}
'''
with open(os.path.join(P, "pro/StudioScreen.kt"), "w", encoding="utf-8") as f: f.write(KT)

sub(os.path.join(P, "map/MapScreen.kt"), "map?.addOnCameraIdleListener { camIdle++ }",
    "map?.addOnCameraIdleListener { camIdle++; map?.cameraPosition?.target?.let { io.mycompany.gradiometer.pro.StudioState.lat = Math.round(it.latitude * 10000) / 10000.0; io.mycompany.gradiometer.pro.StudioState.lon = Math.round(it.longitude * 10000) / 10000.0 } }")
PRO = os.path.join(P, "pro/ProScreen.kt")
sub(PRO, "    val scope = rememberCoroutineScope()\n",
    "    val scope = rememberCoroutineScope()\n    var studio by remember { mutableStateOf(false) }\n    if (studio) { StudioScreen(modifier) { studio = false }; return }\n")
sub(PRO, 'Text("⭐ Pro", style = MaterialTheme.typography.headlineSmall)\n',
    'Text("⭐ Pro", style = MaterialTheme.typography.headlineSmall)\n        Button(onClick = { studio = true }) { Text("🏛️ Archaeology & Heritage Studio") }\n')
print(">> Studio (satellite change) added")
