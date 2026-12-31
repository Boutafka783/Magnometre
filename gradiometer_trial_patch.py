# حد الاستعمال المجاني للبلوتوث: ساعتان يومياً لحين تفعيل الترخيص (اشتراك Pro)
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

    // يحسب مدة الاتصال فقط، ويقطعه عند انتهاء الساعتين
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
            "انتهت الساعتان المجانيتان لليوم. فعّل الترخيص للاستعمال بلا حدود.\\nDaily 2 free hours used. Activate your license.",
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
                        "يلزم الإنترنت لبدء الساعتين المجانيتين\\nInternet is needed to start the 2 free hours",
                        android.widget.Toast.LENGTH_LONG).show()
                }
            }
            return
        }
        trialChecked = false
        io.mycompany.gradiometer.AnalyticsTracker.log("connect_attempt\"""")

sub(os.path.join(P, "pro/ProScreen.kt"), 't("اشتراك Pro السنوي", "Yearly Pro pass")',
    't("اشتراك Pro السنوي (يشمل بلوتوث بلا حدود)", "Yearly Pro pass (unlimited Bluetooth)")')
print(">> Trial limit applied: 2 hours of Bluetooth per day until licensed.")

# زر الاشتراك يظهر لكل غير مشترك، حتى لو كانت الخرائط مجانية (maps_paid=false)
sub(os.path.join(P, "pro/ProScreen.kt"),
    "if (locked == true) {\n                    Button(",
    "if (locked != null && until <= System.currentTimeMillis()) {\n                    Button(")

# ---- ربط الموقع: زر في شاشة Pro يولّد رمزاً يدخله المستخدم في موقع Gradiometer ----
PRO_DIR = os.path.join(ROOT, "app/src/main/java/io/mycompany/gradiometer/pro")
KT = '''package io.mycompany.gradiometer.pro

import android.provider.Settings
import androidx.compose.foundation.text.selection.SelectionContainer
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Text
import androidx.compose.runtime.*
import androidx.compose.ui.platform.LocalContext
import io.mycompany.gradiometer.i18n.AppLanguage
import io.mycompany.gradiometer.billing.BillingConfig
import io.mycompany.gradiometer.net.ServerBases
import java.net.HttpURLConnection
import java.net.URL
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import org.json.JSONObject

@Composable
fun WebLinkButton() {
    val ctx = LocalContext.current
    val scope = rememberCoroutineScope()
    var message by remember { mutableStateOf("") }
    var busy by remember { mutableStateOf(false) }
    fun t(ar: String, en: String) = if (AppLanguage.english) en else ar
    OutlinedButton(enabled = !busy, onClick = {
        busy = true
        scope.launch {
            @Suppress("HardwareIds")
            val id = Settings.Secure.getString(ctx.contentResolver, Settings.Secure.ANDROID_ID).orEmpty()
            val (status, body) = withContext(Dispatchers.IO) {
                runCatching {
                    val c = URL(ServerBases.healthy() + "/api/maps/pair/create").openConnection() as HttpURLConnection
                    try {
                        c.requestMethod = "POST"
                        c.connectTimeout = 10_000
                        c.readTimeout = 40_000
                        c.doOutput = true
                        c.setRequestProperty("Content-Type", "application/json")
                        c.outputStream.use { it.write(JSONObject().put("deviceId", id).put("pkg", BillingConfig.PACKAGE_NAME).toString().toByteArray()) }
                        val code = c.responseCode
                        code to if (code == 200) c.inputStream.bufferedReader().use { it.readText() } else ""
                    } finally { c.disconnect() }
                }.getOrDefault(-1 to "")
            }
            val code = if (status == 200) runCatching { JSONObject(body).getString("code") }.getOrNull() else null
            message = when {
                code != null -> t("رمز الربط (10 دقائق): ", "Link code (10 minutes): ") + code
                status == 404 -> t("لا يوجد اشتراك فعّال لهذا الهاتف", "No active subscription on this phone")
                else -> t("تعذر إنشاء الرمز", "Could not create a code")
            }
            busy = false
        }
    }) { Text(t("ربط الموقع برمز", "Link the website")) }
    if (message.isNotEmpty()) SelectionContainer { Text(message) }
}
'''
screen = os.path.join(PRO_DIR, "ProScreen.kt")
s = open(screen, encoding="utf-8").read()
A = 'Text("⭐ Pro", style = MaterialTheme.typography.headlineSmall)\n'
if s.count(A) != 1:
    sys.exit("gradiometer_trial_patch: anchor not found")
