# وكيل الإرشاد: زر عائم في كل الصفحات يقرأ نص الصفحة الحالية. يُطبَّق آخر السكربتات.
import os, sys
ROOT = sys.argv[1] if len(sys.argv) > 1 else "."
P = os.path.join(ROOT, "app/src/main/java/io/mycompany/gradiometer")
def sub(name, old, new):
    path = os.path.join(P, name)
    with open(path, encoding="utf-8") as f: c = f.read()
    if new in c: return
    if c.count(old) != 1: sys.exit("guide patch: anchor not found: " + old)
    with open(path, "w", encoding="utf-8") as f: f.write(c.replace(old, new))

KT = r'''package io.mycompany.gradiometer.assistant

import android.view.View
import androidx.compose.ui.node.RootForTest
import androidx.compose.ui.semantics.SemanticsNode
import androidx.compose.ui.semantics.SemanticsProperties
import androidx.compose.ui.semantics.getOrNull

/** نصوص وأزرار الصفحة الظاهرة، دون ما يكتبه المستخدم، مع حجب الأرقام الشبيهة بالإحداثيات. */
fun pageText(view: View): String = runCatching {
    val found = LinkedHashSet<String>()
    fun walk(node: SemanticsNode) {
        node.config.getOrNull(SemanticsProperties.Text)?.forEach { found.add(it.text) }
        node.config.getOrNull(SemanticsProperties.ContentDescription)?.forEach { found.add(it) }
        node.children.forEach { walk(it) }
    }
    walk((view as RootForTest).semanticsOwner.unmergedRootSemanticsNode)
    found.joinToString(" | ").replace(Regex("-?\\d{1,3}\\.\\d{3,}"), "•••").take(3000)
}.getOrDefault("")
'''
with open(os.path.join(P, "assistant/PageText.kt"), "w", encoding="utf-8") as f: f.write(KT)

M = "MainActivity.kt"
sub(M, "var helpShot by remember { mutableStateOf<android.graphics.Bitmap?>(null) }\n",
    "var helpShot by remember { mutableStateOf<android.graphics.Bitmap?>(null) }\n"
    "                        var helpPage by remember { mutableStateOf<String>(\"\") }\n"
    "                        val helpView = androidx.compose.ui.platform.LocalView.current\n")
sub(M, "val openHelp: () -> Unit = {\n",
    "val openHelp: () -> Unit = {\n                            helpPage = io.mycompany.gradiometer.assistant.pageText(helpView)\n")
sub(M, "HelpAssistantDialog(helpShot, state) {", "HelpAssistantDialog(helpShot, state, helpPage) {")
A = "if (tab != 4 && !(tab == 7 && io.mycompany.gradiometer.map.MapFull.on)) {\n"
sub(M, A, """if (!helpOpen) androidx.compose.ui.window.Popup(
                            alignment = androidx.compose.ui.Alignment.BottomEnd,
                            offset = androidx.compose.ui.unit.IntOffset(-32, -220)
                        ) {
                            androidx.compose.material3.SmallFloatingActionButton(onClick = openHelp) { Text("🤖") }
                        }
                        """ + A)
H = "assistant/HelpAssistant.kt"
sub(H, "fun HelpAssistantDialog(screenshot: Bitmap?, state: String, onClose: () -> Unit)",
    "fun HelpAssistantDialog(screenshot: Bitmap?, state: String, page: String, onClose: () -> Unit)")
sub(H, ".apply { if (attach && screenshot != null)",
    ".apply { if (attach && page.isNotBlank()) put(\"page\", page) }\n                .apply { if (attach && screenshot != null)")
sub(H, "تُرسل صورتها", "تُرسل صورتها ونصوصها")
print(">> Page guide agent added")

