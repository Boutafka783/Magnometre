#!/usr/bin/env python3
"""زر تكبير/تصغير لشاشات الرسم (ملء الشاشة، تحريك بالإصبع). يُشغَّل بعد باتش التخطيط."""
import sys
from pathlib import Path

root = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
pkg = root / "app/src/main/java/io/mycompany/gradiometer/bluetooth"

KT = r'''package io.mycompany.gradiometer.bluetooth

import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.gestures.detectTransformGestures
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxScope
import androidx.compose.foundation.layout.displayCutoutPadding
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.SideEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableFloatStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.clipToBounds
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.platform.LocalView
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.compose.ui.window.Dialog
import androidx.compose.ui.window.DialogProperties
import androidx.compose.ui.window.DialogWindowProvider
import androidx.core.view.WindowCompat
import androidx.core.view.WindowInsetsCompat
import androidx.core.view.WindowInsetsControllerCompat

/**
 * صندوق رسم مع زر تكبير.
 * gestures = true: يضيف تكبيراً بإصبعين وتحريكاً (للرسوم التي ليس لها إيماءات خاصة).
 */
@Composable
internal fun FullscreenBox(
    modifier: Modifier = Modifier,
    gestures: Boolean = false,
    background: Color = Color(0xFF070B18),
    buttonAt: Alignment = Alignment.TopStart,
    content: @Composable BoxScope.() -> Unit
) {
    var open by rememberSaveable { mutableStateOf(false) }
    Box(modifier) {
        content()
        CornerButton("⛶", Modifier.align(buttonAt)) { open = true }
    }
    if (open) FullscreenDialog(gestures, background, { open = false }, content)
}

/** ملء الشاشة: الرسم فقط + زر تصغير. زر الرجوع في الهاتف يغلقها أيضاً. */
@Composable
internal fun FullscreenDialog(
    gestures: Boolean,
    background: Color,
    onClose: () -> Unit,
    content: @Composable BoxScope.() -> Unit
) {
    Dialog(
        onDismissRequest = onClose,
        properties = DialogProperties(usePlatformDefaultWidth = false, decorFitsSystemWindows = false)
    ) {
        // إخفاء شريط الحالة وأزرار النظام (تظهر مؤقتاً بالسحب من الحافة)
        val view = LocalView.current
        SideEffect {
            val window = (view.parent as? DialogWindowProvider)?.window ?: return@SideEffect
            window.setLayout(
                android.view.ViewGroup.LayoutParams.MATCH_PARENT,
                android.view.ViewGroup.LayoutParams.MATCH_PARENT
            )
            if (android.os.Build.VERSION.SDK_INT >= 28) {
                window.attributes = window.attributes.apply {
                    layoutInDisplayCutoutMode =
                        android.view.WindowManager.LayoutParams.LAYOUT_IN_DISPLAY_CUTOUT_MODE_SHORT_EDGES
                }
            }
            WindowCompat.getInsetsController(window, view).apply {
                systemBarsBehavior = WindowInsetsControllerCompat.BEHAVIOR_SHOW_TRANSIENT_BARS_BY_SWIPE
                hide(WindowInsetsCompat.Type.systemBars())
            }
        }

        var zoom by remember { mutableFloatStateOf(1f) }
        var pan by remember { mutableStateOf(Offset.Zero) }
        val move = if (!gestures) Modifier else Modifier.pointerInput(Unit) {
            detectTransformGestures { centroid, drag, change, _ ->
                val next = (zoom * change).coerceIn(1f, 8f)
                val k = next / zoom
                val rel = centroid - Offset(size.width / 2f, size.height / 2f)
                val p = rel - (rel - pan) * k + drag
                val mx = size.width * (next - 1f) / 2f
                val my = size.height * (next - 1f) / 2f
                zoom = next
                pan = Offset(p.x.coerceIn(-mx, mx), p.y.coerceIn(-my, my))
            }
        }

        Box(Modifier.fillMaxSize().background(background).displayCutoutPadding()) {
            Box(Modifier.fillMaxSize().clipToBounds().then(move)) {
                Box(
                    Modifier.fillMaxSize().graphicsLayer {
                        scaleX = zoom; scaleY = zoom
                        translationX = pan.x; translationY = pan.y
                    },
                    content = content
                )
            }
            CornerButton("✕", Modifier.align(Alignment.TopStart), onClose)
        }
    }
}

@Composable
private fun CornerButton(icon: String, modifier: Modifier, onClick: () -> Unit) {
    Box(
        modifier
            .padding(6.dp)
            .size(40.dp)
            .clip(RoundedCornerShape(10.dp))
            .background(Color.Black.copy(alpha = 0.55f))
            .clickable(onClick = onClick),
        contentAlignment = Alignment.Center
    ) { Text(icon, color = Color.White, fontSize = 20.sp) }
}
'''


def match(s, i, a, b):
    d = 0
    for j in range(i, len(s)):
        if s[j] == a:
            d += 1
        elif s[j] == b:
            d -= 1
            if d == 0:
                return j
    sys.exit("fullscreen patch: أقواس غير متوازنة")


