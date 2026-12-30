#!/usr/bin/env python3
"""ترتيب واجهة البحث الحي والتبويبات مثل الموقع. تغيير تخطيط فقط.
الاستعمال (آخر خطوة بعد كل الرقع): python3 gradiometer_ui_patch.py ."""
import sys
from pathlib import Path

base = Path(sys.argv[1] if len(sys.argv) > 1 else ".") / "app/src/main/java/io/mycompany/gradiometer"
MARK = "// UI-LAYOUT-WEB"

def find(s, key, start=0):
    i = s.find(key, start)
    if i < 0:
        sys.exit(f"UI patch: لم أجد المرساة: {key}")
    return i

def line_start(s, i):
    return s.rfind("\n", 0, i) + 1

# ---------------------------------------------------------- شاشة البحث الحي
live = base / "bluetooth/LiveSearchScreen.kt"
s = live.read_text(encoding="utf-8")
if MARK not in s:
    # 1) فصل زر الإعدادات وزر المعايرة عن سطر الحالة
    top = line_start(s, find(s, "// ---- الشريط العلوي"))
    prog = line_start(s, find(s, "if (g.phase != LivePhase.Idle) {\n            LinearProgressIndicator", top))
    bar = s[top:prog]
    calib = bar[line_start(bar, bar.rfind("FilledTonalButton(")):bar.rfind("\n        }") + 1]
    calib = calib.replace("FilledTonalButton(", "OutlinedButton(", 1)
    calib = calib.replace("modifier = Modifier.height(40.dp),", "modifier = Modifier.fillMaxWidth(),")
    calib = calib.replace('Text("🎯", fontSize = 18.sp, maxLines = 1)',
        'Text(if (io.mycompany.gradiometer.i18n.AppLanguage.english) "🎯 Calibrate" else "🎯 المعايرة", maxLines = 1)')
    status = '''        // ---- حالة الجلسة ----
        Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
            Box(Modifier.size(10.dp).clip(CircleShape).background(connColor))
            Spacer(Modifier.width(8.dp))
            Text(statusText, style = MaterialTheme.typography.bodyMedium, fontWeight = FontWeight.SemiBold)
        }
'''
    s = s[:top] + status + s[prog:]

    # 2) العنوان + الإعدادات في أعلى الشاشة
    col = find(s, "verticalArrangement = Arrangement.spacedBy(8.dp)\n    ) {\n", find(s, "fun LiveSearchScreen("))
    at = find(s, ") {\n", col) + 4
    header = '''        ''' + MARK + '''
        Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
            Text(
                if (io.mycompany.gradiometer.i18n.AppLanguage.english) "Live scan" else "المسح الحي",
                style = MaterialTheme.typography.titleLarge,
                fontWeight = FontWeight.Bold,
                modifier = Modifier.weight(1f)
            )
            FilledTonalButton(onClick = { showSettings = true }) { Text("⚙️ الإعدادات", maxLines = 1) }
        }
'''
    s = s[:at] + header + s[at:]

    # 3) زر المعايرة (🎯) في شريط أدوات فوق الشبكة
    grid = line_start(s, find(s, "// ---- المربعات: كل المساحة المتبقية"))
    s = s[:grid] + calib + "\n" + s[grid:]

    # 4) الأزرار السفلية: سطر للبحث، وسطر للإنهاء وإعادة
    ctl = find(s, "// ---- أزرار التحكم ----")
    end = find(s, "// ============================================================== مكوّنات الشاشة الرئيسية", ctl)
    block = s[ctl:end]
    def swap(old, new):
        global block
        find(block, old)
        block = block.replace(old, new, 1)
    swap("modifier = Modifier.weight(2f)) {", "modifier = Modifier.fillMaxWidth()) {")
    fin = line_start(block, find(block, "FilledTonalButton(\n                onClick = gridVm::finishEarly"))
    swap(block[fin:find(block, "FilledTonalButton(", fin)],
         "        }\n        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(8.dp)) {\n")
    swap("Modifier.weight(1.4f)", "Modifier.weight(1f)")
    s = s[:ctl] + block + s[end:]
    live.write_text(s, encoding="utf-8")

# ---------------------------------------------------------- التبويبات: سطران
main = base / "MainActivity.kt"
m = main.read_text(encoding="utf-8")
if MARK not in m:
    a = line_start(m, find(m, "ScrollableTabRow(selectedTabIndex = tab"))
    b = line_start(m, find(m, "// تبويب المجتمع لا يعتمد على البلوتوث", a))
    tabs = '''                        ''' + MARK + '''
                        // -1 = المساعد ، بنفس ترتيب الموقع
                        listOf(listOf(-1, 0, 1, 2, 4, 3), listOf(6, 7, 8, 5)).forEach { line ->
                            androidx.compose.foundation.layout.Row(Modifier.fillMaxWidth()) {
                                line.forEach { i ->
                                    androidx.compose.material3.Surface(
                                        onClick = { if (i < 0) openHelp() else tab = i },
                                        color = if (tab == i) MaterialTheme.colorScheme.secondaryContainer
                                                else MaterialTheme.colorScheme.surface,
                                        modifier = Modifier.weight(1f).height(52.dp)
                                    ) {
                                        androidx.compose.foundation.layout.Box(
                                            contentAlignment = androidx.compose.ui.Alignment.Center
                                        ) {
                                            Text(
                                                if (i >= 0) TAB_TITLES[i]
                                                else if (io.mycompany.gradiometer.i18n.AppLanguage.english) "💬 Help"
                                                else "💬 المساعد",
                                                fontSize = 10.sp,
                                                lineHeight = 13.sp,
                                                maxLines = 3,
                                                textAlign = TextAlign.Center,
                                                color = MaterialTheme.colorScheme.primary
                                            )
                                        }
                                    }
                                }
                            }
                        }
                        androidx.compose.material3.HorizontalDivider()

'''
    m = m[:a] + tabs + m[b:]
    for imp in ("androidx.compose.foundation.layout.fillMaxWidth", "androidx.compose.foundation.layout.height"):
        if f"import {imp}\n" not in m:
            m = m.replace("\nimport ", f"\nimport {imp}\nimport ", 1)
    main.write_text(m, encoding="utf-8")
print("✅ UI layout patch applied")
