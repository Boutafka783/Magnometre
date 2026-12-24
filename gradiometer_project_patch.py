# Studio — ربط المسح بالموقع، مشاريع محفوظة، تقرير PDF مع إخفاء الإحداثيات (بعد سكربت التضاريس)
import os, sys
ROOT = sys.argv[1] if len(sys.argv) > 1 else "."
P = os.path.join(ROOT, "app/src/main/java/io/mycompany/gradiometer/pro")
def sub(name, old, new):
    path = os.path.join(P, name)
    with open(path, encoding="utf-8") as f: c = f.read()
    if new in c: return
    if c.count(old) != 1: sys.exit("project patch: anchor not found: " + old)
    with open(path, "w", encoding="utf-8") as f: f.write(c.replace(old, new))

KT = r'''package io.mycompany.gradiometer.pro

import android.graphics.*
import android.graphics.pdf.PdfDocument
import android.text.StaticLayout
import android.text.TextPaint
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.layout.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import io.mycompany.gradiometer.bluetooth.SurveyStore
import org.json.JSONArray
import org.json.JSONObject
import java.io.File

@Composable
fun ProjectCard(lat: String, lon: String, onLocation: (String, String) -> Unit) {
    val ctx = LocalContext.current
    val surveys = remember { SurveyStore.list(ctx, null) }
    val store = remember { File(ctx.filesDir, "research_projects.json") }
    var projects by remember { mutableStateOf(runCatching { JSONArray(store.readText()) }.getOrDefault(JSONArray())) }
    var path by remember { mutableStateOf("") }
    var notes by remember { mutableStateOf("") }
    var hide by remember { mutableStateOf(true) }
    var menu by remember { mutableStateOf(false) }
    var message by remember { mutableStateOf("") }
    val survey = surveys.firstOrNull { it.file.path == path }

    val pdf = rememberLauncherForActivityResult(ActivityResultContracts.CreateDocument("application/pdf")) { uri ->
        if (uri != null) message = if (runCatching {
                ctx.contentResolver.openOutputStream(uri)!!.use { out ->
                    val doc = report(path, lat.toDoubleOrNull(), lon.toDoubleOrNull(), notes, hide)
                    try { doc.writeTo(out) } finally { doc.close() }
                }
            }.isSuccess) "تم حفظ التقرير" else "تعذر إنشاء التقرير"
    }

    HorizontalDivider()
    Text("📁 المشروع البحثي", style = MaterialTheme.typography.titleMedium)
    Text("المسوحات لا تسجل GPS: الموقع أعلاه يحدده أنت.", style = MaterialTheme.typography.bodySmall)
    OutlinedButton(onClick = { menu = true }) { Text(survey?.name ?: "اختر مسحاً أرضياً") }
    DropdownMenu(menu, { menu = false }) {
        surveys.forEach { s -> DropdownMenuItem({ Text(s.name) }, { path = s.file.path; menu = false }) }
    }
    OutlinedTextField(notes, { notes = it.take(1000) }, Modifier.fillMaxWidth(), label = { Text("ملاحظات") })
    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
        Switch(hide, { hide = it }); Text("إخفاء الإحداثيات في التقرير")
    }
    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
        Button(enabled = survey != null, onClick = {
            val p = JSONObject().put("name", survey!!.name).put("survey", path).put("lat", lat).put("lon", lon).put("notes", notes)
            val next = JSONArray().put(p)
            for (i in 0 until projects.length()) projects.getJSONObject(i).let { if (it.optString("survey") != path) next.put(it) }
            projects = next
            message = if (runCatching { store.writeText(next.toString()) }.isSuccess) "تم حفظ المشروع" else "تعذر الحفظ"
        }) { Text("حفظ") }
        Button(enabled = survey != null, onClick = { pdf.launch("archaeology_report.pdf") }) { Text("تقرير PDF") }
    }
    if (message.isNotEmpty()) Text(message)
    for (i in 0 until projects.length()) projects.getJSONObject(i).let { p ->
        TextButton(onClick = {
            path = p.optString("survey"); notes = p.optString("notes"); onLocation(p.optString("lat"), p.optString("lon"))
        }) { Text("↺ " + p.optString("name")) }
    }
}

private fun report(path: String, lat: Double?, lon: Double?, notes: String, hide: Boolean): PdfDocument {
    val s = SurveyStore.load(File(path))!!
    val grid = s.s1.mapIndexed { r, row ->
        FloatArray(row.size) { c -> if (s.meta.kind == "gradiometer") row[c] - (s.s2.getOrNull(r)?.getOrNull(c) ?: Float.NaN) else row[c] }
    }
    val values = grid.flatMap { it.filter { v -> v.isFinite() } }
    val min = values.minOrNull() ?: 0f
    val max = values.maxOrNull() ?: 0f
    val doc = PdfDocument()
    val text = TextPaint(Paint.ANTI_ALIAS_FLAG).apply { textSize = 11f; color = Color.BLACK }
    val fill = Paint()
    var number = 1
    var page = doc.startPage(PdfDocument.PageInfo.Builder(595, 842, number).create())
    var y = 40f
    fun space(h: Float) {
        if (y + h <= 800f) return
        doc.finishPage(page); number++
        page = doc.startPage(PdfDocument.PageInfo.Builder(595, 842, number).create()); y = 40f
    }
    fun write(t: String) {
        val l = StaticLayout.Builder.obtain(t, 0, t.length, text, 515).build()
        space(l.height + 8f)
        page.canvas.save(); page.canvas.translate(40f, y); l.draw(page.canvas); page.canvas.restore()
        y += l.height + 8f
    }
    write("Gradiometer — تقرير بحثي: ${s.meta.name}")
    write(if (hide || lat == null || lon == null) "الموقع: محجوب" else "الموقع (حدده المستخدم): $lat, $lon")
    write("خطوط: ${grid.size} · طول الخط: ${s.config.lineLengthM} م · التباعد: ${s.config.lineSpacingM} م\nأدنى قراءة: $min · أعلى قراءة: $max")
    space(260f)
    val cols = grid.maxOfOrNull { it.size } ?: 1
    grid.forEachIndexed { r, row -> row.forEachIndexed { c, v ->
        val k = if (v.isFinite() && max > min) (v - min) / (max - min) else 0.5f
        fill.color = Color.rgb((255 * k).toInt(), 80, (255 * (1 - k)).toInt())
        page.canvas.drawRect(40f + c * 515f / cols, y + r * 240f / grid.size, 40f + (c + 1) * 515f / cols, y + (r + 1) * 240f / grid.size, fill)
    } }
    y += 250f
    write("أزرق: قراءة منخفضة · أحمر: مرتفعة")
    if (notes.isNotBlank()) write("ملاحظات: $notes")
    val here = lat to lon
    fun picture(title: String, b: Bitmap) {
        write(title); space(250f)
        page.canvas.drawBitmap(b, null, RectF(40f, y, 280f, y + 240f), null); y += 250f
    }
    StudioState.change?.takeIf { StudioState.changeAt == here }?.let {
        picture("تغير Sentinel-2 ${StudioState.changeLabel} (أحمر نقص، أزرق زيادة)\nContains modified Copernicus Sentinel data", it)
    }
    StudioState.terrain?.takeIf { StudioState.terrainAt == here }?.let {
        picture("تظليل التضاريس 6×6 كم — Copernicus DEM 30 m\n© DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018, provided under COPERNICUS by the European Union and ESA; all rights reserved.", it)
    }
    write("القيود: الشذوذ المغناطيسي أو التغير الفضائي لا يثبت وجود قبر أو معدن أو منشأة أثرية. لا تحفر. أحل النتائج المهمة إلى مختصين والجهات الأثرية.")
    doc.finishPage(page)
    return doc
}
'''
with open(os.path.join(P, "ProjectCard.kt"), "w", encoding="utf-8") as f: f.write(KT)
sub("StudioScreen.kt", "var lon: Double? = null }",
    "var lon: Double? = null; var change: android.graphics.Bitmap? = null; var changeLabel = \"\"; var changeAt: Pair<Double?, Double?>? = null; var terrain: android.graphics.Bitmap? = null; var terrainAt: Pair<Double?, Double?>? = null }")
sub("StudioScreen.kt", "if (bitmap != null) result = bitmap to caption\n",
    "if (bitmap != null) { result = bitmap to caption; StudioState.change = bitmap; StudioState.changeAt = y to x; StudioState.changeLabel = \"$metric $from → $to\" }\n")
sub("TerrainCard.kt", "            busy = false\n",
    "            busy = false\n            views?.let { StudioState.terrain = it.first; StudioState.terrainAt = y to x }\n")
A = "ولا تُرى الأجسام المدفونة مباشرة.\",\n                style = MaterialTheme.typography.bodySmall)\n        }\n"
sub("StudioScreen.kt", A, A + "        ProjectCard(lat, lon) { a, b -> lat = a; lon = b }\n")
print(">> Projects and report added")
