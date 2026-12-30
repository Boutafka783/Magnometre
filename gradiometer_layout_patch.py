#!/usr/bin/env python3
"""ترتيب أزرار شاشة البحث الحي مثل الموقع (تغيير تخطيط فقط). يُشغَّل بعد كل الباتشات."""
import sys
from pathlib import Path

root = Path(sys.argv[1] if len(sys.argv) > 1 else ".") / "app/src/main"
screen = root / "java/io/mycompany/gradiometer/bluetooth/LiveSearchScreen.kt"
src = screen.read_text(encoding="utf-8")

if "layout_live_title" in src:
    sys.exit(0)

def pos(marker, start=0):
    i = src.find(marker, start)
    if i < 0:
        sys.exit("layout patch: لم أجد: " + marker)
    return i

def line_start(i):
    return src.rfind("\n", 0, i) + 1

# 1) العنوان + الإعدادات + المعايرة في الأعلى، ثم اختيار الوضع، ثم الحالة
col = pos("verticalArrangement = Arrangement.spacedBy(8.dp)\n    ) {\n", pos("    Column(\n        modifier = modifier"))
body = pos("    ) {\n", col) + len("    ) {\n")
status = line_start(pos("// ---- الشريط العلوي"))
buttons = line_start(pos("Spacer(Modifier.width(8.dp))\n            FilledTonalButton(", status))
after = line_start(pos("if (g.phase != LivePhase.Idle) {\n            LinearProgressIndicator", buttons))

modes = src[body:status]
status_row = src[status:buttons] + "        }\n"
actions = src[buttons:src.rfind("        }\n", buttons, after)]
actions = actions.replace("Spacer(Modifier.width(8.dp))", "Spacer(Modifier.width(8.dp))", 1)
actions = actions.replace('Text("⚙️", fontSize = 18.sp', 'Text("⚙️ الإعدادات", fontSize = 14.sp')
actions = actions.replace('Text("🎯", fontSize = 18.sp', 'Text(stringResource(R.string.layout_calibrate), fontSize = 14.sp')

header = (
    "        Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {\n"
    "            Text(\n"
    "                stringResource(R.string.layout_live_title),\n"
    "                style = MaterialTheme.typography.titleLarge,\n"
    "                fontWeight = FontWeight.Bold,\n"
    "                maxLines = 1,\n"
    "                modifier = Modifier.weight(1f)\n"
    "            )\n" + actions + "        }\n"
)
src = src[:body] + header + modes + status_row + src[after:]

# 2) الأزرار السفلية: «ابدأ البحث» بعرض كامل، وتحته «إنهاء» و«إعادة» متساويان
start = line_start(pos("Button(onClick = gridVm::toggle"))
src = src[:start] + src[start:].replace(
    "modifier = Modifier.weight(2f)) {", "modifier = Modifier.fillMaxWidth().height(48.dp)) {", 1
).replace(
    "            FilledTonalButton(\n                onClick = gridVm::finishEarly,",
    "        }\n        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(8.dp)) {\n"
    "            FilledTonalButton(\n                onClick = gridVm::finishEarly,", 1
).replace("modifier = Modifier.weight(1.4f)", "modifier = Modifier.weight(1f).height(48.dp)", 1
).replace(
    "enabled = g.phase != LivePhase.Idle,\n                modifier = Modifier.weight(1f)\n",
    "enabled = g.phase != LivePhase.Idle,\n                modifier = Modifier.weight(1f).height(48.dp)\n", 1)
screen.write_text(src, encoding="utf-8")

for folder, title, cal in (("values", "Live scan", "🎯 Calibrate"), ("values-ar", "المسح الحي", "🎯 معايرة")):
    f = root / "res" / folder / "strings.xml"
    x = f.read_text(encoding="utf-8")
    add = f'    <string name="layout_live_title">{title}</string>\n    <string name="layout_calibrate">{cal}</string>\n'
    f.write_text(x.replace("</resources>", add + "</resources>"), encoding="utf-8")
print("layout patch: تم")
