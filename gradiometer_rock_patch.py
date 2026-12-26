# Studio — النقوش والصخور: تمديد لوني (decorrelation stretch) وتحليل AI (بعد سكربت المشاريع)
import os, sys
ROOT = sys.argv[1] if len(sys.argv) > 1 else "."
P = os.path.join(ROOT, "app/src/main/java/io/mycompany/gradiometer/pro")
KT = r'''package io.mycompany.gradiometer.pro

import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.provider.Settings
import android.util.Base64
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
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
import java.io.File
import kotlin.math.*

@Composable
fun RockCard() {
    val ctx = LocalContext.current
    val scope = rememberCoroutineScope()
    val root = remember { File(ctx.filesDir, "rock").apply { mkdirs() } }
    var original by remember { mutableStateOf<Bitmap?>(null) }
    var enhanced by remember { mutableStateOf<Bitmap?>(null) }
    var showEnhanced by remember { mutableStateOf(true) }
    var notes by remember { mutableStateOf("") }
    var analysis by remember { mutableStateOf("") }
    var busy by remember { mutableStateOf(false) }
    var message by remember { mutableStateOf("") }
    var saved by remember { mutableStateOf<List<String>>(history(root)) }

    fun open(read: () -> Bitmap?, after: () -> Unit = {}) {
        busy = true; message = ""
        scope.launch {
            val pair = withContext(Dispatchers.Default) { runCatching { read()!!.let { it to stretch(it) } }.getOrNull() }
            busy = false
            if (pair == null) message = "تعذر فتح الصورة" else {
                original = pair.first; enhanced = pair.second; analysis = ""; notes = ""; after()
            }
        }
    }

    val pick = rememberLauncherForActivityResult(ActivityResultContracts.GetContent()) { uri ->
        if (uri != null) open({
            val o = BitmapFactory.Options().apply { inJustDecodeBounds = true }
            ctx.contentResolver.openInputStream(uri)!!.use { BitmapFactory.decodeStream(it, null, o) }
            var sample = 1
            while (max(o.outWidth, o.outHeight) / sample > 1600) sample *= 2
            ctx.contentResolver.openInputStream(uri)!!.use {
                BitmapFactory.decodeStream(it, null, BitmapFactory.Options().apply { inSampleSize = sample })
            }
        })
    }

    HorizontalDivider()
    Text("🪨 النقوش والصخور", style = MaterialTheme.typography.titleMedium)
    Button(enabled = !busy, onClick = { pick.launch("image/*") }) { Text(if (busy) "جارٍ العمل…" else "اختر صورة") }
    original?.let { source ->
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            FilterChip(!showEnhanced, { showEnhanced = false }, { Text("الأصل") })
            FilterChip(showEnhanced, { showEnhanced = true }, { Text("تمديد لوني") })
        }
        Image((if (showEnhanced) enhanced ?: source else source).asImageBitmap(), "rock", Modifier.fillMaxWidth().aspectRatio(source.width.toFloat() / source.height))
        Text("الألوان المحسنة اصطناعية: قد تُظهر أيضاً الشقوق والرطوبة.", style = MaterialTheme.typography.bodySmall)
        OutlinedTextField(notes, { notes = it.take(1000) }, Modifier.fillMaxWidth(), label = { Text("ملاحظات التوثيق") })
        Button(enabled = !busy, onClick = {
            busy = true; message = ""
            scope.launch {
                val id = Settings.Secure.getString(ctx.contentResolver, Settings.Secure.ANDROID_ID).orEmpty()
                val (code, text) = withContext(Dispatchers.IO) {
                    runCatching {
                        val jpeg = java.io.ByteArrayOutputStream().also { source.compress(Bitmap.CompressFormat.JPEG, 85, it) }
                        val body = JSONObject().put("deviceId", id).put("image", Base64.encodeToString(jpeg.toByteArray(), Base64.NO_WRAP)).toString()
                        val c = java.net.URL(ServerBases.ALL.first() + "/api/studio/rock").openConnection() as java.net.HttpURLConnection
                        try {
                            c.requestMethod = "POST"; c.doOutput = true
                            c.connectTimeout = 12_000; c.readTimeout = 90_000
                            c.setRequestProperty("Content-Type", "application/json")
                            c.outputStream.use { it.write(body.toByteArray()) }
                            c.responseCode to if (c.responseCode == 200) JSONObject(c.inputStream.bufferedReader().use { it.readText() }).getString("text") else ""
                        } finally { c.disconnect() }
                    }.getOrDefault(0 to "")
                }
                busy = false
                if (code == 200) analysis = text else message = when (code) {
                    402 -> "تحليل AI لمشتركي Pro"
                    429 -> "بلغت 5 تحليلات اليوم"
                    else -> "تعذر التحليل ($code)"
                }
            }
        }) { Text("تحليل بالذكاء الاصطناعي (تُرسل الصورة للخادم)") }
        if (analysis.isNotEmpty()) Text(analysis + "\n\nتحليل آلي أولي، وليس رأي مختص.")
        OutlinedButton(onClick = {
            val dir = File(root, java.text.SimpleDateFormat("yyyyMMdd_HHmmss", java.util.Locale.US).format(java.util.Date()))
            message = if (runCatching {
                    dir.mkdirs()
                    File(dir, "original.jpg").outputStream().use { source.compress(Bitmap.CompressFormat.JPEG, 95, it) }
                    enhanced?.let { e -> File(dir, "enhanced.jpg").outputStream().use { e.compress(Bitmap.CompressFormat.JPEG, 95, it) } }
                    File(dir, "record.json").writeText(JSONObject().put("notes", notes).put("analysis", analysis).toString())
                }.isSuccess) "تم الحفظ على الهاتف" else "تعذر الحفظ"
            saved = history(root)
        }) { Text("حفظ التوثيق") }
    }
    if (message.isNotEmpty()) Text(message)
    saved.take(10).forEach { name ->
        TextButton(enabled = !busy, onClick = {
            val dir = File(root, name)
            open({ BitmapFactory.decodeFile(File(dir, "original.jpg").path) }) {
                runCatching { JSONObject(File(dir, "record.json").readText()) }.getOrNull()?.let {
                    notes = it.optString("notes"); analysis = it.optString("analysis")
                }
            }
        }) { Text("↺ $name") }
    }
}

private fun history(root: File): List<String> = root.list()?.toList().orEmpty().sortedDescending()

// decorrelation stretch: تدوير RGB على محاوره الرئيسية وتوحيد تباينها ثم إرجاعه
private fun stretch(src: Bitmap): Bitmap {
    val w = src.width; val h = src.height
    val px = IntArray(w * h).also { src.getPixels(it, 0, w, 0, 0, w, h) }
    fun ch(p: Int, i: Int) = ((p shr (16 - 8 * i)) and 255).toDouble()
    val mean = DoubleArray(3)
    for (p in px) for (i in 0..2) mean[i] += ch(p, i) / px.size
    val a = Array(3) { DoubleArray(3) }
    for (p in px) for (i in 0..2) for (j in 0..2) a[i][j] += (ch(p, i) - mean[i]) * (ch(p, j) - mean[j]) / px.size
    val v = Array(3) { i -> DoubleArray(3) { j -> if (i == j) 1.0 else 0.0 } }
    repeat(12) {
        for ((p, q) in listOf(0 to 1, 0 to 2, 1 to 2)) {
            if (abs(a[p][q]) < 1e-9) continue
            val t = 0.5 * atan2(2 * a[p][q], a[q][q] - a[p][p])
            val c = cos(t); val s = sin(t)
            for (m in arrayOf(a, v)) for (k in 0..2) {
                val x = m[k][p]; val y = m[k][q]; m[k][p] = c * x - s * y; m[k][q] = s * x + c * y
            }
            for (k in 0..2) {
                val x = a[p][k]; val y = a[q][k]; a[p][k] = c * x - s * y; a[q][k] = s * x + c * y
            }
        }
    }
    val t = Array(3) { i -> DoubleArray(3) { j -> (0..2).sumOf { k -> v[i][k] * v[j][k] * 50.0 / sqrt(max(a[k][k], 4.0)) } } }
    val out = IntArray(px.size) { n ->
        val d = DoubleArray(3) { ch(px[n], it) - mean[it] }
        val c = IntArray(3) { i -> (128 + t[i][0] * d[0] + t[i][1] * d[1] + t[i][2] * d[2]).toInt().coerceIn(0, 255) }
        android.graphics.Color.rgb(c[0], c[1], c[2])
    }
    return Bitmap.createBitmap(out, w, h, Bitmap.Config.ARGB_8888)
}
'''
with open(os.path.join(P, "RockCard.kt"), "w", encoding="utf-8") as f: f.write(KT)
F = os.path.join(P, "StudioScreen.kt")
with open(F, encoding="utf-8") as f: c = f.read()
anchor = "ProjectCard(lat, lon) { a, b -> lat = a; lon = b }\n"
if "RockCard()" not in c:
    if c.count(anchor) != 1: sys.exit("rock patch: anchor not found")
    with open(F, "w", encoding="utf-8") as f: f.write(c.replace(anchor, anchor + "        RockCard()\n"))
print(">> Rock art tools added")
