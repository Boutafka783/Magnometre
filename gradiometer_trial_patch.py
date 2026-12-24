# حد الاستعمال المجاني للبلوتوث: ساعة يومياً لحين تفعيل الترخيص (اشتراك Pro)
import os, sys

ROOT = sys.argv[1] if len(sys.argv) > 1 else "."
P = os.path.join(ROOT, "app/src/main/java/io/mycompany/gradiometer")

def sub(path, old, new):
    with open(path, encoding="utf-8") as f: c = f.read()
    if new in c: return
    if c.count(old) != 1: sys.exit("trial patch: anchor not found in %s: %s" % (path, old))
    with open(path, "w", encoding="utf-8") as f: f.write(c.replace(old, new))

KT = r'''package io.mycompany.gradiometer.billing

import android.content.Context
import android.provider.Settings
import io.mycompany.gradiometer.net.ServerBases
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import org.json.JSONObject

class TrialLimit(context: Context) {
    private val app = context.applicationContext
    private val prefs = app.getSharedPreferences("trial_limit", Context.MODE_PRIVATE)

    // تاريخ انتهاء الاشتراك محفوظ محلياً ليعمل المشترك بدون إنترنت
    val licensed: Boolean get() = prefs.getLong("until", 0L) > System.currentTimeMillis()

    fun remainingMs(): Long =
        (prefs.getLong("left", 0L) - prefs.getLong("pending", 0L)).coerceAtLeast(0L)

    fun add(ms: Long) = prefs.edit().putLong("pending", prefs.getLong("pending", 0L) + ms).apply()

    // يرسل الاستهلاك غير المسجَّل ويجلب الرصيد. false = لا يوجد اتصال بالخادم
    suspend fun sync(): Boolean = withContext(Dispatchers.IO) {
        val id = Settings.Secure.getString(app.contentResolver, Settings.Secure.ANDROID_ID).orEmpty()
        val sent = prefs.getLong("pending", 0L)
        val body = JSONObject().put("deviceId", id).put("pkg", BillingConfig.PACKAGE_NAME).put("ms", sent).toString()
        val reply = ServerBases.ALL.firstNotNullOfOrNull { base ->
            runCatching {
                val c = java.net.URL(base + "/api/trial/usage").openConnection() as java.net.HttpURLConnection
                try {
                    c.requestMethod = "POST"
                    c.connectTimeout = 12_000
                    c.readTimeout = 30_000
                    c.doOutput = true
                    c.setRequestProperty("Content-Type", "application/json")
                    c.outputStream.use { it.write(body.toByteArray()) }
                    if (c.responseCode != 200) null
                    else JSONObject(c.inputStream.bufferedReader().use { it.readText() })
                } finally { c.disconnect() }
            }.getOrNull()
        } ?: return@withContext false
        runCatching {
            prefs.edit()
                .putLong("left", reply.getLong("remainingMs"))
                .putLong("until", reply.getLong("expiresAt"))
                .putLong("pending", (prefs.getLong("pending", 0L) - sent).coerceAtLeast(0L))
                .apply()
        }.isSuccess
    }
}
'''
with open(os.path.join(P, "billing/TrialLimit.kt"), "w", encoding="utf-8") as f: f.write(KT)

VM = os.path.join(P, "bluetooth/BluetoothControlViewModel.kt")
sub(VM, "    private val store = PurchaseStore(app)\n",
"""    private val store = PurchaseStore(app)
    private val trial = io.mycompany.gradiometer.billing.TrialLimit(app)
    private var meter: kotlinx.coroutines.Job? = null
    private var trialChecked = false
""")

sub(VM, "        startUiTicker()\n    }\n",
"""        startUiTicker()
        viewModelScope.launch { trial.sync() }
        viewModelScope.launch {
            bt.state.collect { s ->
                if (s is BtState.Connected) { if (meter?.isActive != true) meter = startMeter() }
                else meter?.cancel()
            }
        }
    }

    // يحسب مدة الاتصال فقط، ويقطعه عند انتهاء الساعة
    private fun startMeter() = viewModelScope.launch {
        var last = SystemClock.elapsedRealtime()
        fun count() {
            val now = SystemClock.elapsedRealtime()
            if (!trial.licensed) trial.add(now - last)
            last = now
        }
        var ticks = 0
        try {
            while (trial.licensed || trial.remainingMs() > 0) {
                delay(5_000L)
                count()
                // تسجيل في الخادم كل دقيقة تقريباً
                if (!trial.licensed && ++ticks % 12 == 0) launch { trial.sync() }
            }
            limitReached()
            bt.disconnect()
        } finally {
            count()
            if (!trial.licensed) viewModelScope.launch { trial.sync() }
        }
    }

    private fun limitReached() {
        android.widget.Toast.makeText(getApplication<Application>(),
            "انتهت الساعة المجانية لليوم. فعّل الترخيص للاستعمال بلا حدود.\\nDaily free hour used. Activate your license.",
            android.widget.Toast.LENGTH_LONG).show()
        io.mycompany.gradiometer.pro.ProNav.request = true
    }
""")

sub(VM, """        io.mycompany.gradiometer.AnalyticsTracker.log("connect_attempt\"""",
"""        if (!trial.licensed && !trialChecked) {
            // المجاني يتطلب تأكيد الرصيد من الخادم قبل الاتصال
            viewModelScope.launch {
                val online = trial.sync()
                when {
                    trial.licensed || (online && trial.remainingMs() > 0L) -> { trialChecked = true; connect() }
                    online -> limitReached()
                    else -> android.widget.Toast.makeText(getApplication<Application>(),
                        "يلزم الإنترنت لبدء الساعة المجانية\\nInternet is needed to start the free hour",
                        android.widget.Toast.LENGTH_LONG).show()
                }
            }
            return
        }
        trialChecked = false
        io.mycompany.gradiometer.AnalyticsTracker.log("connect_attempt\"""")

sub(os.path.join(P, "pro/ProScreen.kt"), 't("اشتراك Pro السنوي", "Yearly Pro pass")',
    't("اشتراك Pro السنوي (يشمل بلوتوث بلا حدود)", "Yearly Pro pass (unlimited Bluetooth)")')
print(">> Trial limit applied: 1 hour of Bluetooth per day until licensed.")

# زر الاشتراك يظهر لكل غير مشترك، حتى لو كانت الخرائط مجانية (maps_paid=false)
sub(os.path.join(P, "pro/ProScreen.kt"),
    "if (locked == true) {\n                    Button(",
    "if (locked != null && until <= System.currentTimeMillis()) {\n                    Button(")