open(screen, "w", encoding="utf-8").write(s.replace(A, A + "        WebLinkButton()\n"))
open(os.path.join(PRO_DIR, "WebLink.kt"), "w", encoding="utf-8").write(KT)
print(">> Website link button added")

# ---- MAPS_ACCOUNT_V1: تسجيل دخول Google اختياري لحفظ الاشتراك ----
# تطبيق Firebase ثانوي حتى لا يتغير المستخدم المجهول الذي يملك منشورات المجتمع.
KT = r'''package io.mycompany.gradiometer.pro

import android.content.Context
import android.provider.Settings
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.*
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.ui.platform.LocalContext
import com.google.android.gms.auth.api.signin.GoogleSignIn
import com.google.android.gms.auth.api.signin.GoogleSignInOptions
import com.google.android.gms.common.api.ApiException
import com.google.firebase.FirebaseApp
import com.google.firebase.auth.FirebaseAuth
import com.google.firebase.auth.GoogleAuthProvider
import io.mycompany.gradiometer.billing.BillingConfig
import io.mycompany.gradiometer.i18n.AppLanguage
import io.mycompany.gradiometer.net.ServerBases
import java.net.HttpURLConnection
import java.net.URL
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.tasks.await
import kotlinx.coroutines.withContext
import org.json.JSONObject

private fun t(ar: String, en: String) = if (AppLanguage.english) en else ar

private suspend fun sendAccount(ctx: Context, googleToken: String, action: String): String {
    val app = FirebaseApp.getApps(ctx).firstOrNull { it.name == "license" }
        ?: FirebaseApp.initializeApp(ctx, FirebaseApp.getInstance().options, "license")
    val auth = FirebaseAuth.getInstance(app)
    val user = auth.signInWithCredential(GoogleAuthProvider.getCredential(googleToken, null)).await().user
    val idToken = user?.getIdToken(false)?.await()?.token ?: return t("تعذر تسجيل الدخول", "Sign-in failed")
    @Suppress("HardwareIds")
    val id = Settings.Secure.getString(ctx.contentResolver, Settings.Secure.ANDROID_ID).orEmpty()
    val body = JSONObject().put("deviceId", id).put("pkg", BillingConfig.PACKAGE_NAME).put("action", action).toString()
    return withContext(Dispatchers.IO) {
        val c = URL(ServerBases.healthy() + "/api/maps/account").openConnection() as HttpURLConnection
        try {
            c.requestMethod = "POST"
            c.connectTimeout = 10_000
            c.readTimeout = 40_000
            c.doOutput = true
            c.setRequestProperty("Content-Type", "application/json")
            c.setRequestProperty("Authorization", "Bearer $idToken")
            c.outputStream.use { it.write(body.toByteArray()) }
            when (c.responseCode) {
                200 -> if (action == "unlink") {
                    // حذف مستخدم Firebase نفسه (تطبيق "license" فقط، المستخدم المجهول لا يتأثر)
                    if (runCatching { user?.delete()?.await() }.isSuccess) t("حُذف الحساب", "Account deleted")
                    else t("فُصلت الأجهزة، لكن تعذر حذف الحساب", "Devices unlinked, but the account was not deleted")
                }
                    else if (JSONObject(c.inputStream.bufferedReader().use { it.readText() }).optBoolean("active")) t("رُبط اشتراكك ✅", "Pass linked ✅")
                    else t("رُبط الحساب، ولا يوجد اشتراك فعّال", "Account linked, no active pass")
                404 -> t("لا يوجد اشتراك في هذا الحساب. اشترك أولاً ثم سجّل الدخول.", "No pass on this account. Buy first, then sign in.")
                409 -> t("هذا الاشتراك مربوط بحساب آخر", "This pass belongs to another account")
                else -> t("تعذر الربط", "Could not link")
            }
        } finally { c.disconnect() }
    }
}

@Composable
fun GoogleAccountButtons(onChanged: () -> Unit) {
    val ctx = LocalContext.current
    val scope = rememberCoroutineScope()
    var message by remember { mutableStateOf("") }
    var action by rememberSaveable { mutableStateOf("") }
    val launcher = rememberLauncherForActivityResult(ActivityResultContracts.StartActivityForResult()) { result ->
        val attempt = runCatching { GoogleSignIn.getSignedInAccountFromIntent(result.data).getResult(ApiException::class.java).idToken }
        val token = attempt.getOrNull()
        if (token == null) {
            val code = (attempt.exceptionOrNull() as? ApiException)?.statusCode
            message = t("لم يكتمل تسجيل الدخول", "Sign-in was not completed") + (code?.let { " ($it)" } ?: "")
        } else scope.launch {
            message = runCatching { sendAccount(ctx, token, action) }.getOrElse { t("تعذر الاتصال", "Connection failed") }
            onChanged()
        }
    }
    fun start(next: String) {
        val res = ctx.resources.getIdentifier("default_web_client_id", "string", ctx.packageName)
        if (res == 0) { message = t("تسجيل الدخول غير مهيأ في هذه النسخة", "Sign-in is not set up in this build"); return }
        action = next
        val options = GoogleSignInOptions.Builder(GoogleSignInOptions.DEFAULT_SIGN_IN).requestIdToken(ctx.getString(res)).build()
        val client = GoogleSignIn.getClient(ctx, options)
        client.signOut().addOnCompleteListener { launcher.launch(client.signInIntent) }
    }
    OutlinedButton(onClick = { start("") }) { Text(t("حفظ/استعادة الاشتراك بحساب جوجل", "Save/restore pass with Google")) }
    TextButton(onClick = { start("unlink") }) { Text(t("حذف الحساب وفصل الأجهزة", "Delete account and unlink devices")) }
    if (message.isNotEmpty()) Text(message)
}
'''
open(os.path.join(PRO_DIR, "Account.kt"), "w", encoding="utf-8").write(KT)
sub(screen, "        WebLinkButton()\n", "        WebLinkButton()\n        GoogleAccountButtons { refresh++ }\n")
sub(os.path.join(ROOT, "app/build.gradle.kts"), '    implementation("com.google.firebase:firebase-auth")\n',
    '    implementation("com.google.firebase:firebase-auth")\n    implementation("com.google.android.gms:play-services-auth:21.2.0")\n')
os.makedirs(os.path.join(ROOT, "app/src/main/res/raw"), exist_ok=True)
with open(os.path.join(ROOT, "app/src/main/res/raw/keep_google.xml"), "w", encoding="utf-8") as f:
    f.write('<resources xmlns:tools="http://schemas.android.com/tools" tools:keep="@string/default_web_client_id" />\n')
# await() على مهام Firebase يحتاج kotlinx-coroutines-play-services
G = os.path.join(ROOT, "app/build.gradle.kts")
with open(G, encoding="utf-8") as f: g = f.read()
if "kotlinx-coroutines-play-services" not in g:
    A = '    implementation("com.google.android.gms:play-services-auth:21.2.0")\n'
    sub(G, A, A + '    implementation("org.jetbrains.kotlinx:kotlinx-coroutines-play-services:1.8.1")\n')
print(">> Google account for the Pro pass added")