def wrap_canvas(s, i, args):
    """يلفّ استدعاء Canvas(...) { ... } الذي يبدأ عند i داخل FullscreenBox."""
    par = match(s, s.index("(", i), "(", ")")
    end = match(s, s.index("{", par), "{", "}") + 1
    return s[:i] + "FullscreenBox(" + args + ") {\n" + s[i:end] + "\n}" + s[end:]


def need(s, text, start=0):
    i = s.find(text, start)
    if i < 0:
        sys.exit("fullscreen patch: لم أجد: " + text)
    return i


def edit(name, fn):
    f = pkg / name
    s = f.read_text(encoding="utf-8")
    if "Fullscreen" in s:
        return
    f.write_text(fn(s), encoding="utf-8")
    print("fullscreen patch:", name)


def live(s):
    call = need(s, "            SquaresGrid(\n")
    box = s.rfind("Box(Modifier.weight(1f)", 0, call)
    if box < 0:
        sys.exit("fullscreen patch: لم أجد صندوق البحث الحي")
    brace = need(s, "{\n", box)
    return (s[:box] + "FullscreenBox(Modifier.weight(1f).fillMaxWidth().clip(RoundedCornerShape(10.dp))"
            ".background(ProMapBg), gestures = true, background = ProMapBg) " + s[brace:])


def fill_screen(s):
    """في وضع التكبير: النسب الحقيقية للأرض دائماً (بلا قصّ 0.6–1.6 وبلا تمديد)."""
    old = "val aspect = (if (state.turns % 2 == 0) raw else 1f / raw).coerceIn(0.6f, 1.6f)"
    need(s, old)
    return s.replace(old, "val trueAspect = if (state.turns % 2 == 0) raw else 1f / raw\n"
                     "                val aspect = if (fullMap) trueAspect else trueAspect.coerceIn(0.6f, 1.6f)", 1)


def survey(s):
    s = fill_screen(s)
    for imp in ("layout.padding", "layout.fillMaxSize"):
        line = "import androidx.compose.foundation." + imp + "\n"
        if line not in s:
            s = s.replace("import ", line + "import ", 1)
    if "import androidx.compose.ui.unit.dp\n" not in s:
        s = s.replace("import ", "import androidx.compose.ui.unit.dp\nimport ", 1)
    # الزر في سطر أزرار الخريطة حتى لا يظهر داخل الصورة المحفوظة
    row = need(s, 'MapButton(if (view3d) "2D" else "3D")')
    s = s[:row] + 'MapButton(tr("⛶ تكبير", "⛶ Full screen")) { fullMap = true }\n            ' + s[row:]
    marker = "Modifier.weight(1f).fillMaxWidth().background(Color(0xFF070B18)).clipToBounds()"
    m = need(s, marker)
    box = s.rfind("Box(", 0, m)
    brace = need(s, "{", m + len(marker))
    end = match(s, brace, "{", "}") + 1
    body = s[brace:end]
    new = (
        "val mapContent: @Composable androidx.compose.foundation.layout.BoxScope.() -> Unit = " + body + "\n"
        "        Box(\n            " + marker + ",\n            content = mapContent\n        )\n"
        "        if (fullMap) FullscreenDialog(false, Color(0xFF070B18), { fullMap = false }) { Box(Modifier.fillMaxSize().padding(top = 52.dp), content = mapContent) }"
    )
    s = s[:box] + new + s[end:]
    col = need(s, "    Column(modifier, verticalArrangement = Arrangement.spacedBy(3.dp)) {")
    return s[:col] + "    var fullMap by androidx.compose.runtime.saveable.rememberSaveable { androidx.compose.runtime.mutableStateOf(false) }\n\n" + s[col:] \
        if "import androidx.compose.runtime.setValue" in s else \
        s[:col].replace("import ", "import androidx.compose.runtime.setValue\nimport ", 1) + \
        "    var fullMap by androidx.compose.runtime.saveable.rememberSaveable { androidx.compose.runtime.mutableStateOf(false) }\n\n" + s[col:]


def final(s):
    start = need(s, "                if (view3d) {\n                    Canvas(")
    second = need(s, "Canvas(", need(s, "} else {\n                    Canvas(", start))
    s = wrap_canvas(s, second, "Modifier.fillMaxSize()")
    first = need(s, "Canvas(", start)
    return wrap_canvas(s, first, "Modifier.fillMaxSize()")


def metal(s):
    for fn, bg in (("private fun ColorPanel(", "Color.Black"), ("private fun ScopePanel(", "Color(0xFF04140B)")):
        i = need(s, "Canvas(Modifier.fillMaxSize())", need(s, fn))
        s = wrap_canvas(s, i, f"Modifier.fillMaxSize(), gestures = true, background = {bg}, buttonAt = Alignment.CenterStart")
    return s


(pkg / "FullscreenBox.kt").write_text(KT, encoding="utf-8")
edit("LiveSearchScreen.kt", live)
edit("SurveyMap.kt", survey)
edit("FinalInspectionScreen.kt", final)
edit("MetalDetectorScreen.kt", metal)
print("fullscreen patch: تم")
