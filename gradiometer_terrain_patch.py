# Studio — الانحدار والتظليل متعدد الاتجاهات (يُطبَّق بعد gradiometer_studio_patch.py)
import os, sys
ROOT = sys.argv[1] if len(sys.argv) > 1 else "."
P = os.path.join(ROOT, "app/src/main/java/io/mycompany/gradiometer/pro")
KT = r'''package io.mycompany.gradiometer.pro

import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.provider.Settings
import androidx.compose.foundation.Image
import androidx.compose.foundation.layout.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import io.mycompany.gradiometer.net.ServerBases
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import org.json.JSONObject
import kotlin.math.*

@Composable
fun TerrainCard(lat: String, lon: String) {
    val ctx = LocalContext.current
    val scope = rememberCoroutineScope()
    var views by remember(lat, lon) { mutableStateOf<Pair<Bitmap, Bitmap>?>(null) }
    var slope by remember { mutableStateOf(false) }
    var busy by remember { mutableStateOf(false) }
    var message by remember { mutableStateOf("") }

    Button(enabled = !busy, onClick = {
        val y = lat.toDoubleOrNull(); val x = lon.toDoubleOrNull()
        if (y == null || x == null) { message = "حدد الموقع أولاً / Set a location"; return@Button }
        busy = true; message = ""
        scope.launch {
            val id = Settings.Secure.getString(ctx.contentResolver, Settings.Secure.ANDROID_ID).orEmpty()
            val body = JSONObject().put("deviceId", id).put("lat", y).put("lon", x).toString()
            var code = 0
            views = withContext(Dispatchers.IO) {
                runCatching {
                    val c = java.net.URL(ServerBases.ALL.first() + "/api/studio/dem").openConnection() as java.net.HttpURLConnection
                    try {
                        c.requestMethod = "POST"; c.doOutput = true
                        c.connectTimeout = 12_000; c.readTimeout = 90_000
                        c.setRequestProperty("Content-Type", "application/json")
                        c.outputStream.use { it.write(body.toByteArray()) }
                        code = c.responseCode
                        if (code == 200) c.inputStream.use { BitmapFactory.decodeStream(it) }?.let { terrain(it) } else null
                    } finally { c.disconnect() }
                }.getOrNull()
            }
            busy = false
            if (views == null) message = when (code) {
                402 -> "لمشتركي Pro فقط / Pro only"
                429 -> "بلغت الحد اليومي / Daily limit"
                else -> "تعذر التحليل ($code) / Failed"
            }
        }
    }) { Text(if (busy) "جارٍ التحميل…" else "⛰️ تحليل التضاريس (6×6 كم)") }
    if (message.isNotEmpty()) Text(message)
    views?.let { (shade, steep) ->
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            FilterChip(!slope, { slope = false }, { Text("تظليل متعدد") })
            FilterChip(slope, { slope = true }, { Text("الانحدار") })
        }
        Image((if (slope) steep else shade).asImageBitmap(), "terrain", Modifier.fillMaxWidth().aspectRatio(1f))
        if (slope) Text("الأفتح = مستوٍ، الأغمق = أشد انحداراً (الأسود 30° فأكثر)")
        Text("Copernicus DEM 30 m — نموذج سطح يشمل المباني والأشجار، ولا يُظهر الأشكال الصغيرة.\n© DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018, provided under COPERNICUS by the European Union and ESA; all rights reserved.",
            style = MaterialTheme.typography.bodySmall)
    }
}

// يعيد (تظليل من 4 اتجاهات، انحدار)
private fun terrain(src: Bitmap): Pair<Bitmap, Bitmap> {
    val w = src.width; val h = src.height
    val px = IntArray(w * h).also { src.getPixels(it, 0, w, 0, 0, w, h) }
    val z = FloatArray(w * h) { (px[it] and 0xFFFFFF) / 10f - 1000f }
    val cell = 6000f / w
    val shade = IntArray(w * h); val steep = IntArray(w * h)
    fun at(x: Int, y: Int) = z[y.coerceIn(0, h - 1) * w + x.coerceIn(0, w - 1)]
    fun gray(v: Double): Int { val g = (v.coerceIn(0.0, 1.0) * 255).toInt(); return android.graphics.Color.rgb(g, g, g) }
    val alt = Math.toRadians(45.0)
    for (y in 0 until h) for (x in 0 until w) {
        val dx = (at(x + 1, y) - at(x - 1, y)) / (2 * cell)   // شرقاً
        val dy = (at(x, y - 1) - at(x, y + 1)) / (2 * cell)   // شمالاً
        val s = atan(hypot(dx, dy).toDouble())
        val aspect = atan2(-dy.toDouble(), -dx.toDouble())     // اتجاه المنحدر (رياضياً)
        var sum = 0.0
        for (az in intArrayOf(315, 45, 225, 135)) {
            val a = Math.toRadians(90.0 - az)
            sum += max(0.0, sin(alt) * cos(s) + cos(alt) * sin(s) * cos(a - aspect))
        }
        shade[y * w + x] = gray(sum / 4)
        steep[y * w + x] = gray(1.0 - Math.toDegrees(s) / 30.0)
    }
    fun bmp(p: IntArray) = Bitmap.createBitmap(p, w, h, Bitmap.Config.ARGB_8888)
    return bmp(shade) to bmp(steep)
}
'''
with open(os.path.join(P, "TerrainCard.kt"), "w", encoding="utf-8") as f: f.write(KT)
F = os.path.join(P, "StudioScreen.kt")
with open(F, encoding="utf-8") as f: c = f.read()
anchor = 'label = { Text("Longitude") })\n'
if "TerrainCard(lat, lon)" not in c:
    if c.count(anchor) != 1: sys.exit("terrain patch: anchor not found")
    with open(F, "w", encoding="utf-8") as f: f.write(c.replace(anchor, anchor + "        TerrainCard(lat, lon)\n"))
print(">> Terrain analysis added")
