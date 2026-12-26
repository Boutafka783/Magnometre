# Studio — RTI مبسّط (photometric stereo) على الهاتف. يُطبَّق بعد سكربت الوكيل.
import os, sys
ROOT = sys.argv[1] if len(sys.argv) > 1 else "."
P = os.path.join(ROOT, "app/src/main/java/io/mycompany/gradiometer/pro")
KT = r'''package io.mycompany.gradiometer.pro

import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.net.Uri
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
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import java.io.File
import kotlin.math.*

private val CLOCK = listOf("12 (أعلى)", "1:30", "3 (يمين)", "4:30", "6 (أسفل)", "7:30", "9 (يسار)", "10:30")
private const val LIGHT_ELEVATION = 30.0

/** g = البياض × متجه السطح، لكل بكسل. */
private class Relief(val w: Int, val h: Int) {
    val gx = FloatArray(w * h)
    val gy = FloatArray(w * h)
    val gz = FloatArray(w * h)

    // 8 إضاءات متساوية التباعد بارتفاع ثابت: حل المربعات الصغرى يصير جمعاً بسيطاً
    fun add(gray: FloatArray, index: Int) {
        val az = Math.toRadians(index * 45.0)
        val el = Math.toRadians(LIGHT_ELEVATION)
        val kx = (2.0 / (8 * cos(el)) * sin(az)).toFloat()
        val ky = (2.0 / (8 * cos(el)) * cos(az)).toFloat()
        val kz = (1.0 / (8 * sin(el))).toFloat()
        for (i in gray.indices) {
            gx[i] += kx * gray[i]; gy[i] += ky * gray[i]; gz[i] += kz * gray[i]
        }
    }

    fun render(azimuth: Float, elevation: Float, shapeOnly: Boolean): Bitmap {
        val az = Math.toRadians(azimuth.toDouble())
        val el = Math.toRadians(elevation.toDouble())
        val lx = (cos(el) * sin(az)).toFloat()
        val ly = (cos(el) * cos(az)).toFloat()
        val lz = sin(el).toFloat()
        val px = IntArray(w * h) { i ->
            var v = max(0f, gx[i] * lx + gy[i] * ly + gz[i] * lz)
            if (shapeOnly) {
                val n = sqrt(gx[i] * gx[i] + gy[i] * gy[i] + gz[i] * gz[i])
                v = if (n > 1f) v / n * 255f else 0f
            }
            val g = v.toInt().coerceIn(0, 255)
            android.graphics.Color.rgb(g, g, g)
        }
        return Bitmap.createBitmap(px, w, h, Bitmap.Config.ARGB_8888)
    }
}

@Composable
fun RtiCard() {
    val ctx = LocalContext.current
    val scope = rememberCoroutineScope()
    var relief by remember { mutableStateOf<Relief?>(null) }
    var count by remember { mutableStateOf<Int>(0) }
    var busy by remember { mutableStateOf<Boolean>(false) }
    var azimuth by remember { mutableStateOf<Float>(315f) }
    var elevation by remember { mutableStateOf<Float>(25f) }
    var shapeOnly by remember { mutableStateOf<Boolean>(true) }
    var view by remember { mutableStateOf<Bitmap?>(null) }
    var message by remember { mutableStateOf<String>("") }

    fun decode(uri: Uri): Bitmap {
        val o = BitmapFactory.Options().apply { inJustDecodeBounds = true }
        ctx.contentResolver.openInputStream(uri)!!.use { BitmapFactory.decodeStream(it, null, o) }
        var sample = 1
        while (max(o.outWidth, o.outHeight) / sample > 1100) sample *= 2
        return ctx.contentResolver.openInputStream(uri)!!.use {
            BitmapFactory.decodeStream(it, null, BitmapFactory.Options().apply { inSampleSize = sample })!!
        }
    }

    val pick = rememberLauncherForActivityResult(ActivityResultContracts.GetContent()) { uri ->
        if (uri != null) {
            busy = true; message = ""
            scope.launch {
                val ok: Boolean = withContext(Dispatchers.Default) {
                    runCatching {
                        val b = decode(uri)
                        val r = relief ?: Relief(b.width, b.height)
                        require(r.w == b.width && r.h == b.height)
                        val px = IntArray(r.w * r.h).also { b.getPixels(it, 0, r.w, 0, 0, r.w, r.h) }
                        val gray = FloatArray(px.size) { i ->
                            val p = px[i]
                            0.299f * ((p shr 16) and 255) + 0.587f * ((p shr 8) and 255) + 0.114f * (p and 255)
                        }
                        r.add(gray, count)
                        relief = r
                    }.isSuccess
                }
                if (ok) count += 1 else message = "تعذرت الصورة: يجب أن تكون كل الصور بنفس المقاس والاتجاه"
                busy = false
            }
        }
    }

    LaunchedEffect(count, azimuth, elevation, shapeOnly) {
        val r = relief
        view = if (r != null && count == 8) withContext(Dispatchers.Default) { r.render(azimuth, elevation, shapeOnly) } else null
    }

    HorizontalDivider()
    Text("💡 RTI مبسّط للنقوش", style = MaterialTheme.typography.titleMedium)
    Text("ثبّت الهاتف على حامل ولا تحركه. في الظلام النسبي، ضع مصباحاً مائلاً (30° تقريباً عن سطح الصخر) على نفس البعد، وصوّر 8 مرات حسب اتجاهات الساعة.",
        style = MaterialTheme.typography.bodySmall)
    if (count < 8) Button(enabled = !busy, onClick = { pick.launch("image/*") }) {
        Text(if (busy) "جارٍ العمل…" else "صورة ${count + 1}/8: الإضاءة من ${CLOCK[count]}")
    }
    if (count > 0) TextButton(enabled = !busy, onClick = { relief = null; count = 0; message = "" }) { Text("ابدأ من جديد") }
    view?.let { b ->
        Image(b.asImageBitmap(), "relief", Modifier.fillMaxWidth().aspectRatio(b.width.toFloat() / b.height))
        Text("اتجاه الضوء ${azimuth.toInt()}°")
        Slider(azimuth, { azimuth = it }, valueRange = 0f..360f)
        Text("ارتفاع الضوء ${elevation.toInt()}°")
        Slider(elevation, { elevation = it }, valueRange = 5f..85f)
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            FilterChip(shapeOnly, { shapeOnly = true }, { Text("الشكل فقط") })
            FilterChip(!shapeOnly, { shapeOnly = false }, { Text("مع اللون") })
        }
        Text("تقريب للتوثيق، وليس قياساً لعمق النقش. الظلال القوية تشوه النتيجة.", style = MaterialTheme.typography.bodySmall)
        OutlinedButton(onClick = {
            message = if (runCatching {
                    val dir = File(ctx.filesDir, "rock/rti_" + System.currentTimeMillis()).apply { mkdirs() }
                    File(dir, "original.jpg").outputStream().use { b.compress(Bitmap.CompressFormat.JPEG, 95, it) }
                }.isSuccess) "حُفظت في قائمة النقوش (تظهر عند إعادة فتح Studio)" else "تعذر الحفظ"
        }) { Text("حفظ هذا المشهد") }
    }
    if (message.isNotEmpty()) Text(message)
}
'''
with open(os.path.join(P, "RtiCard.kt"), "w", encoding="utf-8") as f: f.write(KT)
F = os.path.join(P, "StudioScreen.kt")
with open(F, encoding="utf-8") as f: c = f.read()
anchor = "        AgentCard(lat, lon)\n"
if "RtiCard()" not in c:
    if c.count(anchor) != 1: sys.exit("rti patch: anchor not found")
    with open(F, "w", encoding="utf-8") as f: f.write(c.replace(anchor, "        RtiCard()\n" + anchor))
print(">> Simplified RTI added")