# ---- ضغط الأزرار بموافقة المستخدم ----
PRESS = r"""package io.mycompany.gradiometer.assistant

import android.view.View
import androidx.compose.ui.node.RootForTest
import androidx.compose.ui.semantics.SemanticsActions
import androidx.compose.ui.semantics.SemanticsNode
import androidx.compose.ui.semantics.SemanticsProperties
import androidx.compose.ui.semantics.getOrNull
import java.lang.ref.WeakReference

object HelpMemory {
    var chat: List<Pair<String, String>> = emptyList()
    var view: WeakReference<View>? = null
}

/** لا يضغط المساعد أزرار الدفع أو الحذف أو الإرسال أبداً، فالمستخدم يضغطها بنفسه. */
private val NEVER = listOf("شراء", "اشتر", "دفع", "ادفع", "حذف", "احذف", "امسح", "مسح الكل", "إرسال", "أرسل", "نشر", "انشر",
    "buy", "purchase", "pay", "subscribe", "delete", "remove", "clear", "erase", "send", "publish")

private fun clickables(view: View): Map<String, () -> Boolean> {
    val found = LinkedHashMap<String, () -> Boolean>()
    val repeated = HashSet<String>()
    fun walk(node: SemanticsNode) {
        val click = node.config.getOrNull(SemanticsActions.OnClick)?.action
        if (click != null && node.config.getOrNull(SemanticsProperties.Disabled) == null) {
            val text = node.config.getOrNull(SemanticsProperties.Text)?.joinToString(" ") { it.text }.orEmpty()
            val label = text.ifBlank { node.config.getOrNull(SemanticsProperties.ContentDescription)?.joinToString(" ").orEmpty() }
                .replace(Regex("\\s+"), " ").trim().take(60)
            if (label.isNotEmpty() && NEVER.none { label.contains(it, ignoreCase = true) }) {
                if (found.put(label, click) != null) repeated.add(label)
            }
        }
        node.children.forEach { walk(it) }
    }
    walk((view as RootForTest).semanticsOwner.rootSemanticsNode)
    repeated.forEach { found.remove(it) }   // two buttons with one name: do not guess
    return found
}

fun pageButtons(): List<String> = runCatching {
    HelpMemory.view?.get()?.let { clickables(it).keys.take(40) } ?: emptyList()
}.getOrDefault(emptyList())

/** يُنفَّذ بعد إغلاق نافذة المساعد، على الشاشة التي خلفها. */
fun pressButton(label: String, done: (Boolean) -> Unit) {
    val view = HelpMemory.view?.get() ?: return done(false)
    view.postDelayed({ done(runCatching { clickables(view)[label]?.invoke() == true }.getOrDefault(false)) }, 400)
}
"""
with open(os.path.join(P, "assistant/PressButton.kt"), "w", encoding="utf-8") as f: f.write(PRESS)
sub("assistant/PageText.kt", "fun pageText(view: View): String = runCatching {\n",
    "fun pageText(view: View): String = runCatching {\n    HelpMemory.view = java.lang.ref.WeakReference(view)\n")
sub(H, "var chat by remember { mutableStateOf<List<Pair<String, String>>>(emptyList()) }\n",
    "var chat by remember { mutableStateOf(HelpMemory.chat) }\n    LaunchedEffect(chat) { HelpMemory.chat = chat }\n    var pending by remember { mutableStateOf<String?>(null) }\n")
sub(H, "        busy = true\n        error = null\n", "        busy = true\n        error = null\n        pending = null\n")
sub(H, ".apply { if (attach && page.isNotBlank()) put(\"page\", page) }\n",
    ".apply { if (attach && page.isNotBlank()) put(\"page\", page) }\n                .apply { if (attach) put(\"buttons\", JSONArray(pageButtons())) }\n")
sub(H, "                chat = history + (\"assistant\" to reply)\n",
    "                chat = history + (\"assistant\" to reply)\n                pending = JSONObject(text).optString(\"action\").ifBlank { null }\n")
sub(H, "                if (busy) LinearProgressIndicator",
    """                pending?.let { label ->
                    Text(t("هل أضغط «$label»؟", "Press “$label”?"))
                    Row {
                        TextButton(onClick = {
                            pending = null
                            val app = ctx.applicationContext
                            val ok = t("تم. افتح 🤖 للمتابعة.", "Done. Open 🤖 to continue.")
                            val no = t("تعذر ضغط الزر، اضغطه بنفسك.", "Could not press it, please tap it yourself.")
                            onClose()
                            pressButton(label) { pressed -> android.widget.Toast.makeText(app, if (pressed) ok else no, android.widget.Toast.LENGTH_SHORT).show() }
                        }) { Text(t("اضغط", "Press")) }
                        TextButton(onClick = { pending = null }) { Text(t("لا", "No")) }
                    }
                }
                if (busy) LinearProgressIndicator""")
print(">> Assistant button press added")
