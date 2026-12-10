#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# ==============================================================================
# gradiometer_analytics_patch.py  —  يضيف Firebase Analytics (GA4) لتطبيق Gradiometer
#
# التشغيل (بعد python setup.py):
#     python gradiometer_analytics_patch.py              # يكتشف المجلد تلقائياً (. أو ./Gradiometer)
#     python gradiometer_analytics_patch.py <مجلد المشروع>
#
# ماذا يفعل:
#   1) app/build.gradle.kts : إضافة firebase-analytics (الإصدار من firebase-bom الموجود)
#   2) AnalyticsTracker.kt  : غلاف آمن (لا ينهار التطبيق إن تعطّل Analytics)
#   3) MainActivity.kt      : تهيئة Analytics عند التشغيل
#   4) أحداث مخصصة (دون أي بيانات شخصية):
#        paywall_shown      عند ظهور نافذة الدفع (أول اتصال)
#        connect_attempt    عند محاولة الاتصال بالجهاز (mode = BLE / AUTO / SPP)
#        live_search_start  عند بدء بحث مباشر جديد
#
# الأحداث التلقائية بلا كود: first_open, session_start, user_engagement ... وهي التي
# تملأ Users / Active users / Realtime في Firebase Console.
#
# آمن للتشغيل أكثر من مرة. كل استبدال يتطلب تطابقاً واحداً بالضبط وإلا يتوقف بخطأ واضح.
# يحتاج مشروع Firebase الخاص بـ Gradiometer (io.mycompany.gradiometer) مع تفعيل Google Analytics.
# ==============================================================================
import os
import sys


def _find_root():
    if len(sys.argv) > 1:
        return sys.argv[1]
    for cand in (".", "Gradiometer"):
        if os.path.exists(os.path.join(cand, "app", "build.gradle.kts")):
            return cand
    raise SystemExit("GA: project not found (run from the project root, from the folder that contains Gradiometer/, or pass the folder)")


ROOT = _find_root()
PKG_DIR = os.path.join(ROOT, "app", "src", "main", "java", "io", "mycompany", "gradiometer")
BT_DIR = os.path.join(PKG_DIR, "bluetooth")
LOG = "io.mycompany.gradiometer.AnalyticsTracker"


def _read(path):
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def _write(path, text):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def replace_once(path, old, new, marker):
    if not os.path.exists(path):
        raise SystemExit("GA: file not found: {}".format(path))
    text = _read(path)
    if marker in text:
        print("   = already applied: {}".format(os.path.relpath(path, ROOT)))
        return
    n = text.count(old)
    if n != 1:
        raise SystemExit("GA: expected exactly one match in {}: {!r} (found {})".format(path, old[:70], n))
    _write(path, text.replace(old, new, 1))
    print("   + patched: {}".format(os.path.relpath(path, ROOT)))


# ---- 1) Gradle ---------------------------------------------------------------
replace_once(
    os.path.join(ROOT, "app", "build.gradle.kts"),
    '    implementation("com.google.firebase:firebase-functions")\n',
    '    implementation("com.google.firebase:firebase-functions")\n'
    '    // Firebase Analytics (users / active users / realtime / custom events); version comes from the BoM\n'
    '    implementation("com.google.firebase:firebase-analytics")\n',
    '"com.google.firebase:firebase-analytics"',
)

# ---- 2) AnalyticsTracker.kt --------------------------------------------------
tracker_path = os.path.join(PKG_DIR, "AnalyticsTracker.kt")
if os.path.exists(tracker_path):
    print("   = already exists: AnalyticsTracker.kt")
else:
    if not os.path.isdir(PKG_DIR):
        raise SystemExit("GA: package folder not found: {}".format(PKG_DIR))
    _write(tracker_path, '''package io.mycompany.gradiometer

import android.content.Context
import android.os.Bundle
import android.util.Log
import com.google.firebase.analytics.FirebaseAnalytics

/**
 * Thin, crash-proof wrapper over Firebase Analytics.
 * Every call is wrapped in runCatching: if Firebase is not configured the app keeps working
 * and the events are simply dropped. Only anonymous event names / modes are sent, never measurements or personal data.
 */
object AnalyticsTracker {
    private const val TAG = "AnalyticsTracker"
    @Volatile private var analytics: FirebaseAnalytics? = null

    fun init(context: Context) {
        runCatching { analytics = FirebaseAnalytics.getInstance(context.applicationContext) }
            .onFailure { Log.d(TAG, "analytics disabled: " + it.message) }
    }

    fun log(name: String, params: Map<String, String> = emptyMap()) {
        runCatching {
            val a = analytics ?: return
            val b = Bundle()
            for ((k, v) in params) b.putString(k.take(40), v.take(100))
            a.logEvent(name.take(40), b)
        }
    }
}
''')
    print("   + created: AnalyticsTracker.kt")

# ---- 3) MainActivity.kt ------------------------------------------------------
replace_once(
    os.path.join(PKG_DIR, "MainActivity.kt"),
    "        io.mycompany.gradiometer.billing.RemoteConfigManager.init()\n",
    "        io.mycompany.gradiometer.billing.RemoteConfigManager.init()\n"
    "        // Firebase Analytics (first_open / session_start / users are collected automatically).\n"
    "        AnalyticsTracker.init(applicationContext)\n",
    "AnalyticsTracker.init(applicationContext)",
)

# ---- 4) أحداث مخصصة ----------------------------------------------------------
vm = os.path.join(BT_DIR, "BluetoothControlViewModel.kt")
replace_once(
    vm,
    "        if (!s.unlocked) {\n"
    "            _ui.update { it.copy(showPaywall = true, purchaseError = null) }\n",
    "        if (!s.unlocked) {\n"
    '            %s.log("paywall_shown")\n'
    "            _ui.update { it.copy(showPaywall = true, purchaseError = null) }\n" % LOG,
    'AnalyticsTracker.log("paywall_shown")',
)
replace_once(
    vm,
    "        val device = bt.getPairedDevices().firstOrNull { it.address == address }\n"
    "        resetStats()\n",
    '        %s.log("connect_attempt", mapOf("mode" to s.connectionMode))\n'
    "        val device = bt.getPairedDevices().firstOrNull { it.address == address }\n"
    "        resetStats()\n" % LOG,
    'AnalyticsTracker.log("connect_attempt"',
)
replace_once(
    os.path.join(BT_DIR, "LiveGridViewModel.kt"),
    "        if (s.phase != LivePhase.Idle && s.phase != LivePhase.Finished) return\n"
    "        _ui.update {\n"
    "            it.copy(\n"
    "                phase = LivePhase.Running,",
    "        if (s.phase != LivePhase.Idle && s.phase != LivePhase.Finished) return\n"
    '        %s.log("live_search_start")\n'
    "        _ui.update {\n"
    "            it.copy(\n"
    "                phase = LivePhase.Running," % LOG,
    'AnalyticsTracker.log("live_search_start")',
)

print(">> Gradiometer Firebase Analytics patch applied.")
print("   تأكد أن google-services.json يخص مشروع Gradiometer (io.mycompany.gradiometer) وأن Google Analytics مفعّل فيه.")
