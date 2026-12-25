# Studio — الوكيل الأثري (يُطبَّق بعد سكربت النقوش)
import os, sys
ROOT = sys.argv[1] if len(sys.argv) > 1 else "."
P = os.path.join(ROOT, "app/src/main/java/io/mycompany/gradiometer/pro")
def sub(name, old, new):
    path = os.path.join(P, name)
    with open(path, encoding="utf-8") as f: c = f.read()
    if new in c: return
    if c.count(old) != 1: sys.exit("agent patch: anchor not found: " + old)
    with open(path, "w", encoding="utf-8") as f: f.write(c.replace(old, new))

KT = r'''package io.mycompany.gradiometer.pro

import android.content.Intent
import android.graphics.Bitmap
import android.provider.Settings
import android.util.Base64
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.platform.LocalContext
import io.mycompany.gradiometer.bluetooth.SurveyStore
import io.mycompany.gradiometer.net.ServerBases
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import org.json.JSONArray
import org.json.JSONObject
import java.io.File
import kotlin.math.abs

@Composable
fun AgentCard(lat: String, lon: String) {
    val ctx = LocalContext.current
    val scope = rememberCoroutineScope()
    var report by remember(lat, lon) { mutableStateOf("") }
    var busy by remember { mutableStateOf(false) }
    var message by remember { mutableStateOf("") }

    HorizontalDivider()
    Text("🤖 الوكيل الأثري", style = MaterialTheme.typography.titleMedium)
    Text("يستعمل ما حللته هنا: المسح المختار في المشروع، ملاحظاتك، صور التغير والتضاريس لهذا الموقع، وتحليل النقش. تُرسل هذه البيانات للخادم ومزود AI.",
        style = MaterialTheme.typography.bodySmall)
    Button(enabled = !busy, onClick = {
        busy = true; message = ""
        scope.launch {
            val id = Settings.Secure.getString(ctx.contentResolver, Settings.Secure.ANDROID_ID).orEmpty()
            val y = lat.toDoubleOrNull(); val x = lon.toDoubleOrNull()
            val here = y to x
            val (code, text) = withContext(Dispatchers.IO) {
                runCatching {
                    val info = StringBuilder()
                    val images = JSONArray()
                    fun attach(label: String, b: Bitmap) {
                        val out = java.io.ByteArrayOutputStream()
                        b.compress(Bitmap.CompressFormat.JPEG, 90, out)
                        images.put(Base64.encodeToString(out.toByteArray(), Base64.NO_WRAP))
                        info.appendLine("صورة ${images.length()}: $label")
                    }
                    info.appendLine(surveySummary(StudioState.surveyPath))
                    StudioState.change?.takeIf { StudioState.changeAt == here }?.let {
                        attach("تغير Sentinel-2 ${StudioState.changeLabel}، 2×2 كم، أحمر نقص وأزرق زيادة", it)
                    }
                    StudioState.terrain?.takeIf { StudioState.terrainAt == here }?.let {
                        attach("تظليل Copernicus DEM 30 م (نموذج سطح)، 6×6 كم", it)
                    }
                    if (StudioState.rock.isNotBlank()) info.appendLine("تحليل آلي سابق لصورة نقش: " + StudioState.rock.take(2000))
                    if (StudioState.notes.isNotBlank()) info.appendLine("ملاحظات الباحث: " + StudioState.notes)
                    val body = JSONObject().put("deviceId", id).put("summary", info.toString().take(6000)).put("images", images)
                    if (y != null && x != null) body.put("lat", y).put("lon", x)
                    val c = java.net.URL(ServerBases.ALL.first() + "/api/studio/agent").openConnection() as java.net.HttpURLConnection
                    try {
                        c.requestMethod = "POST"; c.doOutput = true
                        c.connectTimeout = 12_000; c.readTimeout = 120_000
                        c.setRequestProperty("Content-Type", "application/json")
                        c.outputStream.use { it.write(body.toString().toByteArray()) }
                        c.responseCode to if (c.responseCode == 200) JSONObject(c.inputStream.bufferedReader().use { it.readText() }).getString("text") else ""
                    } finally { c.disconnect() }
                }.getOrDefault(0 to "")
            }
            busy = false
            if (code == 200) report = text else message = when (code) {
                402 -> "لمشتركي Pro فقط"
                429 -> "بلغت 5 تقارير اليوم"
                else -> "تعذر التحليل ($code)"
            }
        }
    }) { Text(if (busy) "جارٍ التحليل…" else "حلّل وادمج المصادر") }
    if (message.isNotEmpty()) Text(message)
    if (report.isNotEmpty()) {
        Text(report + "\n\nتقرير آلي أولي، يحتاج مراجعة مختص.")
        OutlinedButton(onClick = {
            val send = Intent(Intent.ACTION_SEND).setType("text/plain").putExtra(Intent.EXTRA_TEXT, report)
            ctx.startActivity(Intent.createChooser(send, "مشاركة التقرير"))
        }) { Text("مشاركة") }
    }
}

private fun surveySummary(path: String): String {
    val s = (if (path.isEmpty()) null else SurveyStore.load(File(path))) ?: return "لا يوجد مسح مغناطيسي مرفق."
    val v = s.s1.mapIndexed { r, row ->
        FloatArray(row.size) { c -> if (s.meta.kind == "gradiometer") row[c] - (s.s2.getOrNull(r)?.getOrNull(c) ?: Float.NaN) else row[c] }
    }.flatMap { row -> row.filter { it.isFinite() } }.sorted()
    if (v.isEmpty()) return "المسح المختار بلا قراءات."
    val median = v[v.size / 2]
    val spread = v.map { abs(it - median) }.sorted()[v.size / 2]
    val outliers = v.count { abs(it - median) > 3 * spread }
    return "مسح ${s.meta.kind}: ${v.size} قراءة، خطوط ${s.s1.size}، طول ${s.config.lineLengthM} م، تباعد ${s.config.lineSpacingM} م. " +
        "أدنى ${v.first()}، وسيط $median، أعلى ${v.last()}، قراءات بعيدة عن الوسيط: $outliers. بالوحدة التي يسجلها الحساس."
}
'''
with open(os.path.join(P, "AgentCard.kt"), "w", encoding="utf-8") as f: f.write(KT)
sub("StudioScreen.kt", "var terrainAt: Pair<Double?, Double?>? = null",
    "var terrainAt: Pair<Double?, Double?>? = null; var surveyPath = \"\"; var notes = \"\"; var rock = \"\"")
sub("ProjectCard.kt", "val survey = surveys.firstOrNull { it.file.path == path }\n",
    "val survey = surveys.firstOrNull { it.file.path == path }\n    StudioState.surveyPath = path; StudioState.notes = notes\n")
sub("RockCard.kt", "if (code == 200) analysis = text else", "if (code == 200) { analysis = text; StudioState.rock = text } else")
sub("StudioScreen.kt", "        RockCard()\n", "        RockCard()\n        AgentCard(lat, lon)\n")
print(">> Archaeology agent added")
