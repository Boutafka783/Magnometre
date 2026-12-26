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
