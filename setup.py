#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generate the complete Gradiometer Android project from embedded source files."""
import os
import sys
import subprocess
from pathlib import Path

FILES = {'build.gradle.kts': 'plugins {\n    id("com.android.application") version "8.13.2" apply false\n    id("org.jetbrains.kotlin.android") version "2.2.20" apply false\n    id("org.jetbrains.kotlin.plugin.compose") version "2.2.20" apply false\n    id("com.google.gms.google-services") version "4.4.3" apply false\n}\n', '.gitignore': '# Gradle\n.gradle/\nbuild/\n!gradle/wrapper/gradle-wrapper.jar\n\n# Android Studio / IntelliJ\n.idea/\n*.iml\nlocal.properties\ncaptures/\n.externalNativeBuild/\n.cxx/\n\n# OS\n.DS_Store\nThumbs.db\n\n# Signing / secrets\ngoogle-services.json\n*.jks\n*.keystore\nkeystore.properties\n', '.gitattributes': '* text=auto\n*.bat text eol=crlf\ngradlew text eol=lf\n*.jar binary\n', 'README.md': "# Gradiometer\n\nAndroid / Kotlin / Jetpack Compose app for ESP32 Bluetooth Classic (SPP) magnetic-gradient measurements, 2D/3D scan maps and community circuits.\n\n## Requirements\n- Android Studio with Android SDK 36\n- JDK 17; Gradle 8.13; Android Gradle Plugin 8.13.2\n- A Firebase project dedicated to Gradiometer (never reuse Zevorix Firebase config)\n- Google Play Console one-time INAPP product `unlock_connection`\n- Firebase CLI: `npm install -g firebase-tools`\n\n## Firebase setup\n1. Create a separate Firebase project and Android app package `io.mycompany.gradiometer`.\n2. Enable Anonymous Authentication, Firestore and Storage.\n3. Download the Gradiometer project's `google-services.json` into `app/`. Do not copy Zevorix credentials.\n4. In Firebase Console, create a Web App in the same Gradiometer project and copy its public web configuration into `account-deletion.html` and `public/account-deletion.html` (the web config is public; never put service-account keys in the page).\n5. Enable Email/Password Authentication for linked accounts. Anonymous users can use the web form with their UID, a one-time deletion authorization token issued from inside the signed-in app, and Firebase App Check reCAPTCHA verification.\n6. Set the custom admin claim `admin: true` only for trusted moderator accounts using a protected Admin SDK process.\n\n## Deploy Cloud Functions and security rules\nRun these commands from the project root. Select the Gradiometer Firebase project explicitly; never select Zevorix:\n\n```bash\nfirebase login\nfirebase projects:list\nfirebase use --add                 # choose the Gradiometer project and name the alias gradiometer\nfirebase use gradiometer\ncd functions\nnpm install\ncd ..\nfirebase deploy --only functions,firestore:rules,storage\n```\n\nThe callable Functions are `deleteMyAccount`, `createAnonymousDeletionToken`, `deleteAnonymousAccountByUid`, `reportCircuit`, and `reviewCircuitReport`. Anonymous web deletion requires an authenticated in-app one-time token (30-minute expiry), App Check verification, and a 24-hour per-UID request limit. The UID alone is not sufficient proof of ownership. The server-side report function repeats the same banned-phrase filter as the Android `ContentFilter` before accepting a report, prevents duplicate reports, counts unique reports, and hides a post at three reports. Admin review requires the Firebase Auth custom claim `admin: true`.\n\n## Publish account deletion page (required for the Play Console web deletion URL)\n1. In Firebase Console, open the **Gradiometer** project (never Zevorix), add a Web App, and copy its Firebase Web App configuration.\n2. In both `account-deletion.html` and `public/account-deletion.html`, replace:\n   - `REPLACE_WITH_GRADIOMETER_WEB_API_KEY` with `apiKey` from the Web App config.\n   - `REPLACE_WITH_GRADIOMETER_PROJECT_ID` with `projectId` from the same config (also used in `authDomain`).\n   - `REPLACE_WITH_GRADIOMETER_WEB_APP_ID` with `appId` from the same config.\n3. In reCAPTCHA Admin, register the Hosting domain and obtain the reCAPTCHA v3 site key and secret. In Firebase Console → App Check, register the Gradiometer Web App with the reCAPTCHA v3 provider and enter the secret key there. Replace `REPLACE_WITH_GRADIOMETER_RECAPTCHA_V3_SITE_KEY` in both HTML files with the public site key only (never put the secret key in HTML). The callable already sets `enforceAppCheck: true` and verifies that the supplied token belongs to the calling Web App; test the page after App Check is configured.\n4. `setup.py` copies the root `account-deletion.html` and `privacy-policy.html` into `public/` automatically when generating the project. Edit the root page before running the generator, or edit `public/` after generation; keep the two account-deletion pages identical.\n5. Deploy backend and rules from the project root:\n\n```bash\nfirebase deploy --only functions,firestore:rules,storage\n```\n\n6. Deploy the public pages:\n\n```bash\nfirebase deploy --only hosting\n```\n\n7. Test both flows using dedicated test accounts: email/password deletion, and anonymous deletion using UID + one-time app-issued token + App Check. Confirm the account, authored posts and Storage images are removed.\n8. The public deletion URL is `https://<GRADIOMETER_PROJECT_ID>.web.app/account-deletion.html` (or your custom domain). Enter this exact HTTPS URL in Google Play Console → App content → Account deletion URL. Also host `privacy-policy.html` and enter its HTTPS URL in the Privacy policy field.\n\n## Google Play Billing\nCreate a one-time, non-consumable in-app product with exact ID `unlock_connection`. Add tester accounts and install from an internal testing track. The app queries owned purchases at startup and acknowledges completed purchases; pending purchases do not unlock. Do not create this product as a subscription or consumable.\n\n## Release signing\nSet `KEYSTORE_FILE`, `KEYSTORE_PASSWORD`, `KEY_ALIAS`, and `KEY_PASSWORD` in the build environment. Release builds intentionally do not fall back to debug signing. GitHub Actions additionally requires secrets `KEYSTORE_BASE64`, `KEYSTORE_PASSWORD`, `KEY_ALIAS`, `KEY_PASSWORD`, and `GOOGLE_SERVICES_JSON` (base64-encoded JSON).\n\n## Privacy / Data safety\nSee `privacy-policy.html` and `DATA_SAFETY_CHECKLIST.md`. These are templates: verify actual SDK data collection, replace all placeholders, host the policy, and make the Play Console declaration match production behavior.\n\n## Store assets\nRun `python scripts/generate_store_assets.py` after installing Pillow. The icon and feature graphic are temporary placeholders, not final branding. Add real screenshots following Play Console's current dimensions and device requirements.\n\n## Build\n```bash\ngradle testDebugUnitTest\ngradle bundleRelease\n```\nA release bundle requires all four signing environment variables and the Gradiometer `google-services.json`.\n\n\n## Internationalization validation\nRun `python scripts/validate_i18n.py` before release. It fails if `StringResourceMap.kt` contains a dynamic/interpolated key. Dynamic UI text must use Android formatted resources (`stringResource(R.string.name, args...)` in Compose, or `context.getString(R.string.name, args...)` outside Compose); never add `$` or `{}` expressions to `StringResourceMap`.\n", 'gradle/wrapper/gradle-wrapper.properties': 'distributionBase=GRADLE_USER_HOME\ndistributionPath=wrapper/dists\ndistributionUrl=https\\://services.gradle.org/distributions/gradle-8.13-bin.zip\nnetworkTimeout=10000\nvalidateDistributionUrl=true\nzipStoreBase=GRADLE_USER_HOME\nzipStorePath=wrapper/dists\n', 'settings.gradle.kts': 'pluginManagement {\n    repositories {\n        google()\n        mavenCentral()\n        gradlePluginPortal()\n    }\n}\ndependencyResolutionManagement {\n    repositoriesMode.set(RepositoriesMode.FAIL_ON_PROJECT_REPOS)\n    repositories {\n        google()\n        mavenCentral()\n    }\n}\nrootProject.name = "Gradiometer"\ninclude(":app")\n', 'gradle.properties': 'org.gradle.jvmargs=-Xmx2048m -Dfile.encoding=UTF-8\nandroid.useAndroidX=true\nkotlin.code.style=official\nandroid.nonTransitiveRClass=true\n', 'app/build.gradle.kts': 'plugins {\n    id("com.android.application")\n    id("org.jetbrains.kotlin.android")\n    id("org.jetbrains.kotlin.plugin.compose")\n    id("com.google.gms.google-services")\n}\n\nval ksFile = providers.environmentVariable("KEYSTORE_FILE").orNull\nval ksPassword = providers.environmentVariable("KEYSTORE_PASSWORD").orNull\nval keyAliasEnv = providers.environmentVariable("KEY_ALIAS").orNull\nval keyPasswordEnv = providers.environmentVariable("KEY_PASSWORD").orNull\nval releaseSigningReady = listOf(ksFile, ksPassword, keyAliasEnv, keyPasswordEnv).all { !it.isNullOrBlank() }\n\nandroid {\n    namespace = "io.mycompany.gradiometer"\n    compileSdk = 36\n    defaultConfig {\n        applicationId = "io.mycompany.gradiometer"\n        minSdk = 26\n        targetSdk = 36\n        versionCode = 3\n        versionName = "1.2"\n    }\n    signingConfigs {\n        create("release") {\n            if (releaseSigningReady) {\n                storeFile = file(ksFile!!)\n                storePassword = ksPassword\n                keyAlias = keyAliasEnv\n                keyPassword = keyPasswordEnv\n            }\n        }\n    }\n    buildTypes {\n        release {\n            isMinifyEnabled = false\n            if (releaseSigningReady) signingConfig = signingConfigs.getByName("release")\n        }\n    }\n    compileOptions { sourceCompatibility = JavaVersion.VERSION_17; targetCompatibility = JavaVersion.VERSION_17 }\n    kotlinOptions { jvmTarget = "17" }\n    buildFeatures { compose = true }\n}\n\ndependencies {\n    implementation(platform("androidx.compose:compose-bom:2025.10.00"))\n    implementation("androidx.compose.ui:ui")\n    implementation("androidx.compose.ui:ui-graphics")\n    implementation("androidx.compose.foundation:foundation")\n    implementation("androidx.compose.material3:material3")\n    implementation("androidx.core:core-ktx:1.17.0")\n    implementation("androidx.activity:activity-compose:1.11.0")\n    implementation("androidx.lifecycle:lifecycle-runtime-ktx:2.9.4")\n    implementation("androidx.lifecycle:lifecycle-runtime-compose:2.9.4")\n    implementation("androidx.lifecycle:lifecycle-viewmodel-compose:2.9.4")\n    implementation("org.jetbrains.kotlinx:kotlinx-coroutines-android:1.10.2")\n    implementation(platform("com.google.firebase:firebase-bom:34.4.0"))\n    implementation("com.google.firebase:firebase-auth")\n    implementation("com.google.firebase:firebase-firestore")\n    implementation("com.google.firebase:firebase-storage")\n    implementation("com.google.firebase:firebase-functions")\n    implementation("org.jetbrains.kotlinx:kotlinx-coroutines-play-services:1.10.2")\n    implementation("io.coil-kt:coil-compose:2.7.0")\n    implementation("androidx.appcompat:appcompat:1.7.1")\n    testImplementation("junit:junit:4.13.2")\n}\n', 'app/src/main/AndroidManifest.xml': '<?xml version="1.0" encoding="utf-8"?>\n<manifest xmlns:android="http://schemas.android.com/apk/res/android">\n\n    <uses-permission android:name="android.permission.BLUETOOTH" android:maxSdkVersion="30" />\n    <uses-permission android:name="android.permission.BLUETOOTH_ADMIN" android:maxSdkVersion="30" />\n    <uses-permission android:name="android.permission.BLUETOOTH_CONNECT" />\n    <uses-permission android:name="android.permission.INTERNET" />\n    <uses-permission android:name="android.permission.POST_NOTIFICATIONS" />\n\n    <uses-feature android:name="android.hardware.bluetooth" android:required="false" />\n\n    <application\n        android:allowBackup="true"\n        android:icon="@mipmap/ic_launcher"\n        android:roundIcon="@mipmap/ic_launcher_round"\n        android:label="Gradiometer"\n        android:supportsRtl="true"\n        android:theme="@style/Theme.Gradiometer">\n        <activity\n            android:name=".MainActivity"\n            android:exported="true">\n            <intent-filter>\n                <action android:name="android.intent.action.MAIN" />\n                <category android:name="android.intent.category.LAUNCHER" />\n            </intent-filter>\n        </activity>\n    </application>\n\n</manifest>\n', 'app/src/main/java/io/mycompany/gradiometer/MainActivity.kt': 'package io.mycompany.gradiometer\n\nimport android.os.Bundle\nimport androidx.appcompat.app.AppCompatActivity\nimport androidx.activity.compose.setContent\nimport androidx.compose.foundation.layout.Column\nimport androidx.compose.foundation.layout.fillMaxSize\nimport androidx.compose.foundation.layout.statusBarsPadding\nimport androidx.compose.material3.MaterialTheme\nimport androidx.compose.material3.Surface\nimport androidx.compose.material3.Tab\nimport androidx.compose.material3.darkColorScheme\nimport androidx.compose.material3.lightColorScheme\nimport androidx.compose.material3.ScrollableTabRow\nimport io.mycompany.gradiometer.i18n.Text\nimport androidx.compose.runtime.CompositionLocalProvider\nimport androidx.compose.runtime.getValue\nimport androidx.compose.runtime.mutableIntStateOf\nimport androidx.compose.runtime.saveable.rememberSaveable\nimport androidx.compose.runtime.setValue\nimport androidx.compose.ui.Modifier\nimport androidx.compose.ui.platform.LocalLayoutDirection\nimport androidx.compose.ui.text.style.TextAlign\nimport androidx.compose.ui.unit.LayoutDirection\nimport androidx.compose.ui.unit.dp\nimport androidx.compose.ui.unit.sp\nimport androidx.lifecycle.compose.collectAsStateWithLifecycle\nimport androidx.lifecycle.viewmodel.compose.viewModel\nimport io.mycompany.gradiometer.billing.PaywallDialog\nimport io.mycompany.gradiometer.bluetooth.BluetoothControlViewModel\nimport io.mycompany.gradiometer.bluetooth.ConnectionStrip\nimport io.mycompany.gradiometer.bluetooth.FinalInspectionScreen\nimport io.mycompany.gradiometer.bluetooth.GradiometerDataScreen\nimport io.mycompany.gradiometer.bluetooth.LiveSearchScreen\nimport io.mycompany.gradiometer.bluetooth.MagnetometerDataScreen\nimport io.mycompany.gradiometer.community.CommunityScreen\nimport io.mycompany.gradiometer.i18n.AppLanguage\nimport io.mycompany.gradiometer.i18n.AppTheme\nimport io.mycompany.gradiometer.i18n.LanguageScreen\n\nprivate val TAB_TITLES = listOf(\n    "الجراديومتر\\nبحث حي",\n    "الجراديومتر\\nتجميع البيانات",\n    "الماغنومتر\\nتجميع البيانات",\n    "فحص نهائي\\nجراديومتر",\n    "المجتمع\\nدوائر DIY",\n    "اللغة\\nعربي ⇄ English"\n)\n\nclass MainActivity : AppCompatActivity() {\n    override fun onCreate(savedInstanceState: Bundle?) {\n        super.onCreate(savedInstanceState)\n        AppLanguage.init(applicationContext)\n        AppTheme.init(applicationContext)\n        setContent {\n            // اتجاه الواجهة يتبع لغة التطبيق: عربي = RTL ، English = LTR\n            CompositionLocalProvider(\n                LocalLayoutDirection provides\n                    if (AppLanguage.english) LayoutDirection.Ltr else LayoutDirection.Rtl\n            ) {\n            MaterialTheme(colorScheme = if (AppTheme.dark) darkColorScheme() else lightColorScheme()) {\n                Surface(Modifier.fillMaxSize()) {\n                    // نسخة واحدة من الاتصال مشتركة بين التبويبات الثلاثة (مرتبطة بالـ Activity)\n                    val btVm: BluetoothControlViewModel = viewModel()\n                    val ui by btVm.ui.collectAsStateWithLifecycle()\n                    var tab by rememberSaveable { mutableIntStateOf(0) }\n\n                    Column(Modifier.fillMaxSize().statusBarsPadding()) {\n                        // التبويب الرابع (الفحص النهائي) بملء الشاشة: نخفي الشريط العلوي\n                        if (tab != 3) {\n                        ScrollableTabRow(selectedTabIndex = tab, edgePadding = 0.dp) {\n                            TAB_TITLES.forEachIndexed { i, title ->\n                                Tab(\n                                    selected = tab == i,\n                                    onClick = { tab = i },\n                                    text = {\n                                        Text(\n                                            title,\n                                            fontSize = 12.sp,\n                                            maxLines = 2,\n                                            textAlign = TextAlign.Center\n                                        )\n                                    }\n                                )\n                            }\n                        }\n\n                        // تبويب المجتمع لا يعتمد على البلوتوث\n                        if (tab < 4) ConnectionStrip(ui.connection, ui.samplesPerSecond)\n                        }\n\n                        when (tab) {\n                            0 -> LiveSearchScreen(modifier = Modifier.weight(1f), vm = btVm)\n                            1 -> GradiometerDataScreen(\n                                readings = btVm.readings,\n                                modifier = Modifier.weight(1f)\n                            )\n                            2 -> MagnetometerDataScreen(\n                                readings = btVm.readings,\n                                modifier = Modifier.weight(1f)\n                            )\n                            3 -> FinalInspectionScreen(\n                                onClose = { tab = 1 },\n                                modifier = Modifier.weight(1f)\n                            )\n                            4 -> CommunityScreen(modifier = Modifier.weight(1f))\n                            else -> LanguageScreen(modifier = Modifier.weight(1f))\n                        }\n                    }\n\n                    // شاشة الدفع: تظهر فوق أي تبويب عند أول محاولة اتصال بلا شراء\n                    if (ui.showPaywall) {\n                        PaywallDialog(\n                            linkOpened = ui.paymentLinkOpened,\n                            verifying = ui.purchasing,\n                            error = ui.purchaseError,\n                            onPayNow = btVm::openPaymentPage,\n                            onConfirmPaid = btVm::confirmPayment,\n                            onDismiss = btVm::dismissPaywall\n                        )\n                    }\n                }\n            }\n            }\n        }\n    }\n}\n', 'app/src/main/java/io/mycompany/gradiometer/billing/PurchaseStore.kt': 'package io.mycompany.gradiometer.billing\n\nimport android.content.Context\n\n/**\n * يحفظ محلياً (SharedPreferences):\n *  - حالة التفعيل الدائم بعد الدفع، فلا يُطلب الدفع مرة أخرى.\n *  - أن المستخدم فتح صفحة الدفع (لتبقى خطوة «لقد أتممت الدفع» متاحة حتى لو أُغلق التطبيق أثناء الدفع).\n *\n * ملاحظة أمان: علامة محلية يمكن العبث بها. للتحقق الحقيقي من الدفع انظر تعليق [PaymentGateway].\n */\nclass PurchaseStore(context: Context) {\n\n    private val prefs = context.applicationContext\n        .getSharedPreferences(PREFS, Context.MODE_PRIVATE)\n\n    val isUnlocked: Boolean\n        get() = prefs.getBoolean(KEY_UNLOCKED, false)\n\n    val paymentStarted: Boolean\n        get() = prefs.getBoolean(KEY_STARTED, false)\n\n    fun markPaymentStarted() {\n        prefs.edit().putBoolean(KEY_STARTED, true).commit()\n    }\n\n    fun unlock() {\n        prefs.edit()\n            .putBoolean(KEY_UNLOCKED, true)\n            .putLong(KEY_UNLOCKED_AT, System.currentTimeMillis())\n            .commit() // commit (لا apply) حتى تُحفظ الحالة قبل أي إغلاق مفاجئ للتطبيق\n    }\n\n    private companion object {\n        const val PREFS = "billing_prefs"\n        const val KEY_UNLOCKED = "connect_unlocked"\n        const val KEY_UNLOCKED_AT = "connect_unlocked_at"\n        const val KEY_STARTED = "payment_started"\n    }\n}\n', 'app/src/main/java/io/mycompany/gradiometer/billing/PaymentGateway.kt': 'package io.mycompany.gradiometer.billing\n\nimport android.content.Context\nimport android.provider.Settings\nimport com.google.firebase.auth.FirebaseAuth\nimport com.google.firebase.firestore.FirebaseFirestore\nimport kotlinx.coroutines.CancellationException\nimport kotlinx.coroutines.Dispatchers\nimport kotlinx.coroutines.tasks.await\nimport kotlinx.coroutines.withContext\nimport org.json.JSONObject\nimport java.net.HttpURLConnection\nimport java.net.URL\n\n/** إعدادات الدفع: رسم لمرة واحدة يفتح الاتصال بالجهاز، يُدفع بالعملات الرقمية عبر NOWPayments. */\nobject BillingConfig {\n    /** خادم الدفع (Render): يصدر الفاتورة ويستلم إشعار IPN من NOWPayments */\n    const val SERVER_BASE = "https://voiceassistantfinal-1.onrender.com"\n\n    /** يجب أن يساوي applicationId وأن يكون ضمن NOWPAYMENTS_PACKAGE_NAMES في الخادم */\n    const val PACKAGE_NAME = "io.mycompany.gradiometer"\n\n    /** معرّف الباقة: يجب أن يوجد في NOWPAYMENTS_PACKS على الخادم (10 دولار) */\n    const val PACK_ID = "unlock_10"\n\n    const val PRICE_LABEL = "\\$10"\n    const val PROVIDER = "NOWPayments"\n}\n\nsealed interface VerifyResult {\n    data object Paid : VerifyResult\n    data class NotPaid(val message: String) : VerifyResult\n    data class Error(val message: String) : VerifyResult\n}\n\n/**\n * واجهة بوابة الدفع: رابط الصفحة + التحقق من الدفع.\n *\n * التدفق عبر الخادم:\n *  1) paymentUrl(): POST /api/nowpayments/create-invoice  ← يرجع invoice_url (ويُحفظ orderId محلياً).\n *  2) المستخدم يدفع في المتصفح، والخادم يستلم IPN ويتحقق من التوقيع ثم يسجّل الطلب مدفوعاً.\n *  3) verify(): POST /api/nowpayments/status ← عند "paid" يُفعَّل التطبيق.\n * ولمن دفع سابقاً عبر الرابط القديم: يبقى التحقق الاحتياطي من الوثيقة purchases/{deviceId} في Firestore.\n */\ninterface PaymentGateway {\n    /** الرابط الذي يُفتح في المتصفح الخارجي */\n    suspend fun paymentUrl(): String\n\n    suspend fun verify(): VerifyResult\n}\n\n/** ينشئ فاتورة من الخادم ويتحقق من الدفع عبره (مع تحقق احتياطي قديم عبر Firestore). */\nclass NowPaymentsLinkGateway(private val context: Context) : PaymentGateway {\n    private val auth = FirebaseAuth.getInstance()\n    private val db = FirebaseFirestore.getInstance()\n    private val prefs = context.applicationContext\n        .getSharedPreferences("nowpayments_order", Context.MODE_PRIVATE)\n\n    /** معرّف الجهاز الثابت. يُرمى استثناء إن لم يتوفر كي لا يشترك أكثر من جهاز في وثيقة واحدة. */\n    private fun getDeviceId(): String {\n        val id = Settings.Secure.getString(context.contentResolver, Settings.Secure.ANDROID_ID)\n        if (id.isNullOrBlank()) throw IllegalStateException("تعذّر قراءة معرّف الجهاز")\n        return id\n    }\n\n    /** يتأكد من وجود مستخدم مسجّل؛ وإن لم يوجد يسجّل الدخول المجهول (Anonymous Auth) تلقائياً. */\n    private suspend fun ensureSignedIn() {\n        if (auth.currentUser != null) return\n        try {\n            auth.signInAnonymously().await()\n        } catch (e: CancellationException) {\n            throw e\n        } catch (e: Exception) {\n            throw Exception("تعذر تسجيل الدخول إلى الخادم. تأكد من الاتصال بالإنترنت ومن تفعيل Anonymous Auth في Firebase.")\n        }\n    }\n\n    /** POST JSON إلى خادم الدفع. يرجع (رمز الاستجابة، النص). */\n    private suspend fun postJson(path: String, body: JSONObject): Pair<Int, String> =\n        withContext(Dispatchers.IO) {\n            val conn = URL(BillingConfig.SERVER_BASE + path).openConnection() as HttpURLConnection\n            try {\n                conn.requestMethod = "POST"\n                conn.connectTimeout = 30_000\n                conn.readTimeout = 60_000\n                conn.doOutput = true\n                conn.setRequestProperty("Content-Type", "application/json; charset=utf-8")\n                conn.outputStream.use { it.write(body.toString().toByteArray(Charsets.UTF_8)) }\n                val code = conn.responseCode\n                val stream = if (code in 200..299) conn.inputStream else conn.errorStream\n                val text = stream?.bufferedReader(Charsets.UTF_8)?.use { it.readText() } ?: ""\n                Pair(code, text)\n            } finally {\n                conn.disconnect()\n            }\n        }\n\n    private fun pendingOrder(): String? {\n        val id = prefs.getString(KEY_ORDER, null)\n        val ts = prefs.getLong(KEY_ORDER_TS, 0L)\n        if (id.isNullOrBlank()) return null\n        if (System.currentTimeMillis() - ts > MAX_ORDER_AGE_MS) {\n            clearOrder()\n            return null\n        }\n        return id\n    }\n\n    private fun clearOrder() {\n        prefs.edit().remove(KEY_ORDER).remove(KEY_ORDER_TS).commit()\n    }\n\n    override suspend fun paymentUrl(): String {\n        val deviceId = getDeviceId()\n        val body = JSONObject()\n            .put("deviceId", deviceId)\n            .put("packageName", BillingConfig.PACKAGE_NAME)\n            .put("packId", BillingConfig.PACK_ID)\n        val (code, text) = postJson("/api/nowpayments/create-invoice", body)\n        if (code !in 200..299) {\n            val err = try { JSONObject(text).optString("error", "") } catch (e: Exception) { "" }\n            throw IllegalStateException("خطأ من الخادم (" + code + (if (err.isNotBlank()) " - " + err else "") + ")")\n        }\n        val json = JSONObject(text)\n        val url = json.optString("invoice_url", "")\n        val orderId = json.optString("orderId", "")\n        if (url.isBlank() || orderId.isBlank()) throw IllegalStateException("لم يرجع الخادم رابط دفع")\n        prefs.edit()\n            .putString(KEY_ORDER, orderId)\n            .putLong(KEY_ORDER_TS, System.currentTimeMillis())\n            .commit()\n        return url\n    }\n\n    override suspend fun verify(): VerifyResult {\n        try {\n            val deviceId = getDeviceId()\n\n            // 1) الطلب الحالي عبر الخادم\n            val orderId = pendingOrder()\n            if (orderId != null) {\n                val body = JSONObject().put("deviceId", deviceId).put("orderId", orderId)\n                val (code, text) = postJson("/api/nowpayments/status", body)\n                if (code in 200..299) {\n                    val status = JSONObject(text).optString("status", "")\n                    if (status == "paid") {\n                        clearOrder()\n                        return VerifyResult.Paid\n                    }\n                    if (status == "mismatch") {\n                        clearOrder()\n                        return VerifyResult.NotPaid("المبلغ المدفوع لا يطابق السعر. تواصل مع الدعم.")\n                    }\n                } else if (code == 404) {\n                    clearOrder()\n                }\n            }\n\n            // 2) تحقق احتياطي لمن دفع سابقاً عبر الرابط القديم (purchases/{deviceId})\n            try {\n                ensureSignedIn()\n                val snapshot = db.collection("purchases").document(deviceId).get().await()\n                if (snapshot.exists() && snapshot.getBoolean("paid") == true) {\n                    return VerifyResult.Paid\n                }\n            } catch (e: CancellationException) {\n                throw e\n            } catch (e: Exception) {\n                // الاحتياطي فقط؛ نتجاهل خطأه ونعرض رسالة «لم يصل التأكيد»\n            }\n\n            return VerifyResult.NotPaid("لم يصل تأكيد الدفع بعد. يرجى الانتظار بضع دقائق والمحاولة مجدداً.")\n        } catch (e: CancellationException) {\n            throw e\n        } catch (e: Exception) {\n            return VerifyResult.Error(e.message ?: "تعذّر الاتصال بالخادم")\n        }\n    }\n\n    private companion object {\n        const val KEY_ORDER = "pending_order"\n        const val KEY_ORDER_TS = "pending_order_ts"\n        const val MAX_ORDER_AGE_MS = 24L * 60L * 60L * 1000L\n    }\n}\n', 'app/src/main/java/io/mycompany/gradiometer/billing/PaywallDialog.kt': 'package io.mycompany.gradiometer.billing\n\nimport androidx.compose.foundation.layout.Arrangement\nimport androidx.compose.foundation.layout.Column\nimport androidx.compose.foundation.layout.Row\nimport androidx.compose.foundation.layout.fillMaxWidth\nimport androidx.compose.foundation.layout.size\nimport androidx.compose.material3.AlertDialog\nimport androidx.compose.material3.Button\nimport androidx.compose.material3.CircularProgressIndicator\nimport androidx.compose.material3.MaterialTheme\nimport io.mycompany.gradiometer.i18n.Text\nimport androidx.compose.material3.TextButton\nimport androidx.compose.runtime.Composable\nimport androidx.compose.ui.Alignment\nimport androidx.compose.ui.Modifier\nimport androidx.compose.ui.res.stringResource\nimport androidx.compose.ui.text.font.FontWeight\nimport io.mycompany.gradiometer.R\nimport androidx.compose.ui.text.style.TextAlign\nimport androidx.compose.ui.unit.dp\nimport androidx.compose.ui.unit.sp\nimport androidx.compose.ui.window.DialogProperties\n\n/**\n * حوار التفعيل: يظهر عند أول ضغطة على «اتصال بالجهاز المختار» إن لم يكن المستخدم قد دفع.\n *  1) «الدفع الآن» يفتح صفحة NOWPayments في المتصفح الخارجي (المحافظ الرقمية تعمل أفضل هناك).\n *  2) بعد إتمام الدفع يعود للتطبيق ويضغط «لقد أتممت الدفع» فيُحفظ التفعيل ويبدأ الاتصال.\n */\n@Composable\nfun PaywallDialog(\n    linkOpened: Boolean,\n    verifying: Boolean,\n    error: String?,\n    onPayNow: () -> Unit,\n    onConfirmPaid: () -> Unit,\n    onDismiss: () -> Unit\n) {\n    AlertDialog(\n        onDismissRequest = { if (!verifying) onDismiss() },\n        properties = DialogProperties(\n            dismissOnBackPress = !verifying,\n            dismissOnClickOutside = !verifying\n        ),\n        title = { Text("🔓 تفعيل الاتصال الدائم", fontWeight = FontWeight.Bold) },\n        text = {\n            Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {\n                Text(\n                    "تفعيل الاتصال الدائم بجهاز ESP32 عبر البلوتوث يتطلب رسماً لمرة واحدة فقط.",\n                    style = MaterialTheme.typography.bodyMedium\n                )\n                Text(\n                    BillingConfig.PRICE_LABEL,\n                    fontSize = 40.sp,\n                    fontWeight = FontWeight.Bold,\n                    color = MaterialTheme.colorScheme.primary,\n                    textAlign = TextAlign.Center,\n                    modifier = Modifier.fillMaxWidth()\n                )\n                Text(\n                    stringResource(R.string.paywall_provider, BillingConfig.PROVIDER),\n                    style = MaterialTheme.typography.bodySmall,\n                    color = MaterialTheme.colorScheme.onSurfaceVariant,\n                    textAlign = TextAlign.Center,\n                    modifier = Modifier.fillMaxWidth()\n                )\n\n                Button(onClick = onPayNow, enabled = !verifying, modifier = Modifier.fillMaxWidth()) {\n                    Text(stringResource(if (linkOpened) R.string.nowpay_pay_again else R.string.nowpay_pay_now))\n                }\n                Text(\n                    stringResource(if (linkOpened) R.string.nowpay_hint_opened else R.string.nowpay_hint_first),\n                    style = MaterialTheme.typography.bodySmall,\n                    color = MaterialTheme.colorScheme.onSurfaceVariant\n                )\n\n                if (verifying) {\n                    Row(\n                        Modifier.fillMaxWidth(),\n                        verticalAlignment = Alignment.CenterVertically,\n                        horizontalArrangement = Arrangement.spacedBy(10.dp)\n                    ) {\n                        CircularProgressIndicator(Modifier.size(20.dp), strokeWidth = 2.dp)\n                        Text(stringResource(R.string.nowpay_verifying), style = MaterialTheme.typography.bodyMedium)\n                    }\n                }\n                error?.let {\n                    Text(it, color = MaterialTheme.colorScheme.error, style = MaterialTheme.typography.bodySmall)\n                }\n            }\n        },\n        confirmButton = {\n            Button(onClick = onConfirmPaid, enabled = linkOpened && !verifying) {\n                Text(stringResource(R.string.nowpay_confirm))\n            }\n        },\n        dismissButton = {\n            TextButton(onClick = onDismiss, enabled = !verifying) { Text("لاحقاً") }\n        }\n    )\n}\n', 'app/src/main/java/io/mycompany/gradiometer/bluetooth/BluetoothService.kt': 'package io.mycompany.gradiometer.bluetooth\n\nimport android.Manifest\nimport android.annotation.SuppressLint\nimport android.bluetooth.BluetoothAdapter\nimport android.bluetooth.BluetoothDevice\nimport android.bluetooth.BluetoothManager\nimport android.bluetooth.BluetoothSocket\nimport android.content.Context\nimport android.content.pm.PackageManager\nimport android.os.Build\nimport androidx.core.content.ContextCompat\nimport io.mycompany.gradiometer.R\nimport kotlinx.coroutines.CoroutineScope\nimport kotlinx.coroutines.Dispatchers\nimport kotlinx.coroutines.Job\nimport kotlinx.coroutines.SupervisorJob\nimport kotlinx.coroutines.cancel\nimport kotlinx.coroutines.channels.BufferOverflow\nimport kotlinx.coroutines.flow.MutableSharedFlow\nimport kotlinx.coroutines.flow.MutableStateFlow\nimport kotlinx.coroutines.flow.SharedFlow\nimport kotlinx.coroutines.flow.StateFlow\nimport kotlinx.coroutines.flow.asSharedFlow\nimport kotlinx.coroutines.flow.asStateFlow\nimport kotlinx.coroutines.isActive\nimport kotlinx.coroutines.launch\nimport kotlinx.coroutines.withContext\nimport java.io.BufferedReader\nimport java.io.IOException\nimport java.io.InputStreamReader\nimport java.io.OutputStream\nimport java.util.UUID\n\n/** قراءة واحدة: وقت الاستلام + مصفوفة القنوات (مثلاً: [حساس1, حساس2]) */\nclass GradiometerReading(\n    val timestampMs: Long,\n    val values: DoubleArray\n)\n\nsealed interface BtState {\n    data object Disconnected : BtState\n    data object Connecting : BtState\n    data class Connected(val deviceName: String) : BtState\n    data class Error(val message: String) : BtState\n}\n\n/**\n * خدمة البلوتوث (Bluetooth Classic - SPP) للاتصال مع ESP32.\n *\n * البروتوكول المتوقع من ESP32: سطر نصي لكل عينة، القيم مفصولة بفاصلة وينتهي بـ \\n\n * مثال:  "1234,1198\\n"  أو  "12.5,11.9,0.3\\n"\n * مع الميل (MPU6050):  "S1,S2,Roll,Pitch\\n"  مثل  "1234,1198,1.2,-0.8\\n"  (الزوايا بالدرجات: القناة 3 = Roll، 4 = Pitch)\n */\nclass BluetoothService(context: Context) {\n\n    private val appContext = context.applicationContext\n    private val adapter: BluetoothAdapter? =\n        (appContext.getSystemService(Context.BLUETOOTH_SERVICE) as? BluetoothManager)?.adapter\n\n    private val scope = CoroutineScope(SupervisorJob() + Dispatchers.IO)\n    private var readJob: Job? = null\n    private var socket: BluetoothSocket? = null\n    private var output: OutputStream? = null\n\n    private val _state = MutableStateFlow<BtState>(BtState.Disconnected)\n    val state: StateFlow<BtState> = _state.asStateFlow()\n\n    // DROP_OLDEST حتى لا يتوقف القارئ إذا كانت الواجهة أبطأ من البيانات\n    private val _readings = MutableSharedFlow<GradiometerReading>(\n        extraBufferCapacity = 512,\n        onBufferOverflow = BufferOverflow.DROP_OLDEST\n    )\n    val readings: SharedFlow<GradiometerReading> = _readings.asSharedFlow()\n\n    /** أحداث أزرار الجهاز: عند ضغط زر Scan يرسل الـ ESP32 السطر SCAN (أو BTN / BUTTON) */\n    private val _events = MutableSharedFlow<String>(\n        extraBufferCapacity = 16,\n        onBufferOverflow = BufferOverflow.DROP_OLDEST\n    )\n    val events: SharedFlow<String> = _events.asSharedFlow()\n\n    // ---------------------------------------------------------------- الأذونات\n\n    fun hasPermission(): Boolean =\n        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) {\n            ContextCompat.checkSelfPermission(\n                appContext, Manifest.permission.BLUETOOTH_CONNECT\n            ) == PackageManager.PERMISSION_GRANTED\n        } else true\n\n    val isBluetoothOn: Boolean get() = adapter?.isEnabled == true\n\n    // ---------------------------------------------------- 1) الأجهزة المقترنة\n\n    @SuppressLint("MissingPermission")\n    fun getPairedDevices(): List<BluetoothDevice> {\n        if (!hasPermission()) return emptyList()\n        return adapter?.bondedDevices?.toList().orEmpty()\n    }\n\n    /** يبحث بالاسم بين الأجهزة المقترنة (مثلاً "Gradiometer" أو "ESP32") */\n    @SuppressLint("MissingPermission")\n    fun findPairedByName(namePart: String): BluetoothDevice? =\n        getPairedDevices().firstOrNull {\n            it.name?.contains(namePart, ignoreCase = true) == true\n        }\n\n    // ------------------------------------------------------------- الاتصال\n\n    @SuppressLint("MissingPermission")\n    suspend fun connect(device: BluetoothDevice): Result<Unit> = withContext(Dispatchers.IO) {\n        if (!hasPermission()) {\n            _state.value = BtState.Error("إذن BLUETOOTH_CONNECT غير ممنوح")\n            return@withContext Result.failure(SecurityException("No BT permission"))\n        }\n        disconnect()\n        _state.value = BtState.Connecting\n        try {\n            adapter?.cancelDiscovery() // البحث الجاري يبطئ/يفشل الاتصال\n            val s = device.createRfcommSocketToServiceRecord(SPP_UUID)\n            s.connect() // blocking\n            socket = s\n            output = s.outputStream\n            _state.value = BtState.Connected(device.name ?: device.address)\n            startReading(s)\n            Result.success(Unit)\n        } catch (e: IOException) {\n            closeQuietly()\n            _state.value = BtState.Error(e.message ?: "فشل الاتصال")\n            Result.failure(e)\n        }\n    }\n\n    fun disconnect() {\n        readJob?.cancel()\n        readJob = null\n        closeQuietly()\n        if (_state.value !is BtState.Error) _state.value = BtState.Disconnected\n    }\n\n    /** إرسال أمر إلى ESP32 (مثلاً "START\\n" أو "CAL\\n") */\n    suspend fun send(command: String): Result<Unit> = withContext(Dispatchers.IO) {\n        try {\n            output?.apply { write(command.toByteArray()); flush() }\n                ?: return@withContext Result.failure(IOException("غير متصل"))\n            Result.success(Unit)\n        } catch (e: IOException) {\n            Result.failure(e)\n        }\n    }\n\n    /** يجب استدعاؤها عند التخلص من الخدمة (onCleared في الـ ViewModel) */\n    fun release() {\n        disconnect()\n        scope.cancel()\n    }\n\n    // ------------------------------------------- 2) حلقة القراءة في الخلفية\n\n    private fun startReading(s: BluetoothSocket) {\n        readJob = scope.launch {\n            try {\n                val reader = BufferedReader(InputStreamReader(s.inputStream, Charsets.US_ASCII))\n                while (isActive) {\n                    // readLine تحجب الخيط؛ إغلاق الـ socket ينهيها بـ IOException\n                    val line = reader.readLine() ?: break\n                    val event = parseEvent(line)\n                    if (event != null) { _events.tryEmit(event); continue }\n                    val values = parseLine(line) ?: continue\n                    _readings.tryEmit(GradiometerReading(System.currentTimeMillis(), values))\n                }\n            } catch (e: IOException) {\n                if (isActive) _state.value = BtState.Error(appContext.getString(R.string.bluetooth_disconnect_error, e.message ?: ""))\n            } finally {\n                closeQuietly()\n                if (_state.value is BtState.Connected) _state.value = BtState.Disconnected\n            }\n        }\n    }\n\n    private fun closeQuietly() {\n        try { output?.close() } catch (_: IOException) {}\n        try { socket?.close() } catch (_: IOException) {}\n        output = null\n        socket = null\n    }\n\n    companion object {\n        /** UUID القياسي لـ Serial Port Profile (يستخدمه BluetoothSerial في ESP32) */\n        val SPP_UUID: UUID = UUID.fromString("00001101-0000-1000-8000-00805F9B34FB")\n\n        /**\n         * يتعرّف على أسطر أزرار الجهاز (مثل SCAN أو BTN:1) قبل أن تُعامل كقراءات.\n         * يرجع "SCAN" إن كان السطر ضغطة زر، وإلا null.\n         */\n        fun parseEvent(raw: String): String? {\n            val t = raw.trim().uppercase()\n            return if (t.startsWith("SCAN") || t.startsWith("BTN") || t.startsWith("BUTTON")) "SCAN" else null\n        }\n\n        // ---------------------------------------- 3) فك تحويل البيانات\n\n        /**\n         * يحوّل سطراً نصياً إلى مصفوفة أرقام.\n         * يقبل الفواصل "," أو ";" أو المسافات، ويتجاهل بادئة مثل "D:".\n         * يرجع null إذا كان السطر فارغاً أو تالفاً (قيمة غير رقمية).\n         */\n        fun parseLine(raw: String): DoubleArray? {\n            var line = raw.trim()\n            if (line.isEmpty()) return null\n            val colon = line.indexOf(\':\')\n            if (colon in 0..3) line = line.substring(colon + 1).trim() // "D:1,2" -> "1,2"\n\n            val parts = line.split(\',\', \';\', \' \', \'\\t\').filter { it.isNotBlank() }\n            if (parts.isEmpty()) return null\n\n            val out = DoubleArray(parts.size)\n            for (i in parts.indices) {\n                out[i] = parts[i].toDoubleOrNull() ?: return null // سطر تالف -> تجاهله كاملاً\n            }\n            return out\n        }\n\n        /**\n         * تحويل قراءة ADS1115 الخام (16-bit signed) إلى فولت.\n         * fullScaleVolts حسب الـ gain: ±6.144 / ±4.096 / ±2.048 / ±1.024 / ±0.512 / ±0.256\n         */\n        fun adsRawToVolts(raw: Double, fullScaleVolts: Double = 4.096): Double =\n            raw * fullScaleVolts / 32768.0\n    }\n}\n\n', 'app/src/main/java/io/mycompany/gradiometer/bluetooth/BluetoothControlViewModel.kt': 'package io.mycompany.gradiometer.bluetooth\n\nimport android.annotation.SuppressLint\nimport android.app.Application\nimport android.content.ActivityNotFoundException\nimport android.content.Intent\nimport android.net.Uri\nimport android.os.SystemClock\nimport io.mycompany.gradiometer.billing.NowPaymentsLinkGateway\nimport io.mycompany.gradiometer.billing.PaymentGateway\nimport io.mycompany.gradiometer.billing.PurchaseStore\nimport io.mycompany.gradiometer.billing.VerifyResult\nimport androidx.lifecycle.AndroidViewModel\nimport androidx.lifecycle.viewModelScope\nimport kotlinx.coroutines.CancellationException\nimport kotlinx.coroutines.delay\nimport kotlinx.coroutines.flow.MutableStateFlow\nimport kotlinx.coroutines.flow.SharedFlow\nimport kotlinx.coroutines.flow.StateFlow\nimport kotlinx.coroutines.flow.asStateFlow\nimport kotlinx.coroutines.flow.update\nimport kotlinx.coroutines.launch\n\n/** جهاز مقترن مبسّط للعرض في الواجهة (بدون الاعتماد على BluetoothDevice). */\ndata class PairedDevice(val name: String, val address: String) {\n    /** يطابق الأسماء المتوقعة لجهازك */\n    val isLikelyTarget: Boolean\n        get() = name.contains("ESP32", ignoreCase = true) ||\n                name.contains("Gradiometer", ignoreCase = true)\n}\n\ndata class BluetoothUiState(\n    val hasPermission: Boolean = false,\n    val bluetoothOn: Boolean = false,\n    val scanned: Boolean = false,\n    val devices: List<PairedDevice> = emptyList(),\n    val selectedAddress: String? = null,\n    val connection: BtState = BtState.Disconnected,\n    val lastReading: GradiometerReading? = null,\n    /** آخر N عينة (الأقدم أولاً) لرسم المخطط */\n    val recent: List<GradiometerReading> = emptyList(),\n    val totalSamples: Long = 0,\n    val samplesPerSecond: Int = 0,\n    /** هل دفع المستخدم رسم الاتصال (لمرة واحدة)؟ يُحفظ في SharedPreferences */\n    val unlocked: Boolean = false,\n    val showPaywall: Boolean = false,\n    /** جارٍ التحقق من الدفع */\n    val purchasing: Boolean = false,\n    val purchaseError: String? = null,\n    /** فتح المستخدم صفحة الدفع (لتبقى خطوة «لقد أتممت الدفع» متاحة) */\n    val paymentLinkOpened: Boolean = false\n)\n\nclass BluetoothControlViewModel(app: Application) : AndroidViewModel(app) {\n\n    private val bt = BluetoothService(app)\n\n    // ---- الدفع: حالة التفعيل المحفوظة + رابط NOWPayments (دفع بالعملات الرقمية)\n    private val store = PurchaseStore(app)\n    private val gateway: PaymentGateway = NowPaymentsLinkGateway(app.applicationContext)\n\n    /** تدفق العينات الحيّة (يستهلكه GridScanScreen) */\n    val readings: SharedFlow<GradiometerReading> get() = bt.readings\n\n    /** ضغطات أزرار الجهاز (زر Scan) — يستهلكها LiveGridViewModel */\n    val deviceEvents: SharedFlow<String> get() = bt.events\n\n    private val _ui = MutableStateFlow(\n        BluetoothUiState(unlocked = store.isUnlocked, paymentLinkOpened = store.paymentStarted)\n    )\n    val ui: StateFlow<BluetoothUiState> = _ui.asStateFlow()\n\n    // تُعدَّل كلها على الـ Main thread فقط (viewModelScope) فلا حاجة لمزامنة\n    private val buffer = ArrayDeque<GradiometerReading>()\n    private var total = 0L\n    private var dirty = false\n\n    init {\n        refreshStatus()\n        viewModelScope.launch { bt.state.collect { s -> _ui.update { it.copy(connection = s) } } }\n        viewModelScope.launch { bt.readings.collect(::onReading) }\n        startUiTicker()\n    }\n\n    // ------------------------------------------------------------ الأذونات والفحص\n\n    fun refreshStatus() {\n        _ui.update { it.copy(hasPermission = bt.hasPermission(), bluetoothOn = bt.isBluetoothOn) }\n    }\n\n    @SuppressLint("MissingPermission")\n    fun scanPaired() {\n        refreshStatus()\n        if (!bt.hasPermission() || !bt.isBluetoothOn) return\n\n        val list = bt.getPairedDevices().map { PairedDevice(it.name ?: "بدون اسم", it.address) }\n        _ui.update { s ->\n            val keep = s.selectedAddress?.takeIf { sel -> list.any { it.address == sel } }\n            s.copy(\n                scanned = true,\n                devices = list,\n                selectedAddress = keep ?: list.firstOrNull { it.isLikelyTarget }?.address\n            )\n        }\n    }\n\n    fun selectDevice(address: String) {\n        _ui.update { it.copy(selectedAddress = address) }\n    }\n\n    // ------------------------------------------------------------------- الاتصال\n\n    fun connect() {\n        val s = _ui.value\n        val address = s.selectedAddress ?: return\n        if (s.connection is BtState.Connecting || s.connection is BtState.Connected) return\n\n        // شرط الدفع: أول اتصال يتطلب رسماً لمرة واحدة؛ بعد الدفع لا يُطلب أبداً\n        if (!s.unlocked) {\n            _ui.update { it.copy(showPaywall = true, purchaseError = null) }\n            return\n        }\n        val device = bt.getPairedDevices().firstOrNull { it.address == address } ?: return\n\n        resetStats()\n        viewModelScope.launch { bt.connect(device) } // الحالة تصل عبر bt.state\n    }\n\n    fun disconnect() = bt.disconnect()\n\n    // ------------------------------------------------------------------- الدفع\n\n    fun dismissPaywall() {\n        if (_ui.value.purchasing) return\n        _ui.update { it.copy(showPaywall = false, purchaseError = null) }\n    }\n\n    /** «الدفع الآن»: يفتح رابط NOWPayments في المتصفح الخارجي. */\n    fun openPaymentPage() {\n        viewModelScope.launch {\n            try {\n                val url = gateway.paymentUrl()\n                val intent = Intent(Intent.ACTION_VIEW, Uri.parse(url))\n                    .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)\n                getApplication<Application>().startActivity(intent)\n                store.markPaymentStarted()\n                _ui.update { it.copy(paymentLinkOpened = true, purchaseError = null) }\n            } catch (e: CancellationException) {\n                throw e\n            } catch (e: ActivityNotFoundException) {\n                _ui.update { it.copy(purchaseError = "لا يوجد متصفح لفتح صفحة الدفع على هذا الجهاز") }\n            } catch (e: Exception) {\n                _ui.update { it.copy(purchaseError = "تعذّر فتح صفحة الدفع: ${e.message ?: ""}") }\n            }\n        }\n    }\n\n    /** «لقد أتممت الدفع»: يتحقق عبر البوابة، وعند النجاح يحفظ التفعيل دائماً ويُكمل الاتصال. */\n    fun confirmPayment() {\n        val s = _ui.value\n        if (s.purchasing || !s.paymentLinkOpened) return\n        _ui.update { it.copy(purchasing = true, purchaseError = null) }\n        viewModelScope.launch {\n            val result = try {\n                gateway.verify()\n            } catch (e: CancellationException) {\n                throw e\n            } catch (e: Exception) {\n                VerifyResult.Error(e.message ?: "تعذّر التحقق من الدفع")\n            }\n            when (result) {\n                VerifyResult.Paid -> {\n                    store.unlock() // حفظ دائم (SharedPreferences): لن يُطلب الدفع مرة أخرى\n                    _ui.update {\n                        it.copy(unlocked = true, purchasing = false, showPaywall = false, purchaseError = null)\n                    }\n                    connect() // يُكمل الاتصال الذي كان المستخدم قد طلبه\n                }\n                is VerifyResult.NotPaid -> _ui.update { it.copy(purchasing = false, purchaseError = result.message) }\n                is VerifyResult.Error -> _ui.update { it.copy(purchasing = false, purchaseError = result.message) }\n            }\n        }\n    }\n\n    private fun resetStats() {\n        buffer.clear()\n        total = 0\n        dirty = false\n        _ui.update {\n            it.copy(lastReading = null, recent = emptyList(), totalSamples = 0, samplesPerSecond = 0)\n        }\n    }\n\n    // ------------------------------------------------------------ البيانات الحيّة\n\n    private fun onReading(r: GradiometerReading) {\n        buffer.addLast(r)\n        if (buffer.size > MAX_BUFFER) buffer.removeFirst()\n        total++\n        dirty = true\n    }\n\n    /**\n     * قد تصل مئات العينات في الثانية؛ تحديث الواجهة مع كل عينة يرهق الـ Compose.\n     * لذلك نجمّع العينات وننشر الحالة 10 مرات في الثانية فقط.\n     */\n    private fun startUiTicker() = viewModelScope.launch {\n        var lastTotal = 0L\n        var lastTime = SystemClock.elapsedRealtime()\n        while (true) {\n            delay(UI_REFRESH_MS)\n            val now = SystemClock.elapsedRealtime()\n            var rate = _ui.value.samplesPerSecond\n            if (now - lastTime >= 1000) {\n                rate = ((total - lastTotal) * 1000 / (now - lastTime)).toInt()\n                lastTotal = total\n                lastTime = now\n            }\n            if (dirty || rate != _ui.value.samplesPerSecond) {\n                dirty = false\n                _ui.update {\n                    it.copy(\n                        lastReading = buffer.lastOrNull(),\n                        recent = buffer.toList(),\n                        totalSamples = total,\n                        samplesPerSecond = rate\n                    )\n                }\n            }\n        }\n    }\n\n    override fun onCleared() {\n        bt.release()\n    }\n\n    private companion object {\n        const val MAX_BUFFER = 120\n        const val UI_REFRESH_MS = 100L\n    }\n}\n\n', 'app/src/main/java/io/mycompany/gradiometer/bluetooth/BluetoothControlScreen.kt': 'package io.mycompany.gradiometer.bluetooth\n\nimport android.Manifest\nimport android.bluetooth.BluetoothAdapter\nimport android.content.Intent\nimport android.os.Build\nimport androidx.activity.compose.rememberLauncherForActivityResult\nimport androidx.activity.result.contract.ActivityResultContracts\nimport androidx.compose.foundation.Canvas\nimport androidx.compose.foundation.background\nimport androidx.compose.foundation.layout.Arrangement\nimport androidx.compose.foundation.layout.Box\nimport androidx.compose.foundation.layout.Column\nimport androidx.compose.foundation.layout.Row\nimport androidx.compose.foundation.layout.Spacer\nimport androidx.compose.foundation.layout.fillMaxWidth\nimport androidx.compose.foundation.layout.padding\nimport androidx.compose.foundation.layout.size\nimport androidx.compose.foundation.selection.selectable\nimport androidx.compose.foundation.shape.CircleShape\nimport androidx.compose.material3.Button\nimport androidx.compose.material3.Card\nimport androidx.compose.material3.CardDefaults\nimport androidx.compose.material3.CircularProgressIndicator\nimport androidx.compose.material3.MaterialTheme\nimport androidx.compose.material3.OutlinedButton\nimport androidx.compose.material3.RadioButton\nimport io.mycompany.gradiometer.R\nimport io.mycompany.gradiometer.i18n.Text\nimport androidx.compose.runtime.Composable\nimport androidx.compose.ui.Alignment\nimport androidx.compose.ui.Modifier\nimport androidx.compose.ui.res.stringResource\nimport androidx.compose.ui.draw.clip\nimport androidx.compose.ui.geometry.Offset\nimport androidx.compose.ui.graphics.Color\nimport androidx.compose.ui.graphics.Path\nimport androidx.compose.ui.graphics.drawscope.Stroke\nimport androidx.compose.ui.semantics.Role\nimport androidx.compose.ui.text.font.FontFamily\nimport androidx.compose.ui.text.font.FontWeight\nimport androidx.compose.ui.unit.dp\n\n/*\n * مكوّنات الاتصال المشتركة (تُستخدم في تبويب «بحث حي» وفي شريط الحالة العلوي).\n * بقي اسم الملف كما هو حتى لا يتعارض مع نسخة قديمة إن كانت مرفوعة على GitHub.\n */\n\n// ============================================================ مسار الأذونات\n\n/** أذونات -> تشغيل البلوتوث -> عرض الأجهزة المقترنة والاتصال. */\n@Composable\ninternal fun BluetoothDevicesPanel(vm: BluetoothControlViewModel, ui: BluetoothUiState) {\n    val enableBtLauncher = rememberLauncherForActivityResult(\n        ActivityResultContracts.StartActivityForResult()\n    ) { vm.scanPaired() }\n\n    fun proceed() {\n        vm.refreshStatus()\n        if (!vm.ui.value.bluetoothOn) {\n            enableBtLauncher.launch(Intent(BluetoothAdapter.ACTION_REQUEST_ENABLE))\n        } else {\n            vm.scanPaired()\n        }\n    }\n\n    val permissionLauncher = rememberLauncherForActivityResult(\n        ActivityResultContracts.RequestPermission()\n    ) { granted ->\n        vm.refreshStatus()\n        if (granted) proceed()\n    }\n\n    fun onScanClick() {\n        vm.refreshStatus()\n        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S && !vm.ui.value.hasPermission) {\n            permissionLauncher.launch(Manifest.permission.BLUETOOTH_CONNECT)\n        } else {\n            proceed()\n        }\n    }\n\n    DevicesCard(\n        ui = ui,\n        onScan = ::onScanClick,\n        onSelect = vm::selectDevice,\n        onConnect = vm::connect,\n        onDisconnect = vm::disconnect\n    )\n}\n\n// ============================================================ حالة الاتصال\n\ninternal class StatusStyle(val label: String, val detail: String?, val color: Color)\n\ninternal fun styleOf(s: BtState): StatusStyle = when (s) {\n    BtState.Disconnected -> StatusStyle("غير متصل", null, Color(0xFF757575))\n    BtState.Connecting -> StatusStyle("جارٍ الاتصال…", null, Color(0xFFF9A825))\n    is BtState.Connected -> StatusStyle("متصل", s.deviceName, Color(0xFF2E7D32))\n    is BtState.Error -> StatusStyle("خطأ", s.message, Color(0xFFC62828))\n}\n\n@Composable\ninternal fun ConnectionStatusCard(state: BtState) {\n    val st = styleOf(state)\n    Card(\n        modifier = Modifier.fillMaxWidth(),\n        colors = CardDefaults.cardColors(containerColor = st.color.copy(alpha = 0.14f))\n    ) {\n        Row(\n            modifier = Modifier.padding(16.dp),\n            verticalAlignment = Alignment.CenterVertically,\n            horizontalArrangement = Arrangement.spacedBy(12.dp)\n        ) {\n            if (state is BtState.Connecting) {\n                CircularProgressIndicator(\n                    modifier = Modifier.size(18.dp), strokeWidth = 2.dp, color = st.color\n                )\n            } else {\n                Box(Modifier.size(18.dp).clip(CircleShape).background(st.color))\n            }\n            Column {\n                Text(st.label, style = MaterialTheme.typography.titleMedium, color = st.color,\n                    fontWeight = FontWeight.Bold)\n                st.detail?.let { Text(it, style = MaterialTheme.typography.bodyMedium) }\n            }\n        }\n    }\n}\n\n/** شريط رفيع يظهر فوق كل التبويبات ليبقى الاتصال مرئياً أثناء العمل الميداني. */\n@Composable\ninternal fun ConnectionStrip(state: BtState, samplesPerSecond: Int) {\n    val st = styleOf(state)\n    val extra = st.detail?.let { stringResource(R.string.connection_extra_detail, it) } ?: ""\n    val rate = if (state is BtState.Connected) stringResource(R.string.connection_sample_rate, samplesPerSecond) else ""\n    Row(\n        modifier = Modifier\n            .fillMaxWidth()\n            .background(st.color.copy(alpha = 0.14f))\n            .padding(horizontal = 12.dp, vertical = 4.dp),\n        verticalAlignment = Alignment.CenterVertically,\n        horizontalArrangement = Arrangement.spacedBy(8.dp)\n    ) {\n        Box(Modifier.size(8.dp).clip(CircleShape).background(st.color))\n        Text(st.label + extra + rate, style = MaterialTheme.typography.labelMedium, color = st.color)\n    }\n}\n\n// ================================================================== الأجهزة\n\n@Composable\nprivate fun DevicesCard(\n    ui: BluetoothUiState,\n    onScan: () -> Unit,\n    onSelect: (String) -> Unit,\n    onConnect: () -> Unit,\n    onDisconnect: () -> Unit\n) {\n    val connected = ui.connection is BtState.Connected\n    val connecting = ui.connection is BtState.Connecting\n\n    Card(Modifier.fillMaxWidth()) {\n        Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {\n            Text("الأجهزة المقترنة", style = MaterialTheme.typography.titleMedium)\n\n            Button(onClick = onScan, enabled = !connecting && !connected, modifier = Modifier.fillMaxWidth()) {\n                Text("فحص الأذونات والبحث عن الأجهزة")\n            }\n\n            // رسائل تشخيصية\n            if (!ui.hasPermission) {\n                Hint("إذن البلوتوث غير ممنوح بعد.")\n            } else if (!ui.bluetoothOn) {\n                Hint("البلوتوث مُطفأ، سيُطلب تشغيله عند الفحص.")\n            } else if (ui.scanned && ui.devices.isEmpty()) {\n                Hint("لا توجد أجهزة مقترنة. اقترن بالـ ESP32 من إعدادات البلوتوث في الهاتف أولاً.")\n            }\n\n            ui.devices.forEach { d ->\n                Row(\n                    modifier = Modifier\n                        .fillMaxWidth()\n                        .selectable(\n                            selected = d.address == ui.selectedAddress,\n                            enabled = !connected && !connecting,\n                            role = Role.RadioButton,\n                            onClick = { onSelect(d.address) }\n                        )\n                        .padding(vertical = 6.dp),\n                    verticalAlignment = Alignment.CenterVertically\n                ) {\n                    RadioButton(selected = d.address == ui.selectedAddress, onClick = null)\n                    Spacer(Modifier.size(12.dp))\n                    Column(Modifier.weight(1f)) {\n                        Text(d.name, style = MaterialTheme.typography.bodyLarge)\n                        Text(d.address, style = MaterialTheme.typography.bodySmall,\n                            fontFamily = FontFamily.Monospace)\n                    }\n                    if (d.isLikelyTarget) {\n                        Text("مقترح", style = MaterialTheme.typography.labelMedium,\n                            color = MaterialTheme.colorScheme.primary)\n                    }\n                }\n            }\n\n            if (connected) {\n                OutlinedButton(onClick = onDisconnect, modifier = Modifier.fillMaxWidth()) {\n                    Text("قطع الاتصال")\n                }\n            } else {\n                Button(\n                    onClick = onConnect,\n                    enabled = ui.selectedAddress != null && !connecting,\n                    modifier = Modifier.fillMaxWidth()\n                ) {\n                    Text(\n                        when {\n                            connecting -> "جارٍ الاتصال…"\n                            ui.unlocked -> "اتصال بالجهاز المختار"\n                            else -> stringResource(R.string.connection_price_once, io.mycompany.gradiometer.billing.BillingConfig.PRICE_LABEL)\n                        }\n                    )\n                }\n            }\n        }\n    }\n}\n\n// ================================================================ أدوات مشتركة\n\n@Composable\ninternal fun Hint(text: String) {\n    Text(text, style = MaterialTheme.typography.bodySmall,\n        color = MaterialTheme.colorScheme.onSurfaceVariant)\n}\n\n/**\n * مخطط خطي مصغّر.\n * sharedScale = true : كل الخطوط على مقياس واحد (للمقارنة المباشرة بين الحساسين).\n * sharedScale = false: لكل خط مقياسه المستقل.\n */\n@Composable\ninternal fun Sparkline(\n    series: List<List<Float>>,\n    colors: List<Color>,\n    modifier: Modifier = Modifier,\n    sharedScale: Boolean = false\n) {\n    Canvas(modifier) {\n        val all = series.flatten()\n        val gMin = all.minOrNull() ?: return@Canvas\n        val gMax = all.maxOrNull() ?: return@Canvas\n\n        series.forEachIndexed { idx, data ->\n            if (data.size < 2) return@forEachIndexed\n            val lo = if (sharedScale) gMin else data.min()\n            val hi = if (sharedScale) gMax else data.max()\n            val range = (hi - lo).takeIf { it > 1e-6f } ?: 1f\n            val stepX = size.width / (data.size - 1)\n            val pad = 6.dp.toPx()\n            val h = size.height - 2 * pad\n\n            val path = Path()\n            data.forEachIndexed { i, v ->\n                val p = Offset(i * stepX, pad + h * (1f - (v - lo) / range))\n                if (i == 0) path.moveTo(p.x, p.y) else path.lineTo(p.x, p.y)\n            }\n            drawPath(path, colors[idx % colors.size], style = Stroke(width = 2.dp.toPx()))\n        }\n    }\n}\n', 'app/src/main/java/io/mycompany/gradiometer/bluetooth/LiveDiff3D.kt': 'package io.mycompany.gradiometer.bluetooth\n\nimport androidx.compose.foundation.Canvas\nimport androidx.compose.foundation.background\nimport androidx.compose.foundation.layout.Arrangement\nimport androidx.compose.foundation.layout.Box\nimport androidx.compose.foundation.layout.Column\nimport androidx.compose.foundation.layout.ExperimentalLayoutApi\nimport androidx.compose.foundation.layout.FlowRow\nimport androidx.compose.foundation.layout.Row\nimport androidx.compose.foundation.layout.fillMaxWidth\nimport androidx.compose.foundation.layout.height\nimport androidx.compose.foundation.layout.padding\nimport androidx.compose.foundation.shape.RoundedCornerShape\nimport androidx.compose.material3.Card\nimport androidx.compose.material3.FilterChip\nimport androidx.compose.material3.MaterialTheme\nimport androidx.compose.material3.Slider\nimport io.mycompany.gradiometer.R\nimport io.mycompany.gradiometer.i18n.Text\nimport androidx.compose.runtime.Composable\nimport androidx.compose.runtime.CompositionLocalProvider\nimport androidx.compose.runtime.getValue\nimport androidx.compose.runtime.mutableFloatStateOf\nimport androidx.compose.runtime.mutableStateOf\nimport androidx.compose.runtime.remember\nimport androidx.compose.runtime.saveable.rememberSaveable\nimport androidx.compose.runtime.setValue\nimport androidx.compose.ui.Alignment\nimport androidx.compose.ui.Modifier\nimport androidx.compose.ui.res.stringResource\nimport androidx.compose.ui.draw.clip\nimport androidx.compose.ui.geometry.Offset\nimport androidx.compose.ui.geometry.Size\nimport androidx.compose.ui.graphics.Brush\nimport androidx.compose.ui.graphics.Color\nimport androidx.compose.ui.graphics.Path\nimport androidx.compose.ui.graphics.drawscope.DrawScope\nimport androidx.compose.ui.graphics.drawscope.Stroke\nimport androidx.compose.ui.graphics.lerp\nimport androidx.compose.ui.graphics.luminance\nimport androidx.compose.ui.platform.LocalLayoutDirection\nimport androidx.compose.ui.text.font.FontFamily\nimport androidx.compose.ui.text.font.FontWeight\nimport androidx.compose.ui.unit.LayoutDirection\nimport androidx.compose.ui.unit.dp\nimport androidx.compose.ui.unit.sp\nimport java.util.Locale\nimport kotlin.math.abs\nimport kotlin.math.exp\nimport kotlin.math.max\nimport kotlin.math.min\n\n/** عدد العينات الأخيرة المعروضة في المنظر ثلاثي الأبعاد */\nprivate const val WINDOW = 60\n\n/** إشارة تجريبية (قمة موجبة + فص سالب) لمعاينة التدرج اللوني قبل وصول بيانات حقيقية */\nprivate val DemoSeries: List<Float> = List(WINDOW) { i ->\n    val a = (i - 26) / 6f\n    val b = (i - 40) / 5f\n    150f * exp(-a * a) - 80f * exp(-b * b)\n}\n\nprivate fun fmt(v: Float, digits: Int = 1): String = String.format(Locale.US, "%.${digits}f", v)\n\n/**\n * بطاقة تبويب «بحث حي»: إشارة الجراديومتر (الفرق S1 − S2) كأعمدة ثلاثية الأبعاد ملوّنة بتدرج حسب القيمة.\n * - الأحدث إلى اليمين (مؤطَّر بالأبيض)، الارتفاع = الفرق (موجب لأعلى، سالب لأسفل).\n * - اللون: بارد (أزرق) للقيم السالبة ← الأخضر حول الصفر ← ساخن (أصفر/أحمر) للقيم الموجبة (لوحة حرارية افتراضياً).\n * - «طرح الإزاحة» يزيل متوسط النافذة ليظهر الشذوذ بدل فرق الحساسين الثابت.\n * - «حساسية الألوان» تضيّق مدى الألوان فتتشبّع الإشارات الضعيفة بسرعة وتُرى بوضوح.\n */\n@OptIn(ExperimentalLayoutApi::class)\n@Composable\nfun DiffSignal3DCard(recent: List<GradiometerReading>, modifier: Modifier = Modifier) {\n    var palette by rememberSaveable { mutableStateOf(Palette.Thermal) }\n    var gain by rememberSaveable { mutableFloatStateOf(1f) }\n    var removeOffset by rememberSaveable { mutableStateOf(true) }\n\n    val raw = remember(recent) {\n        recent.takeLast(WINDOW).mapNotNull { r ->\n            val a = r.values.getOrNull(0)\n            val b = r.values.getOrNull(1)\n            if (a != null && b != null) (a - b).toFloat() else null\n        }\n    }\n    val live = raw.size >= 2\n    val series = if (live) raw else DemoSeries\n    val diff = if (removeOffset) {\n        val mu = series.average().toFloat()\n        series.map { it - mu }\n    } else series\n    val maxAbs = max(diff.maxOf { abs(it) }, 1e-3f)\n    val lim = maxAbs / gain\n    val colorScale = ColorScale(-lim, lim, palette)\n    val current = diff.last()\n    val tileColor = colorScale.color(current)\n\n    Card(modifier.fillMaxWidth()) {\n        Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {\n            Text("الإشارة ثلاثية الأبعاد (S1 − S2)", style = MaterialTheme.typography.titleMedium)\n            if (!live) {\n                Text(\n                    "معاينة تجريبية للتدرج اللوني — تظهر القراءات الحقيقية عند الاتصال بالجهاز وإرسال قناتين.",\n                    style = MaterialTheme.typography.bodySmall,\n                    color = MaterialTheme.colorScheme.onSurfaceVariant\n                )\n            }\n\n            // لون اللحظة الحالية\n            Box(\n                Modifier\n                    .fillMaxWidth()\n                    .height(56.dp)\n                    .clip(RoundedCornerShape(10.dp))\n                    .background(tileColor),\n                contentAlignment = Alignment.Center\n            ) {\n                Text(\n                    (if (current > 0f) "+" else "") + fmt(current, 1),\n                    fontSize = 26.sp,\n                    fontFamily = FontFamily.Monospace,\n                    fontWeight = FontWeight.Bold,\n                    color = if (tileColor.luminance() > 0.5f) Color.Black else Color.White\n                )\n            }\n\n            Canvas(\n                Modifier\n                    .fillMaxWidth()\n                    .height(210.dp)\n                    .clip(RoundedCornerShape(8.dp))\n                    .background(MaterialTheme.colorScheme.surfaceVariant.copy(alpha = 0.4f))\n            ) { drawDiffBars3D(diff, maxAbs, colorScale) }\n\n            SignalColorBar(colorScale, current)\n\n            Text("لوحة الألوان", style = MaterialTheme.typography.labelLarge)\n            FlowRow(\n                horizontalArrangement = Arrangement.spacedBy(8.dp),\n                verticalArrangement = Arrangement.spacedBy(4.dp)\n            ) {\n                Palette.values().forEach { p ->\n                    FilterChip(selected = palette == p, onClick = { palette = p }, label = { Text(p.label) })\n                }\n                FilterChip(\n                    selected = removeOffset,\n                    onClick = { removeOffset = !removeOffset },\n                    label = { Text("طرح الإزاحة") }\n                )\n            }\n\n            Text(\n                stringResource(R.string.live_color_sensitivity, gain, lim),\n                style = MaterialTheme.typography.bodySmall\n            )\n            Slider(value = gain, onValueChange = { gain = it }, valueRange = 1f..10f)\n        }\n    }\n}\n\n/** شريط التدرج مع مؤشر القيمة الحالية */\n@Composable\nprivate fun SignalColorBar(cs: ColorScale, current: Float) {\n    Column {\n        Canvas(\n            Modifier\n                .fillMaxWidth()\n                .height(16.dp)\n                .clip(RoundedCornerShape(6.dp))\n        ) {\n            drawRect(Brush.horizontalGradient(cs.palette.stops))\n            val t = ((current - cs.lo) / (cs.hi - cs.lo)).coerceIn(0f, 1f)\n            val x = t * size.width\n            drawLine(Color.Black, Offset(x, 0f), Offset(x, size.height), 5f)\n            drawLine(Color.White, Offset(x, 0f), Offset(x, size.height), 2.5f)\n        }\n        CompositionLocalProvider(LocalLayoutDirection provides LayoutDirection.Ltr) {\n            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {\n                Text(fmt(cs.lo, 0), fontSize = 11.sp, fontFamily = FontFamily.Monospace)\n                Text("0", fontSize = 11.sp, fontFamily = FontFamily.Monospace)\n                Text(fmt(cs.hi, 0), fontSize = 11.sp, fontFamily = FontFamily.Monospace)\n            }\n        }\n    }\n}\n\n/** أعمدة بإسقاط مائل: الوجه الأمامي + العلوي (أفتح) + الأيمن (أغمق) */\nprivate fun DrawScope.drawDiffBars3D(diff: List<Float>, maxAbs: Float, cs: ColorScale) {\n    val n = diff.size\n    val depthX = size.width * 0.04f\n    val depthY = depthX * 0.8f\n    val plotW = size.width - depthX\n    val pitch = plotW / n\n    val barW = pitch * 0.72f\n    val zeroY = depthY + (size.height - depthY) / 2f\n    val halfH = (size.height - depthY) / 2f * 0.92f\n\n    fun quad(color: Color, a: Offset, b: Offset, c: Offset, d: Offset) {\n        val path = Path().apply {\n            moveTo(a.x, a.y); lineTo(b.x, b.y); lineTo(c.x, c.y); lineTo(d.x, d.y); close()\n        }\n        drawPath(path, color)\n    }\n\n    // خط الصفر (أمامي وخلفي)\n    val grid = Color.Gray.copy(alpha = 0.6f)\n    drawLine(grid, Offset(0f, zeroY), Offset(plotW, zeroY), 1.5f)\n    drawLine(grid, Offset(depthX, zeroY - depthY), Offset(size.width, zeroY - depthY), 1.5f)\n\n    var lastX = 0f\n    var lastTop = 0f\n    var lastH = 0f\n    for (i in 0 until n) {\n        val v = diff[i]\n        val h = v / maxAbs * halfH\n        val x0 = i * pitch + (pitch - barW) / 2f\n        val x1 = x0 + barW\n        val yTop = min(zeroY - h, zeroY)\n        val yBot = max(zeroY - h, zeroY)\n        val base = cs.color(v)\n        val topColor = lerp(base, Color.White, 0.25f)\n        val sideColor = lerp(base, Color.Black, 0.3f)\n\n        drawRect(base, Offset(x0, yTop), Size(barW, max(yBot - yTop, 1f)))\n        quad(sideColor, Offset(x1, yTop), Offset(x1 + depthX, yTop - depthY),\n            Offset(x1 + depthX, yBot - depthY), Offset(x1, yBot))\n        quad(topColor, Offset(x0, yTop), Offset(x1, yTop),\n            Offset(x1 + depthX, yTop - depthY), Offset(x0 + depthX, yTop - depthY))\n\n        lastX = x0; lastTop = yTop; lastH = max(yBot - yTop, 1f)\n    }\n\n    // إبراز أحدث عينة\n    drawRect(Color.White, Offset(lastX, lastTop), Size(barW, lastH), style = Stroke(2.5f))\n}\n', 'app/src/main/java/io/mycompany/gradiometer/bluetooth/LiveSearchScreen.kt': 'package io.mycompany.gradiometer.bluetooth\n\nimport androidx.compose.ui.res.stringResource\nimport io.mycompany.gradiometer.R\n\nimport android.media.AudioAttributes\nimport android.media.AudioFormat\nimport android.media.AudioManager\nimport android.media.AudioTrack\nimport android.media.ToneGenerator\nimport androidx.activity.compose.BackHandler\nimport androidx.compose.foundation.BorderStroke\nimport androidx.compose.foundation.Canvas\nimport androidx.compose.foundation.background\nimport androidx.compose.foundation.clickable\nimport androidx.compose.foundation.gestures.detectTapGestures\nimport androidx.compose.foundation.layout.Arrangement\nimport androidx.compose.foundation.layout.Box\nimport androidx.compose.foundation.layout.Column\nimport androidx.compose.foundation.layout.ExperimentalLayoutApi\nimport androidx.compose.foundation.layout.FlowRow\nimport androidx.compose.foundation.layout.Row\nimport androidx.compose.foundation.layout.Spacer\nimport androidx.compose.foundation.layout.fillMaxSize\nimport androidx.compose.foundation.layout.fillMaxWidth\nimport androidx.compose.foundation.layout.height\nimport androidx.compose.foundation.layout.padding\nimport androidx.compose.foundation.layout.size\nimport androidx.compose.foundation.layout.width\nimport androidx.compose.foundation.rememberScrollState\nimport androidx.compose.foundation.shape.CircleShape\nimport androidx.compose.foundation.shape.RoundedCornerShape\nimport androidx.compose.foundation.verticalScroll\nimport androidx.compose.material3.Button\nimport androidx.compose.material3.Card\nimport androidx.compose.material3.CardDefaults\nimport androidx.compose.material3.FilledTonalButton\nimport androidx.compose.material3.FilterChip\nimport androidx.compose.material3.HorizontalDivider\nimport androidx.compose.material3.LinearProgressIndicator\nimport androidx.compose.material3.MaterialTheme\nimport androidx.compose.material3.OutlinedButton\nimport androidx.compose.material3.Slider\nimport androidx.compose.material3.Switch\nimport androidx.compose.material3.Surface\nimport io.mycompany.gradiometer.i18n.Text\nimport androidx.compose.material3.TextButton\nimport androidx.compose.runtime.Composable\nimport androidx.compose.runtime.DisposableEffect\nimport androidx.compose.runtime.LaunchedEffect\nimport androidx.compose.runtime.getValue\nimport androidx.compose.runtime.mutableStateOf\nimport androidx.compose.runtime.remember\nimport androidx.compose.runtime.saveable.rememberSaveable\nimport androidx.compose.runtime.setValue\nimport androidx.compose.ui.Alignment\nimport androidx.compose.ui.Modifier\nimport androidx.compose.ui.draw.clip\nimport androidx.compose.ui.geometry.Offset\nimport androidx.compose.ui.geometry.Size\nimport androidx.compose.ui.graphics.Brush\nimport androidx.compose.ui.graphics.Color\nimport androidx.compose.ui.graphics.drawscope.Stroke\nimport androidx.compose.ui.input.pointer.pointerInput\nimport androidx.compose.ui.text.font.FontFamily\nimport androidx.compose.ui.text.font.FontWeight\nimport androidx.compose.ui.unit.dp\nimport androidx.compose.ui.unit.sp\nimport androidx.lifecycle.compose.collectAsStateWithLifecycle\nimport androidx.lifecycle.viewmodel.compose.viewModel\nimport java.text.SimpleDateFormat\nimport java.util.Locale\nimport kotlin.math.PI\nimport kotlin.math.abs\nimport kotlin.math.pow\nimport kotlin.math.roundToInt\nimport kotlin.math.sin\nimport kotlinx.coroutines.delay\n\n/** حد الميل الآمن (بالدرجات) لـ Roll و Pitch: أقل منه = ثبات (أخضر)، وما فوقه = خطر ميلان/اهتزاز (أحمر) */\nprivate const val TILT_LIMIT_DEG = 3.0\n/** الفاصل بين نغمات التنبيه أثناء استمرار الميلان وقت التسجيل */\nprivate const val TILT_BEEP_GAP_MS = 1500L\n\nprivate val Sensor1Color = Color(0xFF1E88E5)\nprivate val Sensor2Color = Color(0xFFE53935)\nprivate val DiffColor = Color(0xFF8E24AA)\nprivate val EmptyCell = Color(0xFF2B2B2B)\n\n/**\n * تبويب 1: الجراديومتر — بحث حي (شبكة مربعات).\n *  - الشاشة الرئيسية: قيم S1 / S2 / الفرق (آخر قيمة سُجّلت) بجانب لونها، ثم شريط الألوان، ثم المربعات بكل المساحة المتبقية.\n *  - كل مربع يُسجَّل تلقائياً كل ثانية (متوسط العينات). إيقاف مؤقت ومتابعة من زر الصفحة أو من زر Scan في الجهاز.\n *  - الإعدادات (عدد الخطوط، حجم الصفحة، البلوتوث، الألوان…) في صفحة مستقلة بملء الشاشة.\n */\n@OptIn(ExperimentalLayoutApi::class)\n@Composable\nfun LiveSearchScreen(\n    modifier: Modifier = Modifier,\n    vm: BluetoothControlViewModel = viewModel(),\n    gridVm: LiveGridViewModel = viewModel<LiveGridViewModel>(key = "livegrid")\n) {\n    val btUi by vm.ui.collectAsStateWithLifecycle()\n    val g by gridVm.ui.collectAsStateWithLifecycle()\n    LaunchedEffect(vm) { gridVm.bind(vm.readings, vm.deviceEvents) }\n\n    var showSettings by rememberSaveable { mutableStateOf(false) }\n    var source by rememberSaveable { mutableStateOf(FieldSource.Gradient) }\n    var palette by rememberSaveable { mutableStateOf(Palette.Thermal) }\n    var scaleMode by rememberSaveable { mutableStateOf(ScaleMode.Auto) }\n    var selected by remember(g.rows, g.cols) { mutableStateOf<Pair<Int, Int>?>(null) }\n    var soundOn by rememberSaveable { mutableStateOf(true) }\n    var tiltAlertOn by rememberSaveable { mutableStateOf(true) }\n    val tone = remember { PitchTone() }\n    DisposableEffect(Unit) { onDispose { tone.release() } }\n    val beeper = remember { TiltBeeper() }\n    DisposableEffect(Unit) { onDispose { beeper.release() } }\n\n    // ---- التحليل والألوان (يُعاد حسابه مرة كل مربع جديد) ----\n    val m1 = remember(g.s1, g.rows, g.cols) { toRows(g.s1, g.rows, g.cols) }\n    val m2 = remember(g.s2, g.rows, g.cols) { toRows(g.s2, g.rows, g.cols) }\n    val aS1 = remember(m1, m2) { analyze(m1, m2, FieldSource.S1, Background.None) }\n    val aS2 = remember(m1, m2) { analyze(m1, m2, FieldSource.S2, Background.None) }\n    val aD = remember(m1, m2) { analyze(m1, m2, FieldSource.Gradient, Background.None) }\n    val sc1 = remember(aS1, scaleMode, palette) { aS1?.let { resolveScale(it, scaleMode, Float.NaN, Float.NaN, palette) } }\n    val sc2 = remember(aS2, scaleMode, palette) { aS2?.let { resolveScale(it, scaleMode, Float.NaN, Float.NaN, palette) } }\n    val scD = remember(aD, scaleMode, palette) { aD?.let { resolveScale(it, scaleMode, Float.NaN, Float.NaN, palette) } }\n    val scSel = when (source) {\n        FieldSource.S1 -> sc1\n        FieldSource.S2 -> sc2\n        FieldSource.Gradient -> scD\n    }\n    val gridVals = remember(g.s1, g.s2, source) {\n        FloatArray(g.s1.size) { i ->\n            when (source) {\n                FieldSource.S1 -> g.s1[i]\n                FieldSource.S2 -> g.s2[i]\n                FieldSource.Gradient -> g.s1[i] - g.s2[i]\n            }\n        }\n    }\n\n    // زر الرجوع في النظام يغلق الإعدادات بدل الخروج\n    BackHandler(enabled = showSettings) { showSettings = false }\n\n    if (showSettings) {\n        LiveSettingsPage(\n            modifier = modifier,\n            g = g, gridVm = gridVm, btVm = vm, btUi = btUi,\n            palette = palette, onPalette = { palette = it },\n            scaleMode = scaleMode, onScaleMode = { scaleMode = it },\n            soundOn = soundOn, onSoundOn = { soundOn = it },\n            tiltAlertOn = tiltAlertOn, onTiltAlertOn = { tiltAlertOn = it },\n            onBack = { showSettings = false }\n        )\n        return\n    }\n\n    // ---- القيم المعروضة: آخر ثانية مسجّلة، وإن لم يوجد فالقراءة المباشرة ----\n    val live1 = btUi.lastReading?.values?.getOrNull(0)?.let { (it * VALUE_SCALE).toFloat() }\n    val live2 = btUi.lastReading?.values?.getOrNull(1)?.let { (it * VALUE_SCALE).toFloat() }\n    val recorded = g.lastS1.isFinite()\n    val v1: Float? = if (recorded) g.lastS1 else live1\n    val v2: Float? = if (recorded && g.lastS2.isFinite()) g.lastS2 else if (recorded) null else live2\n    val vd: Float? = if (v1 != null && v2 != null) v1 - v2 else null\n    val caption = if (recorded) "مسجّل" else "مباشر"\n\n    // ---- الصوت: حدة النغمة تتبع موضع اللون في التدرج (منخفض = نغمة غليظة، ذروة = نغمة حادة) ----\n    val vSel: Float? = when (source) {\n        FieldSource.S1 -> v1\n        FieldSource.S2 -> v2\n        FieldSource.Gradient -> vd\n    }\n    val tNorm: Float? = if (vSel != null && vSel.isFinite()) scSel?.norm(vSel) else null\n    val soundActive = soundOn && g.phase == LivePhase.Running\n    LaunchedEffect(soundActive, tNorm) {\n        if (soundActive && tNorm != null) {\n            tone.start()\n            tone.freq = PitchTone.freqFor(tNorm)\n        } else {\n            tone.freq = 0f\n        }\n    }\n    DisposableEffect(Unit) { onDispose { tone.freq = 0f } }\n\n    // ---- الميل (MPU6050): الصيغة المستقبلة S1,S2,Roll,Pitch ----\n    val connected = btUi.connection is BtState.Connected\n    val roll: Double? = btUi.lastReading?.values?.getOrNull(2)?.takeIf { it.isFinite() }\n    val pitch: Double? = btUi.lastReading?.values?.getOrNull(3)?.takeIf { it.isFinite() }\n    // أكبر انحراف بين الزاويتين؛ null = لا توجد بيانات ميل\n    val tiltDeg: Double? = if (connected && roll != null && pitch != null) maxOf(abs(roll), abs(pitch)) else null\n    val tilted = tiltDeg != null && tiltDeg >= TILT_LIMIT_DEG\n    // تنبيه صوتي قصير يتكرر طالما الميلان مستمر وأثناء التسجيل فقط\n    val tiltBeepActive = tiltAlertOn && tilted && g.phase == LivePhase.Running\n    LaunchedEffect(tiltBeepActive) {\n        while (tiltBeepActive) {\n            beeper.beep()\n            delay(TILT_BEEP_GAP_MS)\n        }\n    }\n\n    val connColor = styleOf(btUi.connection).color\n    val statusText = when (g.phase) {\n        LivePhase.Idle -> stringResource(R.string.live_idle_status, g.total, g.rows, g.cols)\n        LivePhase.Running -> stringResource(R.string.live_running_status, g.filled, g.total, fmtTime(g.elapsedSec))\n        LivePhase.Paused -> stringResource(R.string.live_paused_status, g.filled, g.total)\n        LivePhase.Finished -> stringResource(R.string.live_finished_status, g.total, fmtTime(g.elapsedSec))\n    }\n\n    Column(\n        modifier = modifier\n            .fillMaxSize()\n            .padding(horizontal = 12.dp, vertical = 8.dp),\n        verticalArrangement = Arrangement.spacedBy(8.dp)\n    ) {\n        // ---- الشريط العلوي: الحالة + زر الإعدادات ----\n        Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {\n            Box(Modifier.size(10.dp).clip(CircleShape).background(connColor))\n            Spacer(Modifier.width(8.dp))\n            Text(\n                statusText,\n                style = MaterialTheme.typography.bodyMedium,\n                fontWeight = FontWeight.SemiBold,\n                modifier = Modifier.weight(1f)\n            )\n            Spacer(Modifier.width(8.dp))\n            FilledTonalButton(onClick = { showSettings = true }) { Text("⚙️ الإعدادات") }\n        }\n        if (g.phase != LivePhase.Idle) {\n            LinearProgressIndicator(\n                progress = { if (g.total > 0) g.filled / g.total.toFloat() else 0f },\n                modifier = Modifier.fillMaxWidth()\n            )\n        }\n        if (g.noSignal && g.phase == LivePhase.Running) {\n            Text(\n                "لا تصل بيانات من الجهاز — تحقق من الاتصال (الإعدادات).",\n                style = MaterialTheme.typography.bodySmall,\n                color = MaterialTheme.colorScheme.error\n            )\n        }\n\n        // ---- مراقبة الاستقامة (أخضر = ثابت، أحمر = ميلان/اهتزاز) ----\n        if (connected) {\n            TiltStatusCard(\n                roll = roll, pitch = pitch, tiltDeg = tiltDeg,\n                recording = g.phase == LivePhase.Running\n            )\n        }\n\n        // ---- S1 / S2 / الفرق: القيمة المسجّلة + لونها (اضغط لاختيار ما تعرضه المربعات) ----\n        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(8.dp)) {\n            SensorTile("S1", v1, sc1?.let { s -> v1?.let { s.color(it) } }, caption,\n                source == FieldSource.S1, { source = FieldSource.S1 }, Modifier.weight(1f))\n            SensorTile("S2", v2, sc2?.let { s -> v2?.let { s.color(it) } }, caption,\n                source == FieldSource.S2, { source = FieldSource.S2 }, Modifier.weight(1f))\n            SensorTile("S1−S2", vd, scD?.let { s -> vd?.let { s.color(it) } }, caption,\n                source == FieldSource.Gradient, { source = FieldSource.Gradient }, Modifier.weight(1f))\n        }\n        scSel?.let { ColorBar(it) }\n\n        // ---- المربعات: كل المساحة المتبقية ----\n        Box(Modifier.weight(1f).fillMaxWidth()) {\n            SquaresGrid(\n                rows = g.rows, cols = g.cols, values = gridVals, scale = scSel,\n                nextIdx = if (g.phase == LivePhase.Running || g.phase == LivePhase.Paused) g.filled else -1,\n                zigzag = g.zigzag, selected = selected, onSelect = { selected = it },\n                modifier = Modifier.fillMaxSize()\n            )\n        }\n\n        selected?.let { (r, c) ->\n            val i = r * g.cols + c\n            val a = g.s1.getOrNull(i) ?: Float.NaN\n            val b = g.s2.getOrNull(i) ?: Float.NaN\n            Text(\n                stringResource(R.string.grid_line_square, r + 1, c + 1) +\n                        if (a.isFinite()) stringResource(R.string.live_cell_detail, fmtV(a), fmtV(b), fmtV(a - b)) else "لم يُسجَّل",\n                style = MaterialTheme.typography.bodySmall,\n                fontFamily = FontFamily.Monospace\n            )\n        }\n\n        // ---- أزرار التحكم ----\n        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(8.dp)) {\n            Button(onClick = gridVm::toggle, modifier = Modifier.weight(2f)) {\n                Text(\n                    when (g.phase) {\n                        LivePhase.Idle -> "▶ ابدأ البحث"\n                        LivePhase.Running -> "⏸ إيقاف مؤقت"\n                        LivePhase.Paused -> "▶ متابعة"\n                        LivePhase.Finished -> "▶ بحث جديد"\n                    }\n                )\n            }\n            OutlinedButton(\n                onClick = gridVm::reset,\n                enabled = g.phase != LivePhase.Idle,\n                modifier = Modifier.weight(1f)\n            ) { Text("إعادة") }\n        }\n    }\n}\n\n// ============================================================== مكوّنات الشاشة الرئيسية\n\n@Composable\nprivate fun SensorTile(\n    label: String, value: Float?, color: Color?, caption: String,\n    selected: Boolean, onClick: () -> Unit, modifier: Modifier = Modifier\n) {\n    Card(\n        modifier = modifier.clickable(onClick = onClick),\n        border = if (selected) BorderStroke(2.dp, MaterialTheme.colorScheme.primary) else null\n    ) {\n        Column(Modifier.padding(horizontal = 10.dp, vertical = 8.dp), verticalArrangement = Arrangement.spacedBy(2.dp)) {\n            Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {\n                Text(label, style = MaterialTheme.typography.labelLarge, fontWeight = FontWeight.Bold, modifier = Modifier.weight(1f))\n                Box(\n                    Modifier\n                        .size(18.dp)\n                        .clip(RoundedCornerShape(4.dp))\n                        .background(color ?: MaterialTheme.colorScheme.surfaceVariant)\n                )\n            }\n            Text(\n                if (value != null && value.isFinite()) fmtV(value) else "—",\n                fontSize = 20.sp,\n                fontFamily = FontFamily.Monospace,\n                fontWeight = FontWeight.Bold,\n                maxLines = 1\n            )\n            Text(caption, fontSize = 10.sp, color = MaterialTheme.colorScheme.onSurfaceVariant)\n        }\n    }\n}\n\n/** شبكة مربعات حقيقية (كل خلية مربعة) تملأ المساحة المتاحة وتتوسّط فيها */\n@Composable\nprivate fun SquaresGrid(\n    rows: Int, cols: Int, values: FloatArray, scale: ColorScale?,\n    nextIdx: Int, zigzag: Boolean,\n    selected: Pair<Int, Int>?, onSelect: (Pair<Int, Int>) -> Unit,\n    modifier: Modifier = Modifier\n) {\n    Canvas(\n        modifier.pointerInput(rows, cols) {\n            detectTapGestures { p ->\n                val cell = minOf(size.width / cols.toFloat(), size.height / rows.toFloat())\n                val ox = (size.width - cell * cols) / 2f\n                val oy = (size.height - cell * rows) / 2f\n                val fx = (p.x - ox) / cell\n                val fy = (p.y - oy) / cell\n                if (fx >= 0f && fy >= 0f) {\n                    val c = fx.toInt()\n                    val r = fy.toInt()\n                    if (c < cols && r < rows) onSelect(r to c)\n                }\n            }\n        }\n    ) {\n        val cell = minOf(size.width / cols, size.height / rows)\n        val ox = (size.width - cell * cols) / 2f\n        val oy = (size.height - cell * rows) / 2f\n        val gap = if (cell > 8f) 1.5f else 0f\n\n        for (r in 0 until rows) for (c in 0 until cols) {\n            val v = values.getOrNull(r * cols + c) ?: Float.NaN\n            val color = if (scale != null && v.isFinite()) scale.color(v) else EmptyCell\n            drawRect(\n                color,\n                Offset(ox + c * cell + gap / 2f, oy + r * cell + gap / 2f),\n                Size(cell - gap, cell - gap)\n            )\n        }\n\n        // المربع التالي للتسجيل\n        if (nextIdx in 0 until rows * cols) {\n            val (r, c) = cellOf(nextIdx, cols, zigzag)\n            drawRect(Color.Black, Offset(ox + c * cell, oy + r * cell), Size(cell, cell), style = Stroke(5f))\n            drawRect(Color.White, Offset(ox + c * cell, oy + r * cell), Size(cell, cell), style = Stroke(2.5f))\n        }\n        // المربع المحدد\n        selected?.let { (r, c) ->\n            drawRect(Color.Black, Offset(ox + c * cell, oy + r * cell), Size(cell, cell), style = Stroke(4f))\n            drawRect(Color(0xFFFFEB3B), Offset(ox + c * cell, oy + r * cell), Size(cell, cell), style = Stroke(2f))\n        }\n    }\n}\n\n// ================================================================ صفحة الإعدادات\n\n/** صفحة إعدادات بملء الشاشة؛ لا تحتفظ بحالة خاصة (كل شيء يأتي من الشاشة الرئيسية / الـ ViewModel). */\n@OptIn(ExperimentalLayoutApi::class)\n@Composable\nprivate fun LiveSettingsPage(\n    g: LiveGridState,\n    gridVm: LiveGridViewModel,\n    btVm: BluetoothControlViewModel,\n    btUi: BluetoothUiState,\n    palette: Palette,\n    onPalette: (Palette) -> Unit,\n    scaleMode: ScaleMode,\n    onScaleMode: (ScaleMode) -> Unit,\n    soundOn: Boolean,\n    onSoundOn: (Boolean) -> Unit,\n    tiltAlertOn: Boolean,\n    onTiltAlertOn: (Boolean) -> Unit,\n    onBack: () -> Unit,\n    modifier: Modifier = Modifier\n) {\n    val locked = g.phase != LivePhase.Idle\n\n    Column(modifier.fillMaxSize()) {\n        Surface(tonalElevation = 3.dp, modifier = Modifier.fillMaxWidth()) {\n            Row(\n                Modifier.fillMaxWidth().padding(horizontal = 8.dp, vertical = 6.dp),\n                verticalAlignment = Alignment.CenterVertically\n            ) {\n                TextButton(onClick = onBack) { Text("← رجوع للمسح") }\n                Spacer(Modifier.weight(1f))\n                Text(\n                    "إعدادات البحث الحي",\n                    style = MaterialTheme.typography.titleMedium,\n                    fontWeight = FontWeight.Bold,\n                    modifier = Modifier.padding(end = 8.dp)\n                )\n            }\n        }\n\n        Column(\n            Modifier.weight(1f).verticalScroll(rememberScrollState()).padding(16.dp),\n            verticalArrangement = Arrangement.spacedBy(12.dp)\n        ) {\n            // ===== 1) أبعاد الصفحة =====\n            Card(Modifier.fillMaxWidth()) {\n                Column(Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {\n                    Text("أبعاد الصفحة", style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.SemiBold)\n                    if (locked) {\n                        Text(\n                            "البحث بدأ — اضغط «إعادة» في الشاشة الرئيسية لتعديل الأبعاد.",\n                            style = MaterialTheme.typography.bodySmall,\n                            color = MaterialTheme.colorScheme.error\n                        )\n                    }\n                    Text(stringResource(R.string.grid_lines_count, g.rows), style = MaterialTheme.typography.bodyMedium)\n                    Slider(\n                        value = g.rows.toFloat(),\n                        onValueChange = { gridVm.setRows(it.roundToInt()) },\n                        valueRange = 1f..60f, steps = 58, enabled = !locked\n                    )\n                    Text(stringResource(R.string.grid_points_per_line, g.cols), style = MaterialTheme.typography.bodyMedium)\n                    Slider(\n                        value = g.cols.toFloat(),\n                        onValueChange = { gridVm.setCols(it.roundToInt()) },\n                        valueRange = 1f..60f, steps = 58, enabled = !locked\n                    )\n                    HorizontalDivider()\n                    SettingRow("إجمالي المربعات", stringResource(R.string.live_grid_total, g.total))\n                    SettingRow("المدة التقريبية", fmtTime(g.total * g.intervalSec))\n                }\n            }\n\n            // ===== 2) التسجيل =====\n            Card(Modifier.fillMaxWidth()) {\n                Column(Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {\n                    Text("التسجيل", style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.SemiBold)\n                    Text("مربع جديد كل:", style = MaterialTheme.typography.labelLarge)\n                    FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {\n                        listOf(1, 2, 3, 5, 10).forEach { s ->\n                            FilterChip(\n                                selected = g.intervalSec == s,\n                                onClick = { gridVm.setInterval(s) },\n                                enabled = !locked,\n                                label = { Text(stringResource(R.string.live_rate, s)) }\n                            )\n                        }\n                    }\n                    Text("اتجاه الخطوط", style = MaterialTheme.typography.labelLarge)\n                    FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {\n                        FilterChip(selected = g.zigzag, onClick = { gridVm.setZigzag(true) }, enabled = !locked,\n                            label = { Text("متعرّج (ذهاب وإياب)") })\n                        FilterChip(selected = !g.zigzag, onClick = { gridVm.setZigzag(false) }, enabled = !locked,\n                            label = { Text("من اليسار دائماً") })\n                    }\n                    Hint(\n                        "زر Scan في الجهاز: عند الضغط يرسل الـ ESP32 السطر SCAN فيبدأ البحث، " +\n                                "وضغطة ثانية تُوقفه مؤقتاً، وثالثة تتابع من نفس المربع. نفس الشيء يفعله زر الصفحة."\n                    )\n                }\n            }\n\n            // ===== 3) الاتصال بالبلوتوث =====\n            Text("الاتصال بالجهاز", style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.SemiBold)\n            ConnectionStatusCard(btUi.connection)\n            BluetoothDevicesPanel(btVm, btUi)\n\n            // ===== 4) الألوان =====\n            Card(Modifier.fillMaxWidth()) {\n                Column(Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {\n                    Text("الألوان", style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.SemiBold)\n                    Text("لوحة الألوان", style = MaterialTheme.typography.labelLarge)\n                    FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {\n                        Palette.values().forEach { p ->\n                            FilterChip(selected = palette == p, onClick = { onPalette(p) }, label = { Text(p.label) })\n                        }\n                    }\n                    androidx.compose.foundation.Canvas(\n                        Modifier.fillMaxWidth().height(10.dp).clip(RoundedCornerShape(5.dp))\n                    ) { drawRect(Brush.horizontalGradient(palette.stops)) }\n                    Text("نطاق الألوان", style = MaterialTheme.typography.labelLarge)\n                    FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {\n                        listOf(ScaleMode.Auto, ScaleMode.MinMax, ScaleMode.Symmetric).forEach { m ->\n                            FilterChip(selected = scaleMode == m, onClick = { onScaleMode(m) }, label = { Text(m.label) })\n                        }\n                    }\n                    HorizontalDivider()\n                    Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {\n                        Text("🔊 صوت يتبع تدرج الألوان", style = MaterialTheme.typography.labelLarge, modifier = Modifier.weight(1f))\n                        Switch(checked = soundOn, onCheckedChange = onSoundOn)\n                    }\n                    Hint("حدة النغمة تتبع لون القيمة المسجّلة (المصدر المختار في الشاشة الرئيسية): غليظة عند أول التدرج وحادة عند آخره. تعمل أثناء التسجيل فقط.")\n                }\n            }\n\n            // ===== 4-ب) مراقبة الاستقامة (الجيروسكوب) =====\n            Card(Modifier.fillMaxWidth()) {\n                Column(Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {\n                    Text("مراقبة الاستقامة (MPU6050)", style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.SemiBold)\n                    Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {\n                        Text("🔔 تنبيه صوتي عند الميلان", style = MaterialTheme.typography.labelLarge, modifier = Modifier.weight(1f))\n                        Switch(checked = tiltAlertOn, onCheckedChange = onTiltAlertOn)\n                    }\n                    Hint(\n                        "يرسل الجهاز السطر بالصيغة: S1,S2,Roll,Pitch (الزوايا بالدرجات). " +\n                                stringResource(R.string.live_tilt_explanation, TILT_LIMIT_DEG.toInt())\n                    )\n                }\n            }\n\n            // ===== 5) الإشارة الحيّة (للتأكد من الحساسات) =====\n            Text("الإشارة الحيّة", style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.SemiBold)\n            LiveSensorsCard(btUi)\n            DiffSignal3DCard(btUi.recent)\n\n            Spacer(Modifier.height(16.dp))\n        }\n    }\n}\n\n@Composable\nprivate fun SettingRow(label: String, value: String) {\n    Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {\n        Text(label, style = MaterialTheme.typography.bodyMedium, color = MaterialTheme.colorScheme.onSurfaceVariant)\n        Text(value, style = MaterialTheme.typography.bodyMedium, fontFamily = FontFamily.Monospace, fontWeight = FontWeight.Medium)\n    }\n}\n\n// ================================================================ بطاقة مراقبة الاستقامة\n\nprivate val TiltOkColor = Color(0xFF2E7D32)\nprivate val TiltBadColor = Color(0xFFC62828)\n\nprivate fun fmtDeg(v: Double?): String =\n    if (v != null && v.isFinite()) String.format(Locale.US, "%.1f°", v) else "—"\n\n/**\n * بطاقة مراقبة الاستقامة:\n *  - tiltDeg == null → لا توجد بيانات ميل (رمادي).\n *  - tiltDeg < حد الميل → أخضر: ثبات واستقامة.\n *  - tiltDeg ≥ حد الميل → أحمر بارز: الشذوذ المغناطيسي قد يكون وهمياً من حركة اليد.\n */\n@Composable\nprivate fun TiltStatusCard(roll: Double?, pitch: Double?, tiltDeg: Double?, recording: Boolean) {\n    val noData = tiltDeg == null\n    val bad = tiltDeg != null && tiltDeg >= TILT_LIMIT_DEG\n    val bg = when {\n        noData -> MaterialTheme.colorScheme.surfaceVariant\n        bad -> TiltBadColor\n        else -> TiltOkColor\n    }\n    val fg = if (noData) MaterialTheme.colorScheme.onSurfaceVariant else Color.White\n    val title = when {\n        noData -> "⚪ لا توجد بيانات ميل — أرسل S1,S2,Roll,Pitch"\n        bad -> "⚠ خطر ميلان / اهتزاز اليد"\n        else -> "✅ ثبات واستقامة"\n    }\n    Card(\n        modifier = Modifier.fillMaxWidth(),\n        colors = CardDefaults.cardColors(containerColor = bg, contentColor = fg)\n    ) {\n        Column(Modifier.padding(horizontal = 12.dp, vertical = 8.dp), verticalArrangement = Arrangement.spacedBy(2.dp)) {\n            Text(\n                title,\n                color = fg,\n                style = if (bad) MaterialTheme.typography.titleMedium else MaterialTheme.typography.bodyMedium,\n                fontWeight = FontWeight.Bold\n            )\n            if (!noData) {\n                Text(\n                    stringResource(R.string.live_roll_pitch, fmtDeg(roll), fmtDeg(pitch), TILT_LIMIT_DEG.toInt()),\n                    color = fg,\n                    style = MaterialTheme.typography.bodySmall,\n                    fontFamily = FontFamily.Monospace\n                )\n            }\n            if (bad) {\n                Text(\n                    if (recording) "ثبّت الجهاز — القراءات الحالية قد تحمل شذوذاً مغناطيسياً وهمياً!"\n                    else "ثبّت الجهاز قبل بدء التسجيل لتفادي شذوذ مغناطيسي وهمي.",\n                    color = fg,\n                    style = MaterialTheme.typography.bodySmall\n                )\n            }\n        }\n    }\n}\n\n/** نغمة تنبيه قصيرة (نقرتان) لحالة الميلان؛ منفصلة عن نغمة الألوان المستمرة. */\nprivate class TiltBeeper {\n    private var gen: ToneGenerator? = null\n\n    fun beep() {\n        try {\n            val tg = gen ?: ToneGenerator(AudioManager.STREAM_MUSIC, 90).also { gen = it }\n            tg.startTone(ToneGenerator.TONE_PROP_BEEP2, 250)\n        } catch (_: Exception) {\n        }\n    }\n\n    fun release() {\n        try { gen?.release() } catch (_: Exception) {}\n        gen = null\n    }\n}\n\n// ================================================================ الصوت (حدة النغمة حسب اللون)\n\n/** نغمة جيبية مستمرة بتردد قابل للتغيير؛ freq = 0 تعني صمت. تعمل على خيط خلفي وتتحرك بنعومة بلا طقطقة. */\nprivate class PitchTone {\n    @Volatile var freq: Float = 0f\n    @Volatile private var running = false\n    private var thread: Thread? = null\n\n    fun start() {\n        if (running) return\n        running = true\n        thread = Thread {\n            val sr = 22050\n            val chunk = 512\n            val minBuf = AudioTrack.getMinBufferSize(sr, AudioFormat.CHANNEL_OUT_MONO, AudioFormat.ENCODING_PCM_16BIT)\n            val track = try {\n                AudioTrack.Builder()\n                    .setAudioAttributes(\n                        AudioAttributes.Builder()\n                            .setUsage(AudioAttributes.USAGE_MEDIA)\n                            .setContentType(AudioAttributes.CONTENT_TYPE_SONIFICATION)\n                            .build()\n                    )\n                    .setAudioFormat(\n                        AudioFormat.Builder()\n                            .setSampleRate(sr)\n                            .setEncoding(AudioFormat.ENCODING_PCM_16BIT)\n                            .setChannelMask(AudioFormat.CHANNEL_OUT_MONO)\n                            .build()\n                    )\n                    .setBufferSizeInBytes(maxOf(minBuf, chunk * 4))\n                    .setTransferMode(AudioTrack.MODE_STREAM)\n                    .build()\n            } catch (_: Exception) { running = false; return@Thread }\n            try {\n                track.play()\n                val buf = ShortArray(chunk)\n                var phase = 0.0\n                var curF = 300.0\n                var amp = 0.0\n                while (running) {\n                    val target = freq\n                    val ampTarget = if (target > 0f) 0.35 else 0.0\n                    for (i in 0 until chunk) {\n                        if (target > 0f) curF += (target - curF) * 0.002\n                        amp += (ampTarget - amp) * 0.01\n                        phase += 2.0 * PI * curF / sr\n                        if (phase > 2.0 * PI) phase -= 2.0 * PI\n                        buf[i] = (sin(phase) * amp * Short.MAX_VALUE).toInt().toShort()\n                    }\n                    track.write(buf, 0, chunk)\n                }\n            } catch (_: Exception) {\n            } finally {\n                try { track.stop() } catch (_: Exception) {}\n                track.release()\n            }\n        }.apply { isDaemon = true; start() }\n    }\n\n    fun release() {\n        freq = 0f\n        running = false\n        thread = null\n    }\n\n    companion object {\n        /** t ∈ [0,1] (موضع اللون في التدرج) ← 200Hz…1600Hz (3 أوكتافات، تدرج لوغاريتمي ليبدو منتظماً للأذن) */\n        fun freqFor(t: Float): Float = 200f * 2f.pow(t.coerceIn(0f, 1f) * 3f)\n    }\n}\n\n// ================================================================ أدوات\n\nprivate fun toRows(flat: FloatArray, rows: Int, cols: Int): List<FloatArray> =\n    List(rows) { r -> FloatArray(cols) { c -> flat.getOrElse(r * cols + c) { Float.NaN } } }\n\nprivate fun fmtV(v: Float): String = if (v.isFinite()) String.format(Locale.US, "%.1f", v) else "—"\n\nprivate fun fmtTime(sec: Int): String = String.format(Locale.US, "%d:%02d", sec / 60, sec % 60)\n\n// ================================================================ القراءات الحيّة (كما كانت)\n\n@Composable\nprivate fun LiveSensorsCard(ui: BluetoothUiState) {\n    val timeFmt = remember { SimpleDateFormat("HH:mm:ss.SSS", Locale.US) }\n    val last = ui.lastReading\n\n    val s1Series = remember(ui.recent) {\n        ui.recent.mapNotNull { it.values.getOrNull(0)?.toFloat() }\n    }\n    val s2Series = remember(ui.recent) {\n        ui.recent.mapNotNull { it.values.getOrNull(1)?.toFloat() }\n    }\n    val diffSeries = remember(ui.recent) {\n        ui.recent.mapNotNull { r ->\n            val a = r.values.getOrNull(0)\n            val b = r.values.getOrNull(1)\n            if (a != null && b != null) (a - b).toFloat() else null\n        }\n    }\n\n    Card(Modifier.fillMaxWidth()) {\n        Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {\n            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {\n                Text("القراءات الحيّة", style = MaterialTheme.typography.titleMedium)\n                Text(\n                    stringResource(R.string.live_samples_rate, ui.samplesPerSecond, ui.totalSamples.toInt()),\n                    style = MaterialTheme.typography.labelMedium\n                )\n            }\n\n            if (last == null) {\n                Hint("لا توجد بيانات بعد… اتصل بالجهاز من الأسفل وتأكد أن الـ ESP32 يرسل أسطراً مثل: 1234,1198 أو 1234,1198,Roll,Pitch")\n                return@Column\n            }\n\n            val s1 = last.values.getOrNull(0)\n            val s2 = last.values.getOrNull(1)\n\n            SensorRow("الحساس 1", s1, Sensor1Color)\n            SensorRow("الحساس 2", s2, Sensor2Color)\n            if (s1 != null && s2 != null) {\n                HorizontalDivider()\n                SensorRow("الفرق  S1 − S2", s1 - s2, DiffColor)\n            } else if (s2 == null) {\n                Hint("الجهاز يرسل قناة واحدة فقط؛ الحساس 2 والفرق غير متاحين.")\n            }\n\n            Hint("الفولت يفترض قيماً خاماً من ADS1115 بمدى ±4.096V.")\n\n            // الحساسان على مقياس واحد ليظهر الفرق بينهما بصرياً\n            Text("الحساس 1 (أزرق) والحساس 2 (أحمر)", style = MaterialTheme.typography.labelMedium)\n            Sparkline(\n                series = listOf(s1Series, s2Series),\n                colors = listOf(Sensor1Color, Sensor2Color),\n                modifier = Modifier\n                    .fillMaxWidth()\n                    .height(90.dp)\n                    .background(MaterialTheme.colorScheme.surfaceVariant.copy(alpha = 0.4f)),\n                sharedScale = true\n            )\n\n            if (diffSeries.size >= 2) {\n                Text("الفرق S1 − S2", style = MaterialTheme.typography.labelMedium)\n                Sparkline(\n                    series = listOf(diffSeries),\n                    colors = listOf(DiffColor),\n                    modifier = Modifier\n                        .fillMaxWidth()\n                        .height(70.dp)\n                        .background(MaterialTheme.colorScheme.surfaceVariant.copy(alpha = 0.4f))\n                )\n                val peak = diffSeries.maxOfOrNull { abs(it) } ?: 0f\n                Text(\n                    stringResource(R.string.live_peak_difference, diffSeries.size, peak),\n                    style = MaterialTheme.typography.bodySmall\n                )\n            }\n\n            HorizontalDivider()\n\n            // سجل آخر العينات (الأحدث أولاً)\n            ui.recent.takeLast(6).asReversed().forEach { r ->\n                Text(\n                    timeFmt.format(r.timestampMs) + "  " +\n                            r.values.take(2).joinToString(",  ") { String.format(Locale.US, "%.1f", it) },\n                    fontFamily = FontFamily.Monospace,\n                    style = MaterialTheme.typography.bodySmall\n                )\n            }\n        }\n    }\n}\n\n@Composable\nprivate fun SensorRow(label: String, value: Double?, color: Color) {\n    Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {\n        Box(Modifier.size(12.dp).clip(CircleShape).background(color))\n        Spacer(Modifier.size(8.dp))\n        Column(Modifier.weight(1f)) {\n            Text(label, style = MaterialTheme.typography.bodyMedium, fontWeight = FontWeight.Bold)\n            Text(\n                if (value == null) "—"\n                else String.format(Locale.US, "≈ %.4f V", BluetoothService.adsRawToVolts(value)),\n                style = MaterialTheme.typography.bodySmall,\n                fontFamily = FontFamily.Monospace\n            )\n        }\n        Text(\n            if (value == null) "—" else String.format(Locale.US, "%.1f", value),\n            fontSize = 28.sp,\n            fontFamily = FontFamily.Monospace,\n            fontWeight = FontWeight.Bold\n        )\n    }\n}\n', 'app/src/main/java/io/mycompany/gradiometer/bluetooth/LiveGridViewModel.kt': 'package io.mycompany.gradiometer.bluetooth\n\nimport android.os.SystemClock\nimport androidx.lifecycle.ViewModel\nimport androidx.lifecycle.viewModelScope\nimport kotlinx.coroutines.Job\nimport kotlinx.coroutines.delay\nimport kotlinx.coroutines.flow.Flow\nimport kotlinx.coroutines.flow.MutableStateFlow\nimport kotlinx.coroutines.flow.StateFlow\nimport kotlinx.coroutines.flow.asStateFlow\nimport kotlinx.coroutines.flow.update\nimport kotlinx.coroutines.launch\n\nenum class LivePhase { Idle, Running, Paused, Finished }\n\n/**\n * حالة شاشة البحث الحي (شبكة مربعات).\n * s1 / s2 مصفوفتان مسطّحتان بحجم rows*cols (NaN = مربع لم يُسجَّل بعد).\n * كل مربع = متوسط قراءات الحساس خلال فترة التسجيل (ثانية افتراضياً).\n */\ndata class LiveGridState(\n    val rows: Int = 10,                 // عدد الخطوط\n    val cols: Int = 10,                 // حجم الصفحة = عدد المربعات في كل خط\n    val zigzag: Boolean = true,         // الخطوط الفردية تُملأ بالاتجاه المعاكس\n    val intervalSec: Int = 1,           // فترة التسجيل بالثواني\n    val phase: LivePhase = LivePhase.Idle,\n    val s1: FloatArray = FloatArray(100) { Float.NaN },\n    val s2: FloatArray = FloatArray(100) { Float.NaN },\n    val filled: Int = 0,                // عدد المربعات المسجّلة\n    val lastS1: Float = Float.NaN,      // آخر قيمة سُجّلت (S1)\n    val lastS2: Float = Float.NaN,      // آخر قيمة سُجّلت (S2)\n    val elapsedSec: Int = 0,\n    val noSignal: Boolean = false       // لم تصل عينات خلال آخر فترة\n) {\n    val total: Int get() = rows * cols\n}\n\n/** موضع المربع رقم [idx] (صف، عمود) مع مراعاة الاتجاه المتعرّج */\ninternal fun cellOf(idx: Int, rows: Int, cols: Int, zigzag: Boolean): Pair<Int, Int> {\n    // البحث عمودي: العمود الأول من الأسفل للأعلى، الثاني من الأعلى للأسفل، وهكذا (الصف 0 = أسفل الشاشة)\n    val c = idx / rows\n    val k = idx % rows\n    return (if (zigzag && c % 2 == 1) rows - 1 - k else k) to c\n}\n\n/**\n * يسجّل مربعاً واحداً كل [LiveGridState.intervalSec] ثانية (متوسط عينات تلك الفترة).\n * يستمر في الخلفية عند تبديل التبويب. الإيقاف المؤقت يحفظ المربعات والمتابعة تكمل من المربع التالي.\n * زر Scan في الجهاز: يرسل الـ ESP32 السطر SCAN فيبدّل الحالة (بدء ← إيقاف مؤقت ← متابعة).\n */\nclass LiveGridViewModel : ViewModel() {\n\n    private val _ui = MutableStateFlow(LiveGridState())\n    val ui: StateFlow<LiveGridState> = _ui.asStateFlow()\n\n    private var boundReadings: Any? = null\n    private var readingsJob: Job? = null\n    private var eventsJob: Job? = null\n    private var tickJob: Job? = null\n    private var lastButtonMs = 0L\n\n    // مجاميع الفترة الحالية (تُعدَّل على الخيط الرئيسي فقط)\n    private var sum1 = 0.0\n    private var sum2 = 0.0\n    private var n1 = 0\n    private var n2 = 0\n\n    fun bind(readings: Flow<GradiometerReading>, events: Flow<String>) {\n        if (boundReadings === readings) return\n        boundReadings = readings\n        readingsJob?.cancel(); eventsJob?.cancel()\n        readingsJob = viewModelScope.launch { readings.collect(::onReading) }\n        eventsJob = viewModelScope.launch { events.collect { onDeviceButton() } }\n    }\n\n    private fun onReading(r: GradiometerReading) {\n        if (_ui.value.phase != LivePhase.Running || r.values.isEmpty()) return\n        sum1 += r.values[0]; n1++\n        if (r.values.size > 1) { sum2 += r.values[1]; n2++ }\n    }\n\n    // ------------------------------------------------------------ الإعدادات (قبل البدء فقط)\n\n    fun setRows(v: Int) = reshape(rows = v.coerceIn(1, 60))\n    fun setCols(v: Int) = reshape(cols = v.coerceIn(1, 60))\n    fun setZigzag(v: Boolean) = editIdle { copy(zigzag = v) }\n    fun setInterval(sec: Int) = editIdle { copy(intervalSec = sec.coerceIn(1, 30)) }\n\n    private fun editIdle(block: LiveGridState.() -> LiveGridState) {\n        if (_ui.value.phase == LivePhase.Idle) _ui.update { it.block() }\n    }\n\n    private fun reshape(rows: Int = _ui.value.rows, cols: Int = _ui.value.cols) = editIdle {\n        copy(rows = rows, cols = cols, s1 = empty(rows * cols), s2 = empty(rows * cols))\n    }\n\n    private fun empty(n: Int) = FloatArray(n) { Float.NaN }\n\n    // ------------------------------------------------------------ التحكم\n\n    /** بدء بحث جديد (يمسح الشبكة) */\n    fun start() {\n        val s = _ui.value\n        if (s.phase != LivePhase.Idle && s.phase != LivePhase.Finished) return\n        _ui.update {\n            it.copy(\n                phase = LivePhase.Running, s1 = empty(it.total), s2 = empty(it.total), filled = 0,\n                lastS1 = Float.NaN, lastS2 = Float.NaN, elapsedSec = 0, noSignal = false\n            )\n        }\n        startTicker()\n    }\n\n    fun pause() {\n        if (_ui.value.phase != LivePhase.Running) return\n        tickJob?.cancel()\n        _ui.update { it.copy(phase = LivePhase.Paused) }\n    }\n\n    fun resume() {\n        if (_ui.value.phase != LivePhase.Paused) return\n        _ui.update { it.copy(phase = LivePhase.Running, noSignal = false) }\n        startTicker()\n    }\n\n    fun reset() {\n        tickJob?.cancel()\n        _ui.update {\n            it.copy(\n                phase = LivePhase.Idle, s1 = empty(it.total), s2 = empty(it.total), filled = 0,\n                lastS1 = Float.NaN, lastS2 = Float.NaN, elapsedSec = 0, noSignal = false\n            )\n        }\n    }\n\n    /** زر واحد يبدّل: بدء / إيقاف مؤقت / متابعة (يُستخدم لزر الصفحة وزر الجهاز) */\n    fun toggle() {\n        when (_ui.value.phase) {\n            LivePhase.Idle, LivePhase.Finished -> start()\n            LivePhase.Running -> pause()\n            LivePhase.Paused -> resume()\n        }\n    }\n\n    private fun onDeviceButton() {\n        val now = SystemClock.elapsedRealtime()\n        if (now - lastButtonMs < 600) return // تجاهل الارتداد الميكانيكي للزر\n        lastButtonMs = now\n        toggle()\n    }\n\n    // ------------------------------------------------------------ التسجيل الدوري\n\n    private fun startTicker() {\n        tickJob?.cancel()\n        sum1 = 0.0; sum2 = 0.0; n1 = 0; n2 = 0\n        tickJob = viewModelScope.launch {\n            while (true) {\n                delay(_ui.value.intervalSec * 1000L)\n                if (commit()) break\n            }\n        }\n    }\n\n    /** يثبّت متوسط الفترة في المربع التالي. يرجع true عند اكتمال الشبكة. */\n    private fun commit(): Boolean {\n        val s = _ui.value\n        if (s.phase != LivePhase.Running) return true\n        if (n1 == 0) { // لا بيانات: لا نملأ مربعاً فارغاً\n            _ui.update { it.copy(noSignal = true, elapsedSec = it.elapsedSec + it.intervalSec) }\n            return false\n        }\n        val v1 = (sum1 / n1 * VALUE_SCALE).toFloat()\n        val v2 = if (n2 > 0) (sum2 / n2 * VALUE_SCALE).toFloat() else Float.NaN\n        sum1 = 0.0; sum2 = 0.0; n1 = 0; n2 = 0\n\n        val (r, c) = cellOf(s.filled, s.rows, s.cols, s.zigzag)\n        val a1 = s.s1.copyOf().also { it[r * s.cols + c] = v1 }\n        val a2 = s.s2.copyOf().also { it[r * s.cols + c] = v2 }\n        val filled = s.filled + 1\n        val done = filled >= s.total\n        _ui.update {\n            it.copy(\n                s1 = a1, s2 = a2, filled = filled, lastS1 = v1, lastS2 = v2,\n                elapsedSec = it.elapsedSec + it.intervalSec, noSignal = false,\n                phase = if (done) LivePhase.Finished else LivePhase.Running\n            )\n        }\n        return done\n    }\n}\n', 'app/src/main/java/io/mycompany/gradiometer/bluetooth/GridScanViewModel.kt': 'package io.mycompany.gradiometer.bluetooth\n\nimport android.os.SystemClock\nimport android.app.Application\nimport androidx.lifecycle.AndroidViewModel\nimport io.mycompany.gradiometer.R\nimport androidx.lifecycle.viewModelScope\nimport kotlinx.coroutines.Job\nimport kotlinx.coroutines.flow.Flow\nimport kotlinx.coroutines.flow.MutableStateFlow\nimport kotlinx.coroutines.flow.StateFlow\nimport kotlinx.coroutines.flow.asStateFlow\nimport kotlinx.coroutines.flow.update\nimport kotlinx.coroutines.launch\nimport kotlin.math.abs\nimport kotlin.math.max\nimport kotlin.math.sqrt\n\n/** عدّل هذين الثابتين بعد معايرة الحساس (مثلاً لتحويل القيم الخام إلى nT) */\nconst val VALUE_SCALE = 1f\nconst val UNIT_LABEL = "raw"\n\n// ============================================================== النماذج\n\ndata class GridConfig(\n    val lines: Int = 10,            // عدد الخطوط (صفوف)\n    val pointsPerLine: Int = 20,    // عدد النقاط على كل خط (أعمدة)\n    val lineLengthM: Float = 10f,   // طول الخط بالمتر\n    val lineSpacingM: Float = 1f,   // المسافة بين الخطوط بالمتر\n    val zigzag: Boolean = true      // الخطوط الفردية تُمسح بالاتجاه المعاكس\n)\n\nenum class ScanPhase { Idle, ReadyForLine, Recording, Finished }\n\ndata class GridScanUiState(\n    val config: GridConfig = GridConfig(),\n    val phase: ScanPhase = ScanPhase.Idle,\n    val currentLine: Int = 0,\n    val completedLines: Int = 0,\n    val lineSamples: Int = 0,\n    /** مصفوفة الحساس الأول [الخط][النقطة] (NaN = لم تُقَس بعد) */\n    val s1: List<FloatArray> = emptyList(),\n    /** مصفوفة الحساس الثاني */\n    val s2: List<FloatArray> = emptyList(),\n    val message: String? = null\n)\n\n// ============================================================== ViewModel\n\nclass GridScanViewModel(application: Application) : AndroidViewModel(application) {\n\n    private val appContext = application.applicationContext\n\n    private val _ui = MutableStateFlow(GridScanUiState())\n    val ui: StateFlow<GridScanUiState> = _ui.asStateFlow()\n\n    private var boundSource: Any? = null\n    private var collectJob: Job? = null\n\n    private val b1 = FloatBuf()\n    private val b2 = FloatBuf()\n    private var recording = false\n    private var lastPublish = 0L\n\n    /** يربط تدفق العينات (آمن للاستدعاء المتكرر بنفس المصدر). يستمر الجمع حتى لو غادرت الشاشة. */\n    fun bind(source: Flow<GradiometerReading>) {\n        if (boundSource === source) return\n        boundSource = source\n        collectJob?.cancel()\n        collectJob = viewModelScope.launch { source.collect(::onReading) }\n    }\n\n    private fun onReading(r: GradiometerReading) {\n        if (!recording || r.values.isEmpty()) return\n        b1.add((r.values[0] * VALUE_SCALE).toFloat())\n        b2.add(if (r.values.size > 1) (r.values[1] * VALUE_SCALE).toFloat() else Float.NaN)\n\n        // لا ننشر الحالة مع كل عينة (قد تصل مئات العينات في الثانية)\n        val now = SystemClock.elapsedRealtime()\n        if (now - lastPublish >= 150) {\n            lastPublish = now\n            _ui.update { it.copy(lineSamples = b1.n) }\n        }\n    }\n\n    // ------------------------------------------------------------ الإعدادات\n\n    fun setLines(v: Int) = editConfig { copy(lines = v.coerceIn(1, 200)) }\n    fun setPoints(v: Int) = editConfig { copy(pointsPerLine = v.coerceIn(2, 300)) }\n    fun setLineLength(v: Float) = editConfig { copy(lineLengthM = v.coerceIn(0.5f, 500f)) }\n    fun setLineSpacing(v: Float) = editConfig { copy(lineSpacingM = v.coerceIn(0.1f, 50f)) }\n    fun setZigzag(v: Boolean) = editConfig { copy(zigzag = v) }\n\n    private fun editConfig(block: GridConfig.() -> GridConfig) {\n        if (_ui.value.phase == ScanPhase.Idle) _ui.update { it.copy(config = it.config.block()) }\n    }\n\n    // ---------------------------------------------------------- دورة الجلسة\n\n    fun startSession() {\n        val c = _ui.value.config\n        recording = false\n        b1.clear(); b2.clear()\n        fun empty() = List(c.lines) { FloatArray(c.pointsPerLine) { Float.NaN } }\n        _ui.update {\n            it.copy(\n                phase = ScanPhase.ReadyForLine, currentLine = 0, completedLines = 0,\n                lineSamples = 0, s1 = empty(), s2 = empty(), message = null\n            )\n        }\n    }\n\n    fun startLine() {\n        if (_ui.value.phase != ScanPhase.ReadyForLine) return\n        b1.clear(); b2.clear()\n        recording = true\n        _ui.update { it.copy(phase = ScanPhase.Recording, lineSamples = 0, message = null) }\n    }\n\n    /** ينهي الخط: يعيد توزيع العينات المسجّلة بالتساوي على عدد النقاط ويخزّنها في صفّها */\n    fun finishLine() {\n        val s = _ui.value\n        if (s.phase != ScanPhase.Recording) return\n        recording = false\n\n        if (b1.n < MIN_SAMPLES) {\n            _ui.update {\n                it.copy(phase = ScanPhase.ReadyForLine, lineSamples = 0,\n                    message = appContext.getString(R.string.grid_samples_too_few, b1.n))\n            }\n            return\n        }\n\n        val c = s.config\n        val row1 = resample(b1.toArray(), c.pointsPerLine)\n        val row2 = resample(b2.toArray(), c.pointsPerLine)\n        if (c.zigzag && s.currentLine % 2 == 1) { // الاتجاه المعاكس -> اقلب ليتطابق مع الموضع الفعلي\n            row1.reverse(); row2.reverse()\n        }\n\n        val n1 = s.s1.toMutableList().also { it[s.currentLine] = row1 }\n        val n2 = s.s2.toMutableList().also { it[s.currentLine] = row2 }\n        val next = s.currentLine + 1\n        val done = next >= c.lines\n\n        _ui.update {\n            it.copy(\n                s1 = n1, s2 = n2,\n                completedLines = it.completedLines + 1,\n                currentLine = if (done) it.currentLine else next,\n                phase = if (done) ScanPhase.Finished else ScanPhase.ReadyForLine,\n                lineSamples = 0, message = null\n            )\n        }\n    }\n\n    fun discardLine() {\n        recording = false\n        _ui.update { it.copy(phase = ScanPhase.ReadyForLine, lineSamples = 0, message = null) }\n    }\n\n    /** إيقاف الجلسة مع الاحتفاظ بالخطوط المكتملة (الخط الجاري يُهمَل) */\n    fun stopSession() {\n        recording = false\n        _ui.update { it.copy(phase = ScanPhase.Finished, lineSamples = 0, message = null) }\n    }\n\n    /** يحمّل مسحاً محفوظاً مكان الجلسة الحالية (يُعرض كجلسة منتهية) */\n    fun loadSaved(cfg: GridConfig, s1: List<FloatArray>, s2: List<FloatArray>) {\n        recording = false\n        b1.clear(); b2.clear()\n        _ui.value = GridScanUiState(\n            config = cfg, phase = ScanPhase.Finished, currentLine = 0,\n            completedLines = s1.count { row -> row.any { it.isFinite() } },\n            lineSamples = 0, s1 = s1, s2 = s2, message = "تم تحميل مسح محفوظ"\n        )\n    }\n\n    fun resetSession() {\n        recording = false\n        b1.clear(); b2.clear()\n        _ui.update {\n            it.copy(phase = ScanPhase.Idle, currentLine = 0, completedLines = 0, lineSamples = 0,\n                s1 = emptyList(), s2 = emptyList(), message = null)\n        }\n    }\n\n    private companion object { const val MIN_SAMPLES = 3 }\n}\n\n// ===================================================== أدوات مساعدة (رياضيات)\n\nprivate class FloatBuf {\n    private var a = FloatArray(1024)\n    var n = 0; private set\n    fun add(v: Float) { if (n == a.size) a = a.copyOf(n * 2); a[n++] = v }\n    fun clear() { n = 0 }\n    fun toArray(): FloatArray = a.copyOf(n)\n}\n\n/**\n * يحوّل عدداً غير محدد من العينات إلى [n] نقطة متساوية التباعد على الخط\n * (افتراض: سرعة مشي ثابتة ومعدل عينات ثابت).\n * - عينات أكثر من النقاط: متوسط كل مجموعة. - أقل: استيفاء خطي.\n */\ninternal fun resample(src: FloatArray, n: Int): FloatArray {\n    if (n <= 0) return FloatArray(0)\n    if (n == 1) return floatArrayOf(src.firstOrNull() ?: Float.NaN)\n    if (src.isEmpty()) return FloatArray(n) { Float.NaN }\n    if (src.size == 1) return FloatArray(n) { src[0] }\n    val out = FloatArray(n)\n    if (src.size >= n) {\n        for (i in 0 until n) {\n            val a = (i.toLong() * src.size / n).toInt()\n            val b = max(a + 1, ((i + 1).toLong() * src.size / n).toInt()).coerceAtMost(src.size)\n            var sum = 0f\n            for (k in a until b) sum += src[k]\n            out[i] = sum / (b - a)\n        }\n    } else {\n        for (i in 0 until n) {\n            val pos = i * (src.size - 1).toFloat() / (n - 1)\n            val i0 = pos.toInt().coerceAtMost(src.size - 2)\n            val f = pos - i0\n            out[i] = src[i0] * (1 - f) + src[i0 + 1] * f\n        }\n    }\n    return out\n}\n\n// ============================================================== التحليل\n\nenum class FieldSource { S1, S2, Gradient }\nenum class Background { None, GlobalMean, LineMean }\n\nclass FieldAnalysis(\n    val matrix: List<FloatArray>,\n    val lo: Float, val hi: Float,            // مدى الألوان\n    val min: Float, val max: Float, val mean: Float, val std: Float,\n    val peakRow: Int, val peakCol: Int, val peakValue: Float,\n    val centroidRow: Float, val centroidCol: Float,\n    val ref: Float                            // مرجع الخلفية (0 بعد الطرح، وإلا المتوسط)\n)\n\nprivate fun finiteMean(rows: List<FloatArray>): Float {\n    var s = 0.0; var n = 0\n    for (r in rows) for (v in r) if (v.isFinite()) { s += v; n++ }\n    return if (n == 0) Float.NaN else (s / n).toFloat()\n}\n\n/**\n * يبني المصفوفة المعروضة (حساس 1 / حساس 2 / الفرق S1−S2)، يطرح الخلفية اختيارياً،\n * ثم يحسب الإحصاءات وذروة الشذوذ ومركز الهدف المقدّر (متوسط موزون للخلايا > 50% من الذروة).\n */\nfun analyze(\n    s1: List<FloatArray>, s2: List<FloatArray>,\n    source: FieldSource, bg: Background\n): FieldAnalysis? {\n    val rows = s1.size\n    if (rows == 0) return null\n    val cols = s1[0].size\n\n    val m = List(rows) { r ->\n        FloatArray(cols) { c ->\n            when (source) {\n                FieldSource.S1 -> s1[r][c]\n                FieldSource.S2 -> s2[r][c]\n                FieldSource.Gradient -> s1[r][c] - s2[r][c]\n            }\n        }\n    }\n\n    when (bg) {\n        Background.None -> Unit\n        Background.GlobalMean -> {\n            val mu = finiteMean(m)\n            if (mu.isFinite()) m.forEach { row -> for (i in row.indices) row[i] -= mu }\n        }\n        Background.LineMean -> m.forEach { row ->\n            val mu = finiteMean(listOf(row))\n            if (mu.isFinite()) for (i in row.indices) row[i] -= mu\n        }\n    }\n\n    var n = 0; var sum = 0.0\n    var mn = Float.MAX_VALUE; var mx = -Float.MAX_VALUE\n    for (row in m) for (v in row) if (v.isFinite()) {\n        n++; sum += v\n        if (v < mn) mn = v\n        if (v > mx) mx = v\n    }\n    if (n == 0) return null\n    val mean = (sum / n).toFloat()\n\n    var sq = 0.0\n    val vals = FloatArray(n)\n    var k = 0\n    for (row in m) for (v in row) if (v.isFinite()) { sq += (v - mean) * (v - mean); vals[k++] = v }\n    val std = sqrt(sq / n).toFloat()\n    vals.sort()\n    val p2 = vals[((n - 1) * 0.02f).toInt()]\n    val p98 = vals[((n - 1) * 0.98f).toInt()]\n\n    // الذروة = أكبر انحراف مطلق عن الخلفية (الصفر بعد الطرح، وإلا المتوسط)\n    val ref = if (bg == Background.None) mean else 0f\n    var pr = 0; var pc = 0; var pd = 0f\n    for (r in 0 until rows) for (c in 0 until cols) {\n        val v = m[r][c]\n        if (v.isFinite() && abs(v - ref) > abs(pd)) { pd = v - ref; pr = r; pc = c }\n    }\n\n    val thr = 0.5f * abs(pd)\n    var wSum = 0.0; var rSum = 0.0; var cSum = 0.0\n    for (r in 0 until rows) for (c in 0 until cols) {\n        val v = m[r][c]\n        if (!v.isFinite()) continue\n        val d = v - ref\n        if (d * pd > 0f && abs(d) >= thr) {\n            val w = abs(d).toDouble()\n            wSum += w; rSum += w * r; cSum += w * c\n        }\n    }\n\n    var lo = p2; var hi = p98\n    if (bg != Background.None) { // مقياس متماثل حول الصفر\n        val lim = max(abs(p2), abs(p98)); lo = -lim; hi = lim\n    }\n    if (hi - lo < 1e-6f) hi = lo + 1f\n\n    return FieldAnalysis(\n        matrix = m, lo = lo, hi = hi, min = mn, max = mx, mean = mean, std = std,\n        peakRow = pr, peakCol = pc, peakValue = m[pr][pc], ref = ref,\n        centroidRow = if (wSum > 0) (rSum / wSum).toFloat() else pr.toFloat(),\n        centroidCol = if (wSum > 0) (cSum / wSum).toFloat() else pc.toFloat()\n    )\n}\n', 'app/src/main/java/io/mycompany/gradiometer/bluetooth/HeatmapColors.kt': 'package io.mycompany.gradiometer.bluetooth\n\nimport androidx.compose.ui.graphics.Color\nimport androidx.compose.ui.graphics.lerp\nimport kotlin.math.abs\nimport kotlin.math.max\n\n/** لوحات الألوان: من القيم المنخفضة (أول لون) إلى الذروة (آخر لون) */\nenum class Palette(val label: String, val stops: List<Color>) {\n    /** أزرق (بارد) ← سماوي ← أخضر ← أصفر ← برتقالي ← أحمر (ساخن) */\n    Thermal(\n        "حراري", listOf(\n            Color(0xFF0B1E8F), Color(0xFF1F3BFF), Color(0xFF00C8FF), Color(0xFF2ECC40),\n            Color(0xFFFFE600), Color(0xFFFF7A00), Color(0xFFE5161B), Color(0xFF7A0010)\n        )\n    ),\n\n    /** أزرق ← أبيض (الصفر) ← أحمر: الأفضل للشذوذ الموجب والسالب مع النطاق «المتماثل» */\n    Diverging(\n        "ثنائي", listOf(\n            Color(0xFF08306B), Color(0xFF2171B5), Color(0xFF9ECAE1), Color(0xFFF7F7F7),\n            Color(0xFFFCA082), Color(0xFFDE2D26), Color(0xFF67000D)\n        )\n    ),\n\n    /** أسود ← بنفسجي ← برتقالي ← أصفر فاتح: يُبرز الذروات الضعيفة */\n    Magma(\n        "ماجما", listOf(\n            Color(0xFF000004), Color(0xFF3B0F70), Color(0xFF8C2981),\n            Color(0xFFDE4968), Color(0xFFFE9F6D), Color(0xFFFCFDBF)\n        )\n    )\n}\n\nenum class ScaleMode(val label: String) {\n    Auto("تلقائي (2%–98%)"),\n    MinMax("كامل المدى"),\n    Symmetric("متماثل حول الخلفية"),\n    Custom("مخصص")\n}\n\n/** نطاق ألوان نهائي: القيمة lo -> أول لون، hi -> آخر لون */\nclass ColorScale(val lo: Float, val hi: Float, val palette: Palette) {\n    fun norm(v: Float): Float = ((v - lo) / (hi - lo)).coerceIn(0f, 1f)\n    fun color(v: Float): Color = paletteColor(palette, norm(v))\n}\n\nfun paletteColor(p: Palette, t: Float): Color {\n    val s = p.stops\n    val x = t.coerceIn(0f, 1f) * (s.size - 1)\n    val i = x.toInt().coerceAtMost(s.size - 2)\n    return lerp(s[i], s[i + 1], x - i)\n}\n\n/**\n * يحدّد lo/hi حسب الوضع:\n *  Auto: النسبتان 2% و98% (تتجاهل القيم الشاذة المتطرفة) - Symmetric إذا طُرحت الخلفية.\n *  MinMax: من أصغر إلى أكبر قيمة.\n *  Symmetric: ±أكبر انحراف عن الخلفية (الصفر في منتصف اللوحة).\n *  Custom: القيمتان اللتان يحددهما المستخدم.\n */\nfun resolveScale(\n    a: FieldAnalysis, mode: ScaleMode,\n    customLo: Float, customHi: Float, palette: Palette\n): ColorScale {\n    var lo: Float\n    var hi: Float\n    when (mode) {\n        ScaleMode.Auto -> { lo = a.lo; hi = a.hi }\n        ScaleMode.MinMax -> { lo = a.min; hi = a.max }\n        ScaleMode.Symmetric -> {\n            val lim = max(abs(a.min - a.ref), abs(a.max - a.ref))\n            lo = a.ref - lim; hi = a.ref + lim\n        }\n        ScaleMode.Custom -> {\n            lo = if (customLo.isFinite()) customLo else a.lo\n            hi = if (customHi.isFinite()) customHi else a.hi\n        }\n    }\n    if (hi - lo < 1e-6f) hi = lo + 1f\n    return ColorScale(lo, hi, palette)\n}\n', 'app/src/main/java/io/mycompany/gradiometer/bluetooth/DepthEstimation.kt': 'package io.mycompany.gradiometer.bluetooth\n\nimport kotlin.math.abs\nimport kotlin.math.pow\nimport kotlin.math.sqrt\n\n/**\n * تقدير عمق الهدف من شكل منحنى الشذوذ.\n *\n * النموذج: سعة الشذوذ بدلالة المسافة الأفقية x عن الهدف\n *     A(x) = A0 · (1 + (x/z)²)^(−N/2)\n * حيث z = المسافة الرأسية بين الحساس ومركز الهدف، و N أُسّ تناقص الحقل:\n *     جسم نقطي/كروي (ثنائي قطب): N = 3 للحقل، N = 4 للتدرّج (الجراديومتر)\n *     جسم خطي/أسطواني:           N = 2 للحقل، N = 3 للتدرّج\n *\n * الطريقتان (تُطبَّقان على المقطع على الخط وعبر الخطوط عبر الذروة):\n *  1) نصف العرض: x½ = العرض عند نصف الذروة  ->  z = x½ / √(2^(2/N) − 1)\n *     (كرة/حقل: z ≈ 1.31·x½ ، تدرّج: z ≈ x½)\n *  2) الميل الأقصى: z = N·f·A0 / |dA/dx|max ،  f = (N+1)^−½ · ((N+2)/(N+1))^−(N+2)/2\n *     (مبدأ Peters / half-slope على الفص الرئيسي)\n *\n * النتيجة = متوسط التقديرات الصالحة، والمدى = أصغر/أكبر تقدير. العمق تحت السطح = z − ارتفاع الحساس.\n * تقدير تقريبي (عادة ±30%): يفترض هدفاً معزولاً وخلفية مطروحة جيداً.\n */\nenum class SourceShape(val label: String) {\n    Point("نقطي / كروي"),\n    Linear("خطي / أسطواني")\n}\n\nenum class DepthProfile { AlongLine, AcrossLines }\nenum class DepthMethod { HalfWidth, MaxSlope }\nenum class DepthWarningKind { TooSmall, Incomplete, HalfPeakNotReached, HalfWidthOneSide, PeakTooNarrow, PeakAtEdge, LargeSpread, NonPositiveDepth }\ndata class DepthWarning(val kind: DepthWarningKind, val profile: DepthProfile? = null)\nclass DepthPart(val method: DepthMethod, val profile: DepthProfile, val distanceM: Float)\n\nclass DepthEstimate(\n    val distanceM: Float,      // المسافة حساس ← مركز الهدف (z)\n    val depthM: Float,         // العمق تحت السطح = z − ارتفاع الحساس\n    val minDepthM: Float,\n    val maxDepthM: Float,\n    val exponent: Float,       // N\n    val parts: List<DepthPart>,\n    val warnings: List<DepthWarning>\n)\n\nfun estimateDepth(\n    a: FieldAnalysis, cfg: GridConfig,\n    source: FieldSource, shape: SourceShape, sensorHeightM: Float\n): DepthEstimate {\n    val rows = a.matrix.size\n    val cols = if (rows > 0) a.matrix[0].size else 0\n    val n = (if (source == FieldSource.Gradient) 4f else 3f) - (if (shape == SourceShape.Linear) 1f else 0f)\n    val parts = ArrayList<DepthPart>()\n    val warn = ArrayList<DepthWarning>()\n\n    fun failed(warning: DepthWarning) = DepthEstimate(Float.NaN, Float.NaN, Float.NaN, Float.NaN, n, parts, warn + warning)\n    if (rows == 0 || cols < 3) return failed(DepthWarning(DepthWarningKind.TooSmall))\n\n    // نجعل الذروة موجبة دائماً: d = (القيمة − الخلفية) × الإشارة\n    val sign = if (a.peakValue - a.ref >= 0f) 1f else -1f\n\n    val alongDx = cfg.lineLengthM / (cols - 1).coerceAtLeast(1)\n    val along = FloatArray(cols) { (a.matrix[a.peakRow][it] - a.ref) * sign }\n    profileEstimates(DepthProfile.AlongLine, along, a.peakCol, alongDx, n, parts, warn)\n\n    if (rows >= 5) {\n        val cross = FloatArray(rows) { (a.matrix[it][a.peakCol] - a.ref) * sign }\n        profileEstimates(DepthProfile.AcrossLines, cross, a.peakRow, cfg.lineSpacingM, n, parts, warn)\n    }\n\n    if (a.peakCol == 0 || a.peakCol == cols - 1 || a.peakRow == 0 || a.peakRow == rows - 1) {\n        warn.add(DepthWarning(DepthWarningKind.PeakAtEdge))\n    }\n    if (parts.isEmpty()) return failed(DepthWarning(DepthWarningKind.Incomplete))\n\n    val zs = parts.map { it.distanceM }\n    val z = zs.average().toFloat()\n    val zMin = zs.minOrNull() ?: z\n    val zMax = zs.maxOrNull() ?: z\n    if (zMax - zMin > 0.6f * z) warn.add(DepthWarning(DepthWarningKind.LargeSpread))\n\n    val depth = z - sensorHeightM\n    if (depth <= 0f) warn.add(DepthWarning(DepthWarningKind.NonPositiveDepth))\n    return DepthEstimate(z, depth, zMin - sensorHeightM, zMax - sensorHeightM, n, parts, warn)\n}\n\nprivate fun profileEstimates(\n    profile: DepthProfile, raw: FloatArray, pk: Int, dx: Float, n: Float,\n    parts: MutableList<DepthPart>, warn: MutableList<DepthWarning>\n) {\n    val p = fillGaps(raw) ?: return\n    if (dx <= 0f || pk !in p.indices) return\n    val amp = p[pk]\n    if (!(amp > 0f)) return\n    val nn = n.toDouble()\n\n    // ---- 1) نصف العرض ----\n    val half = amp / 2f\n    var xl = Float.NaN\n    for (i in pk - 1 downTo 0) if (p[i] <= half) {\n        xl = i + (half - p[i]) / (p[i + 1] - p[i]); break\n    }\n    var xr = Float.NaN\n    for (i in pk + 1 until p.size) if (p[i] <= half) {\n        xr = (i - 1) + (p[i - 1] - half) / (p[i - 1] - p[i]); break\n    }\n    val hwCells: Float? = when {\n        !xl.isNaN() && !xr.isNaN() -> (xr - xl) / 2f\n        !xl.isNaN() -> pk - xl\n        !xr.isNaN() -> xr - pk\n        else -> null\n    }\n    if (hwCells == null) {\n        warn.add(DepthWarning(DepthWarningKind.HalfPeakNotReached, profile))\n    } else {\n        if (xl.isNaN() || xr.isNaN()) warn.add(DepthWarning(DepthWarningKind.HalfWidthOneSide, profile))\n        val hw = hwCells * dx\n        if (hw >= 0.75f * dx) {\n            val k = sqrt(2.0.pow(2.0 / nn) - 1.0).toFloat()\n            parts.add(DepthPart(DepthMethod.HalfWidth, profile, hw / k))\n        } else {\n            warn.add(DepthWarning(DepthWarningKind.PeakTooNarrow, profile))\n        }\n    }\n\n    // ---- 2) الميل الأقصى على الفص الرئيسي ----\n    var l = pk\n    while (l > 0 && p[l - 1] > 0f) l--\n    var r = pk\n    while (r < p.size - 1 && p[r + 1] > 0f) r++\n    if (r - l >= 2) {\n        val s = FloatArray(p.size) { i ->\n            (p[(i - 1).coerceAtLeast(0)] + p[i] + p[(i + 1).coerceAtMost(p.size - 1)]) / 3f\n        }\n        var maxSlope = 0f\n        for (i in l until r) maxSlope = maxOf(maxSlope, abs(s[i + 1] - s[i]) / dx)\n        val aS = s[pk]\n        if (maxSlope > 0f && aS > 0f) {\n            val f = (nn + 1).pow(-0.5) * ((nn + 2) / (nn + 1)).pow(-(nn + 2) / 2)\n            parts.add(DepthPart(DepthMethod.MaxSlope, profile, (nn * f * aS / maxSlope).toFloat()))\n        }\n    }\n}\n\n/** يملأ القيم غير المقاسة (NaN) بالاستيفاء الخطي؛ null إن لم توجد أي قيمة */\nprivate fun fillGaps(src: FloatArray): FloatArray? {\n    val out = src.copyOf()\n    val idx = out.indices.filter { out[it].isFinite() }\n    if (idx.isEmpty()) return null\n    for (i in out.indices) if (!out[i].isFinite()) {\n        val prev = idx.lastOrNull { it < i }\n        val next = idx.firstOrNull { it > i }\n        out[i] = when {\n            prev != null && next != null ->\n                out[prev] + (out[next] - out[prev]) * (i - prev) / (next - prev).toFloat()\n            prev != null -> out[prev]\n            else -> out[next ?: 0]\n        }\n    }\n    return out\n}\n\n\n@androidx.compose.runtime.Composable\ninternal fun depthProfileLabel(profile: DepthProfile): String = when (profile) {\n    DepthProfile.AlongLine -> androidx.compose.ui.res.stringResource(io.mycompany.gradiometer.R.string.depth_profile_along)\n    DepthProfile.AcrossLines -> androidx.compose.ui.res.stringResource(io.mycompany.gradiometer.R.string.depth_profile_across)\n}\n\n@androidx.compose.runtime.Composable\ninternal fun depthPartLabel(part: DepthPart): String = when (part.method) {\n    DepthMethod.HalfWidth -> androidx.compose.ui.res.stringResource(io.mycompany.gradiometer.R.string.depth_part_half_width, depthProfileLabel(part.profile))\n    DepthMethod.MaxSlope -> androidx.compose.ui.res.stringResource(io.mycompany.gradiometer.R.string.depth_part_max_slope, depthProfileLabel(part.profile))\n}\n\n@androidx.compose.runtime.Composable\ninternal fun depthWarningText(warning: DepthWarning): String = when (warning.kind) {\n    DepthWarningKind.TooSmall -> androidx.compose.ui.res.stringResource(io.mycompany.gradiometer.R.string.depth_warning_too_small)\n    DepthWarningKind.Incomplete -> androidx.compose.ui.res.stringResource(io.mycompany.gradiometer.R.string.depth_warning_incomplete)\n    DepthWarningKind.HalfPeakNotReached -> androidx.compose.ui.res.stringResource(io.mycompany.gradiometer.R.string.depth_warning_half_peak, depthProfileLabel(warning.profile!!))\n    DepthWarningKind.HalfWidthOneSide -> androidx.compose.ui.res.stringResource(io.mycompany.gradiometer.R.string.depth_warning_half_width_one_side, depthProfileLabel(warning.profile!!))\n    DepthWarningKind.PeakTooNarrow -> androidx.compose.ui.res.stringResource(io.mycompany.gradiometer.R.string.depth_warning_peak_narrow, depthProfileLabel(warning.profile!!))\n    DepthWarningKind.PeakAtEdge -> androidx.compose.ui.res.stringResource(io.mycompany.gradiometer.R.string.depth_warning_edge)\n    DepthWarningKind.LargeSpread -> androidx.compose.ui.res.stringResource(io.mycompany.gradiometer.R.string.depth_warning_spread)\n    DepthWarningKind.NonPositiveDepth -> androidx.compose.ui.res.stringResource(io.mycompany.gradiometer.R.string.depth_warning_nonpositive)\n}\n', 'app/src/main/java/io/mycompany/gradiometer/bluetooth/Interactive3D.kt': 'package io.mycompany.gradiometer.bluetooth\n\nimport androidx.compose.ui.geometry.Offset\nimport androidx.compose.ui.graphics.Color\nimport androidx.compose.ui.graphics.Path\nimport androidx.compose.ui.graphics.drawscope.DrawScope\nimport androidx.compose.ui.graphics.drawscope.Stroke\nimport androidx.compose.ui.graphics.lerp\nimport kotlin.math.abs\nimport kotlin.math.cos\nimport kotlin.math.max\nimport kotlin.math.min\nimport kotlin.math.sign\nimport kotlin.math.sin\nimport kotlin.math.sqrt\n\n/** سطح: شبكة مثلثة/رباعية متصلة تُظهر شكل الشذوذ، أعمدة: كل خلية عمود */\nenum class View3DMode(val label: String) {\n    Surface("سطح"),\n    Bars("أعمدة")\n}\n\nprivate const val DEG2RAD = 0.017453292f\n\n/**\n * مشهد ثلاثي الأبعاد حقيقي قابل للتدوير (إسقاط متعامد) بأبعاد فيزيائية بالمتر:\n *  - yawDeg: الدوران حول المحور الرأسي، pitchDeg: ارتفاع الكاميرا (0 = جانبي، 90 = علوي)، zoom: التكبير.\n *  - isolate (0..0.95): يُخفي ما دون هذه النسبة من أقصى انحراف عن الخلفية فيبقى «جسم الهدف» فقط.\n *    في وضع السطح يُطرح مستوى القطع فيبدأ الجسم من الصفر.\n * الرسم بترتيب الرسام (الأبعد أولاً) مع إخفاء الأوجه الخلفية وإضاءة بسيطة.\n * المشهد يُرسم كـ«قطعة أرض»: كتلة تربة بجدران جانبية مقطعية بطبقات (تربة سطحية / تحت سطحية / طين / صخر)\n * يعلوها سطح البيانات الملوّن. الخلايا غير المقاسة تظهر كتربة عادية بلا لون.\n */\nfun DrawScope.drawScene3D(\n    a: FieldAnalysis, cs: ColorScale, cfg: GridConfig,\n    mode: View3DMode, isolate: Float,\n    yawDeg: Float, pitchDeg: Float, zoom: Float\n) {\n    val rows = a.matrix.size\n    val cols = if (rows > 0) a.matrix[0].size else 0\n    if (rows < 1 || cols < 1) return\n\n    val cellX = cfg.lineLengthM / (cols - 1).coerceAtLeast(1)\n    val cellY = cfg.lineSpacingM\n    val extX = cellX * cols\n    val extY = cellY * rows\n    var maxAbs = 1e-6f\n    for (row in a.matrix) for (v in row) if (v.isFinite()) maxAbs = max(maxAbs, abs(v - a.ref))\n    val hMax = 0.35f * max(extX, extY)\n    val thr = isolate.coerceIn(0f, 0.95f)\n\n    val yaw = yawDeg * DEG2RAD\n    val pitch = pitchDeg.coerceIn(0f, 90f) * DEG2RAD\n    val cy = cos(yaw)\n    val sy = sin(yaw)\n    val cp = cos(pitch)\n    val sp = sin(pitch)\n    // كتلة الأرض: تمتد من مستوى السطح (z=0) إلى عمق التربة تحته\n    val soilDepth = hMax + 0.15f * max(extX, extY)\n    val zBot = -soilDepth\n    val zTopRange = hMax * 1.2f\n    val zc = (zTopRange + zBot) / 2f // لتوسيط المشهد رأسياً\n    val zSpan = zTopRange - zBot\n    val radius = 0.5f * sqrt(extX * extX + extY * extY + zSpan * zSpan)\n    val s = min(size.width, size.height) / (2f * radius * 1.05f) * zoom\n    val ox = size.width / 2f\n    val oy = size.height / 2f\n\n    fun scr(x: Float, y: Float, z: Float): Offset {\n        val y1 = x * sy + y * cy\n        return Offset(ox + (x * cy - y * sy) * s, oy - (y1 * sp + (z - zc) * cp) * s)\n    }\n    fun depth(x: Float, y: Float, z: Float): Float = (x * sy + y * cy) * cp - z * sp\n    fun facing(nx: Float, ny: Float, nz: Float): Boolean {\n        val n1y = nx * sy + ny * cy\n        return n1y * cp - nz * sp < 0f\n    }\n    fun shade(base: Color, nx: Float, ny: Float, nz: Float): Color {\n        val n1x = nx * cy - ny * sy\n        val n1y = nx * sy + ny * cy\n        val n2y = n1y * cp - nz * sp\n        val n2z = n1y * sp + nz * cp\n        val lit = (-0.3f * n1x - 0.5f * n2y + 0.8f * n2z).coerceIn(0f, 1f)\n        return lerp(Color.Black, base, 0.55f + 0.45f * lit)\n    }\n    fun quad(color: Color, p0: Offset, p1: Offset, p2: Offset, p3: Offset) {\n        val path = Path().apply {\n            moveTo(p0.x, p0.y); lineTo(p1.x, p1.y); lineTo(p2.x, p2.y); lineTo(p3.x, p3.y); close()\n        }\n        drawPath(path, color)\n        drawPath(path, color, style = Stroke(1f)) // يخفي الشقوق بين الأوجه\n    }\n\n    // ---- ألوان التربة ----\n    val earthTop = Color(0xFF8A7458)\n    val layerColors = arrayOf(Color(0xFF4E3220), Color(0xFF7A5230), Color(0xFF9C7448), Color(0xFF625D56))\n    val layerLo = floatArrayOf(-0.18f * soilDepth, -0.5f * soilDepth, -0.8f * soilDepth, -soilDepth)\n\n    val fx0 = -extX / 2f\n    val fx1 = extX / 2f\n    val fy0 = -extY / 2f\n    val fy1 = extY / 2f\n    // مواضع الرؤوس: حافة الأرض + مراكز الخلايا + حافة الأرض (ليغطي السطح كامل المساحة)\n    val xsP = FloatArray(cols + 2) { j -> if (j == 0) fx0 else if (j == cols + 1) fx1 else (j - 1) * cellX + cellX / 2f - extX / 2f }\n    val ysP = FloatArray(rows + 2) { i -> if (i == 0) fy0 else if (i == rows + 1) fy1 else (i - 1) * cellY + cellY / 2f - extY / 2f }\n\n    /** جدار جانبي مقطعي بطبقات التربة؛ tops = ارتفاع السطح عند كل رأس على طول الحافة */\n    fun drawWall(nx: Float, ny: Float, alongX: Boolean, fixed: Float, pos: FloatArray, tops: FloatArray) {\n        if (!facing(nx, ny, 0f)) return\n        fun p(i: Int, z: Float) = if (alongX) scr(pos[i], fixed, z) else scr(fixed, pos[i], z)\n        for (i in 0 until pos.size - 1) {\n            for (b in layerColors.indices) {\n                val lo = layerLo[b]\n                val hi = if (b == 0) Float.POSITIVE_INFINITY else layerLo[b - 1]\n                val h0 = max(min(tops[i], hi), lo)\n                val h1 = max(min(tops[i + 1], hi), lo)\n                if (h0 <= lo && h1 <= lo) continue\n                quad(shade(layerColors[b], nx, ny, 0f), p(i, h0), p(i + 1, h1), p(i + 1, lo), p(i, lo))\n            }\n        }\n    }\n    fun drawWalls(top: (Int, Int) -> Float) {\n        drawWall(1f, 0f, false, fx1, ysP, FloatArray(rows + 2) { i -> top(i, cols + 1) })\n        drawWall(-1f, 0f, false, fx0, ysP, FloatArray(rows + 2) { i -> top(i, 0) })\n        drawWall(0f, 1f, true, fy1, xsP, FloatArray(cols + 2) { j -> top(rows + 1, j) })\n        drawWall(0f, -1f, true, fy0, xsP, FloatArray(cols + 2) { j -> top(0, j) })\n    }\n\n    if (mode == View3DMode.Bars) {\n        // سطح الأرض المستوي تحت الأعمدة\n        quad(shade(earthTop, 0f, 0f, 1f), scr(fx0, fy0, 0f), scr(fx1, fy0, 0f), scr(fx1, fy1, 0f), scr(fx0, fy1, 0f))\n        val dep = FloatArray(rows * cols)\n        val idx = ArrayList<Int>()\n        for (r in 0 until rows) for (c in 0 until cols) {\n            val v = a.matrix[r][c]\n            if (!v.isFinite()) continue\n            val d = v - a.ref\n            if (abs(d) / maxAbs < thr) continue\n            val h = d / maxAbs * hMax\n            dep[r * cols + c] = depth(c * cellX + cellX / 2f - extX / 2f, r * cellY + cellY / 2f - extY / 2f, h / 2f)\n            idx.add(r * cols + c)\n        }\n        idx.sortByDescending { dep[it] }\n        for (k in idx) {\n            val r = k / cols\n            val c = k % cols\n            val v = a.matrix[r][c]\n            val h = (v - a.ref) / maxAbs * hMax\n            val zLo = min(0f, h)\n            val zHi = max(0f, h).coerceAtLeast(zLo + 0.004f * hMax)\n            val x0 = c * cellX - extX / 2f\n            val x1 = x0 + cellX\n            val y0 = r * cellY - extY / 2f\n            val y1 = y0 + cellY\n            val base = cs.color(v)\n            if (facing(0f, 0f, 1f)) quad(shade(base, 0f, 0f, 1f), scr(x0, y0, zHi), scr(x1, y0, zHi), scr(x1, y1, zHi), scr(x0, y1, zHi))\n            if (facing(0f, 0f, -1f)) quad(shade(base, 0f, 0f, -1f), scr(x0, y0, zLo), scr(x1, y0, zLo), scr(x1, y1, zLo), scr(x0, y1, zLo))\n            if (facing(1f, 0f, 0f)) quad(shade(base, 1f, 0f, 0f), scr(x1, y0, zLo), scr(x1, y1, zLo), scr(x1, y1, zHi), scr(x1, y0, zHi))\n            if (facing(-1f, 0f, 0f)) quad(shade(base, -1f, 0f, 0f), scr(x0, y0, zLo), scr(x0, y1, zLo), scr(x0, y1, zHi), scr(x0, y0, zHi))\n            if (facing(0f, 1f, 0f)) quad(shade(base, 0f, 1f, 0f), scr(x0, y1, zLo), scr(x1, y1, zLo), scr(x1, y1, zHi), scr(x0, y1, zHi))\n            if (facing(0f, -1f, 0f)) quad(shade(base, 0f, -1f, 0f), scr(x0, y0, zLo), scr(x1, y0, zLo), scr(x1, y0, zHi), scr(x0, y0, zHi))\n        }\n        drawWalls { _, _ -> 0f }\n    } else if (rows >= 2 && cols >= 2) {\n        // ارتفاع كل خلية؛ ما دون مستوى القطع = 0 والباقي يبدأ من الصفر بعد طرح المستوى\n        val zz = Array(rows) { r ->\n            FloatArray(cols) { c ->\n                val v = a.matrix[r][c]\n                if (!v.isFinite()) Float.NaN\n                else {\n                    val d = v - a.ref\n                    val u = abs(d) / maxAbs\n                    if (u < thr) 0f else sign(d) * (u - thr) / (1f - thr) * hMax\n                }\n            }\n        }\n        // شبكة مبطَّنة (rows+2)×(cols+2): الحواف تكرّر أقرب خلية فيغطي السطح كامل قطعة الأرض\n        fun zP(i: Int, j: Int): Float {\n            val z = zz[(i - 1).coerceIn(0, rows - 1)][(j - 1).coerceIn(0, cols - 1)]\n            return if (z.isNaN()) 0f else z\n        }\n        fun vP(i: Int, j: Int): Float = a.matrix[(i - 1).coerceIn(0, rows - 1)][(j - 1).coerceIn(0, cols - 1)]\n\n        val qc = cols + 1\n        val nq = (rows + 1) * qc\n        val dep = FloatArray(nq)\n        val idx = ArrayList<Int>(nq)\n        for (i in 0..rows) for (j in 0..cols) {\n            val k = i * qc + j\n            val xm = (xsP[j] + xsP[j + 1]) / 2f\n            val ym = (ysP[i] + ysP[i + 1]) / 2f\n            dep[k] = depth(xm, ym, (zP(i, j) + zP(i, j + 1) + zP(i + 1, j + 1) + zP(i + 1, j)) / 4f)\n            idx.add(k)\n        }\n        idx.sortByDescending { dep[it] }\n        for (k in idx) {\n            val i = k / qc\n            val j = k % qc\n            val z00 = zP(i, j); val z01 = zP(i, j + 1); val z11 = zP(i + 1, j + 1); val z10 = zP(i + 1, j)\n            val v00 = vP(i, j); val v01 = vP(i, j + 1); val v11 = vP(i + 1, j + 1); val v10 = vP(i + 1, j)\n            val xA = xsP[j]; val xB = xsP[j + 1]\n            val yA = ysP[i]; val yB = ysP[i + 1]\n            val dx = xB - xA\n            val dy = yB - yA\n            var nx = -(z01 - z00) * dy\n            var ny = -dx * (z10 - z00)\n            var nz = dx * dy\n            val len = sqrt(nx * nx + ny * ny + nz * nz).coerceAtLeast(1e-6f)\n            nx /= len; ny /= len; nz /= len\n            if (!facing(nx, ny, nz)) { nx = -nx; ny = -ny; nz = -nz }\n            val measured = v00.isFinite() && v01.isFinite() && v11.isFinite() && v10.isFinite()\n            val flat = thr > 0f && z00 == 0f && z01 == 0f && z11 == 0f && z10 == 0f\n            // غير مقاس أو خارج الهدف المعزول = تربة عادية؛ غير ذلك = لون البيانات\n            val base = if (!measured || flat) earthTop else cs.color((v00 + v01 + v11 + v10) / 4f)\n            quad(shade(base, nx, ny, nz), scr(xA, yA, z00), scr(xB, yA, z01), scr(xB, yB, z11), scr(xA, yB, z10))\n        }\n        drawWalls { i, j -> zP(i, j) }\n    }\n\n    // ---- علامة الذروة: عمود أبيض فوق موضعها ----\n    val px = a.peakCol * cellX + cellX / 2f - extX / 2f\n    val py = a.peakRow * cellY + cellY / 2f - extY / 2f\n    val top = scr(px, py, hMax * 1.2f)\n    val bottom = scr(px, py, 0f)\n    drawLine(Color.Black, bottom, top, 6f)\n    drawLine(Color.White, bottom, top, 3f)\n    drawCircle(Color.Black, 9f, top)\n    drawCircle(Color.White, 6f, top)\n}\n', 'app/src/main/java/io/mycompany/gradiometer/bluetooth/FinalInspectionScreen.kt': 'package io.mycompany.gradiometer.bluetooth\n\nimport androidx.compose.ui.res.stringResource\nimport io.mycompany.gradiometer.R\n\nimport androidx.activity.compose.BackHandler\nimport androidx.compose.foundation.Canvas\nimport androidx.compose.foundation.background\nimport androidx.compose.foundation.gestures.detectTransformGestures\nimport androidx.compose.foundation.layout.Arrangement\nimport androidx.compose.foundation.layout.Box\nimport androidx.compose.foundation.layout.Column\nimport androidx.compose.foundation.layout.ExperimentalLayoutApi\nimport androidx.compose.foundation.layout.FlowRow\nimport androidx.compose.foundation.layout.Row\nimport androidx.compose.foundation.layout.aspectRatio\nimport androidx.compose.foundation.layout.fillMaxSize\nimport androidx.compose.foundation.layout.fillMaxWidth\nimport androidx.compose.foundation.layout.Spacer\nimport androidx.compose.foundation.layout.height\nimport androidx.compose.foundation.layout.padding\nimport androidx.compose.foundation.rememberScrollState\nimport androidx.compose.foundation.shape.RoundedCornerShape\nimport androidx.compose.foundation.verticalScroll\nimport androidx.compose.material3.Card\nimport androidx.compose.material3.CardDefaults\nimport androidx.compose.material3.FilledTonalButton\nimport androidx.compose.material3.FilterChip\nimport androidx.compose.material3.MaterialTheme\nimport androidx.compose.material3.Slider\nimport androidx.compose.material3.Surface\nimport io.mycompany.gradiometer.i18n.Text\nimport androidx.compose.material3.TextButton\nimport androidx.compose.runtime.Composable\nimport androidx.compose.runtime.getValue\nimport androidx.compose.runtime.mutableFloatStateOf\nimport androidx.compose.runtime.mutableIntStateOf\nimport androidx.compose.runtime.mutableStateOf\nimport androidx.compose.runtime.remember\nimport androidx.compose.runtime.saveable.rememberSaveable\nimport androidx.compose.runtime.setValue\nimport androidx.compose.ui.Alignment\nimport androidx.compose.ui.Modifier\nimport androidx.compose.ui.draw.clip\nimport androidx.compose.ui.graphics.Brush\nimport androidx.compose.ui.input.pointer.pointerInput\nimport androidx.compose.ui.text.font.FontFamily\nimport androidx.compose.ui.text.font.FontWeight\nimport androidx.compose.ui.text.style.TextAlign\nimport androidx.compose.ui.unit.TextUnit\nimport androidx.compose.ui.unit.dp\nimport androidx.compose.ui.unit.sp\nimport androidx.lifecycle.compose.collectAsStateWithLifecycle\nimport androidx.lifecycle.viewmodel.compose.viewModel\nimport java.util.Locale\nimport kotlin.math.pow\nimport kotlin.math.roundToInt\nimport kotlin.math.sin\n\n/**\n * تبويب 4: الفحص النهائي (جراديومتر) — بملء الشاشة.\n * يقرأ نتائج المسح الشبكي المجمَّعة في تبويب «الجراديومتر – تجميع البيانات» (نفس الـ ViewModel بالمفتاح gradiometer)\n * ويعتمد دائماً على الحساسين معاً: الفرق S1 − S2.\n * الشاشة الرئيسية للعرض فقط (العنوان، الحفظ، الخريطة/المجسّم، شريط الألوان، الملخص)،\n * وكل الإعدادات في صفحة مستقلة بملء الشاشة [FiSettingsPage].\n * قبل وجود بيانات يعرض معاينة تجريبية (مُعلَّمة بوضوح).\n */\n@OptIn(ExperimentalLayoutApi::class)\n@Composable\nfun FinalInspectionScreen(\n    onClose: () -> Unit,\n    modifier: Modifier = Modifier,\n    vm: GridScanViewModel = viewModel<GridScanViewModel>(key = "gradiometer")\n) {\n    var showSettings by rememberSaveable { mutableStateOf(false) }\n\n    val ui by vm.ui.collectAsStateWithLifecycle()\n\n    // ---- كل متغيرات الواجهة هنا (تبقى محفوظة عند التنقل بين الشاشتين) ----\n    var palette by rememberSaveable { mutableStateOf(Palette.Thermal) }\n    var scaleMode by rememberSaveable { mutableStateOf(ScaleMode.Auto) }\n    var bg by rememberSaveable { mutableStateOf(Background.GlobalMean) }\n    var view3d by rememberSaveable { mutableStateOf(false) }\n    var shape by rememberSaveable { mutableStateOf(SourceShape.Point) }\n    var sensorH by rememberSaveable { mutableFloatStateOf(0.3f) }\n    // عرض 3D قابل للتدوير\n    var mode3d by rememberSaveable { mutableStateOf(View3DMode.Surface) }\n    var yaw by rememberSaveable { mutableFloatStateOf(35f) }\n    var pitch by rememberSaveable { mutableFloatStateOf(40f) }\n    var zoom by rememberSaveable { mutableFloatStateOf(1f) }\n    var isolate by rememberSaveable { mutableFloatStateOf(0f) }   // % من أقصى انحراف\n    var density by rememberSaveable { mutableIntStateOf(1) }\n    val d = densityOf(density)\n\n    val isDemo = ui.s1.isEmpty() || ui.s2.isEmpty()\n    val demo = remember { fiDemoData() }\n    val s1 = if (isDemo) demo.s1 else ui.s1\n    val s2 = if (isDemo) demo.s2 else ui.s2\n    val cfg = if (isDemo) demo.config else ui.config\n    val drawUi = if (isDemo) GridScanUiState() else ui\n\n    val analysis = remember(s1, s2, bg) { analyze(s1, s2, FieldSource.Gradient, bg) }\n    val colorScale = remember(analysis, scaleMode, palette) {\n        analysis?.let { resolveScale(it, scaleMode, Float.NaN, Float.NaN, palette) }\n    }\n    val depth = remember(analysis, cfg, shape, sensorH) {\n        analysis?.let { estimateDepth(it, cfg, FieldSource.Gradient, shape, sensorH) }\n    }\n    val bitmap = remember(analysis, colorScale, view3d) {\n        if (analysis != null && colorScale != null && !view3d) buildHeatBitmap(analysis, colorScale) else null\n    }\n\n    // زر الرجوع في الهاتف يغلق صفحة الإعدادات بدل الخروج من التبويب\n    BackHandler(enabled = showSettings) { showSettings = false }\n\n    if (showSettings) {\n        FiSettingsPage(\n            modifier = modifier,\n            vm = vm,\n            view3d = view3d, onView3d = { view3d = it },\n            mode3d = mode3d, onMode3d = { mode3d = it },\n            isolate = isolate, onIsolate = { isolate = it },\n            onTopView = { pitch = 90f; yaw = 0f },\n            onSideView = { pitch = 8f; yaw = 0f },\n            onResetView = { yaw = 35f; pitch = 40f; zoom = 1f; isolate = 0f },\n            palette = palette, onPalette = { palette = it },\n            scaleMode = scaleMode, onScaleMode = { scaleMode = it },\n            bg = bg, onBg = { bg = it },\n            shape = shape, onShape = { shape = it },\n            sensorH = sensorH, onSensorH = { sensorH = it },\n            depth = depth,\n            density = density, onDensity = { density = it },\n            onBack = { showSettings = false }\n        )\n        return\n    }\n\n    Column(\n        modifier\n            .fillMaxSize()\n            .padding(horizontal = 8.dp, vertical = 4.dp),\n        verticalArrangement = Arrangement.spacedBy(6.dp)\n    ) {\n        // ---- العنوان + الإعدادات + رجوع ----\n        Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {\n            Text(\n                "الفحص النهائي — جراديومتر (S1 − S2)",\n                style = MaterialTheme.typography.titleMedium,\n                fontSize = d.title,\n                fontWeight = FontWeight.Bold,\n                modifier = Modifier.weight(1f)\n            )\n            FilledTonalButton(\n                onClick = { showSettings = true },\n                modifier = Modifier.height(d.btnH),\n                contentPadding = CompactButtonPadding\n            ) { Text("⚙️ الإعدادات", fontSize = d.font, maxLines = 1) }\n            TextButton(\n                onClick = onClose,\n                modifier = Modifier.height(d.btnH),\n                contentPadding = CompactButtonPadding\n            ) { Text("رجوع", fontSize = d.font, maxLines = 1) }\n        }\n\n        // ---- المنظر الرئيسي (يملأ المساحة المتاحة) ----\n        Box(\n            Modifier\n                .weight(1f)\n                .fillMaxWidth()\n                .clip(RoundedCornerShape(12.dp))\n                .background(MaterialTheme.colorScheme.surfaceVariant.copy(alpha = 0.3f)),\n            contentAlignment = Alignment.Center\n        ) {\n            if (isDemo) {\n                Text(\n                    "معاينة تجريبية — أنجز مسحاً في «الجراديومتر – تجميع البيانات» لتظهر نتائجك هنا.",\n                    style = MaterialTheme.typography.bodySmall,\n                    color = MaterialTheme.colorScheme.onSurfaceVariant,\n                    textAlign = TextAlign.Center,\n                    modifier = Modifier\n                        .align(Alignment.TopCenter)\n                        .padding(6.dp)\n                )\n            }\n            if (analysis == null || colorScale == null) {\n                Text(\n                    "بانتظار اكتمال أول خط مسح…",\n                    style = MaterialTheme.typography.bodyMedium,\n                    color = MaterialTheme.colorScheme.onSurfaceVariant\n                )\n            } else {\n                val rows = analysis.matrix.size\n                val cols = analysis.matrix[0].size\n                if (view3d) {\n                    Canvas(\n                        Modifier\n                            .fillMaxSize()\n                            .pointerInput(Unit) {\n                                detectTransformGestures { _, pan, zoomChange, _ ->\n                                    yaw += pan.x * 0.4f\n                                    pitch = (pitch - pan.y * 0.3f).coerceIn(0f, 90f)\n                                    zoom = (zoom * zoomChange).coerceIn(0.5f, 6f)\n                                }\n                            }\n                    ) {\n                        drawScene3D(analysis, colorScale, cfg, mode3d, isolate / 100f, yaw, pitch, zoom)\n                    }\n                    Text(\n                        "اسحب للتدوير • بإصبعين للتكبير",\n                        style = MaterialTheme.typography.bodySmall,\n                        color = MaterialTheme.colorScheme.onSurfaceVariant,\n                        modifier = Modifier\n                            .align(Alignment.BottomCenter)\n                            .padding(4.dp)\n                    )\n                } else {\n                    Canvas(Modifier.fillMaxSize()) {\n                        drawHeatmap2D(analysis, colorScale, bitmap, rows, cols, drawUi, null)\n                    }\n                }\n            }\n        }\n\n        if (colorScale != null) ColorBar(colorScale)\n\n        if (analysis != null) FiSummary(analysis, cfg, depth, d)\n    }\n}\n\n// ============================================================ صفحة الإعدادات\n\n/**\n * صفحة إعدادات بملء الشاشة. لا تحتفظ بأي حالة خاصة بها:\n * كل القيم تأتي من [FinalInspectionScreen] (rememberSaveable) وتعود إليه عبر الـ Callbacks.\n */\n@OptIn(ExperimentalLayoutApi::class)\n@Composable\nprivate fun FiSettingsPage(\n    vm: GridScanViewModel,\n    view3d: Boolean, onView3d: (Boolean) -> Unit,\n    mode3d: View3DMode, onMode3d: (View3DMode) -> Unit,\n    isolate: Float, onIsolate: (Float) -> Unit,\n    onTopView: () -> Unit, onSideView: () -> Unit, onResetView: () -> Unit,\n    palette: Palette, onPalette: (Palette) -> Unit,\n    scaleMode: ScaleMode, onScaleMode: (ScaleMode) -> Unit,\n    bg: Background, onBg: (Background) -> Unit,\n    shape: SourceShape, onShape: (SourceShape) -> Unit,\n    sensorH: Float, onSensorH: (Float) -> Unit,\n    depth: DepthEstimate?,\n    density: Int, onDensity: (Int) -> Unit,\n    onBack: () -> Unit,\n    modifier: Modifier = Modifier\n) {\n    Column(modifier.fillMaxSize()) {\n        // ---- الشريط العلوي ----\n        Surface(tonalElevation = 3.dp, modifier = Modifier.fillMaxWidth()) {\n            Row(\n                Modifier\n                    .fillMaxWidth()\n                    .padding(horizontal = 8.dp, vertical = 6.dp),\n                verticalAlignment = Alignment.CenterVertically\n            ) {\n                TextButton(onClick = onBack) { Text("← رجوع للخريطة") }\n                Spacer(Modifier.weight(1f))\n                Text(\n                    "إعدادات الفحص النهائي",\n                    style = MaterialTheme.typography.titleMedium,\n                    fontWeight = FontWeight.Bold,\n                    modifier = Modifier.padding(end = 8.dp)\n                )\n            }\n        }\n\n        Column(\n            Modifier\n                .weight(1f)\n                .verticalScroll(rememberScrollState())\n                .padding(16.dp),\n            verticalArrangement = Arrangement.spacedBy(12.dp)\n        ) {\n            // ================= 0) حفظ النتائج والمحفوظات =================\n            SurveyArchiveBar(vm, "gradiometer", Modifier.fillMaxWidth())\n\n            // ================= 0.1) حجم الخريطة مقابل الكتابة =================\n            DensityCard(density, onDensity)\n\n            // ================= 1) نمط العرض =================\n            Card(Modifier.fillMaxWidth()) {\n                Column(Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {\n                    Text("نمط العرض", style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.SemiBold)\n\n                    Text("نوع العرض", style = MaterialTheme.typography.labelLarge)\n                    FlowRow(\n                        horizontalArrangement = Arrangement.spacedBy(8.dp),\n                        verticalArrangement = Arrangement.spacedBy(4.dp)\n                    ) {\n                        FilterChip(selected = !view3d, onClick = { onView3d(false) }, label = { Text("خريطة 2D") })\n                        FilterChip(selected = view3d, onClick = { onView3d(true) }, label = { Text("مجسّم 3D") })\n                    }\n\n                    if (view3d) {\n                        Text("نوع المجسّم", style = MaterialTheme.typography.labelLarge)\n                        FlowRow(\n                            horizontalArrangement = Arrangement.spacedBy(8.dp),\n                            verticalArrangement = Arrangement.spacedBy(4.dp)\n                        ) {\n                            View3DMode.values().forEach { m ->\n                                FilterChip(selected = mode3d == m, onClick = { onMode3d(m) }, label = { Text(m.label) })\n                            }\n                        }\n\n                        Text(stringResource(R.string.final_isolation, isolate.roundToInt()), style = MaterialTheme.typography.labelLarge)\n                        Slider(\n                            value = isolate,\n                            onValueChange = onIsolate,\n                            valueRange = 0f..90f\n                        )\n\n                        Text("زاوية الرؤية", style = MaterialTheme.typography.labelLarge)\n                        FlowRow(\n                            horizontalArrangement = Arrangement.spacedBy(8.dp),\n                            verticalArrangement = Arrangement.spacedBy(4.dp)\n                        ) {\n                            FilterChip(selected = false, onClick = onTopView, label = { Text("علوي") })\n                            FilterChip(selected = false, onClick = onSideView, label = { Text("جانبي") })\n                            FilterChip(selected = false, onClick = onResetView, label = { Text("إعادة") })\n                        }\n                    } else {\n                        Text(\n                            "نوع المجسّم وعزل الهدف وزاوية الرؤية تظهر عند اختيار مجسّم 3D.",\n                            style = MaterialTheme.typography.bodySmall,\n                            color = MaterialTheme.colorScheme.onSurfaceVariant\n                        )\n                    }\n                }\n            }\n\n            // ================= 2) الألوان =================\n            Card(Modifier.fillMaxWidth()) {\n                Column(Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {\n                    Text("الألوان", style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.SemiBold)\n\n                    Text("لوحة الألوان", style = MaterialTheme.typography.labelLarge)\n                    FlowRow(\n                        horizontalArrangement = Arrangement.spacedBy(8.dp),\n                        verticalArrangement = Arrangement.spacedBy(4.dp)\n                    ) {\n                        Palette.values().forEach { pl ->\n                            FilterChip(selected = palette == pl, onClick = { onPalette(pl) }, label = { Text(pl.label) })\n                        }\n                    }\n                    Canvas(\n                        Modifier\n                            .fillMaxWidth()\n                            .height(10.dp)\n                            .clip(RoundedCornerShape(5.dp))\n                    ) { drawRect(Brush.horizontalGradient(palette.stops)) }\n\n                    Text("نطاق الألوان", style = MaterialTheme.typography.labelLarge)\n                    FlowRow(\n                        horizontalArrangement = Arrangement.spacedBy(8.dp),\n                        verticalArrangement = Arrangement.spacedBy(4.dp)\n                    ) {\n                        ScaleMode.values().filter { it != ScaleMode.Custom }.forEach { m ->\n                            FilterChip(selected = scaleMode == m, onClick = { onScaleMode(m) }, label = { Text(m.label) })\n                        }\n                    }\n                }\n            }\n\n            // ================= 3) التحليل =================\n            Card(Modifier.fillMaxWidth()) {\n                Column(Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {\n                    Text("التحليل", style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.SemiBold)\n\n                    Text("طرح الخلفية", style = MaterialTheme.typography.labelLarge)\n                    FlowRow(\n                        horizontalArrangement = Arrangement.spacedBy(8.dp),\n                        verticalArrangement = Arrangement.spacedBy(4.dp)\n                    ) {\n                        Background.values().forEach { b ->\n                            FilterChip(selected = bg == b, onClick = { onBg(b) }, label = { Text(fiBgLabel(b)) })\n                        }\n                    }\n\n                    Text("شكل الهدف (للعمق)", style = MaterialTheme.typography.labelLarge)\n                    FlowRow(\n                        horizontalArrangement = Arrangement.spacedBy(8.dp),\n                        verticalArrangement = Arrangement.spacedBy(4.dp)\n                    ) {\n                        SourceShape.values().forEach { s ->\n                            FilterChip(selected = shape == s, onClick = { onShape(s) }, label = { Text(s.label) })\n                        }\n                    }\n\n                    Text(\n                        stringResource(R.string.final_sensor_height, sensorH),\n                        style = MaterialTheme.typography.labelLarge\n                    )\n                    Slider(\n                        value = sensorH,\n                        onValueChange = { onSensorH((it * 20f).roundToInt() / 20f) },\n                        valueRange = 0f..2f\n                    )\n\n                    depth?.warnings.orEmpty().forEach { warning ->\n                        Text(\n                            depthWarningText(warning),\n                            style = MaterialTheme.typography.bodySmall,\n                            color = MaterialTheme.colorScheme.onSurfaceVariant\n                        )\n                    }\n                }\n            }\n\n            Spacer(Modifier.height(16.dp))\n        }\n    }\n}\n\n@Composable\nprivate fun FiSummary(a: FieldAnalysis, cfg: GridConfig, d: DepthEstimate?, dens: Dens) {\n    val cols = a.matrix[0].size\n    val rows = a.matrix.size\n    // الإحداثيات بالمتر: x على طول الخط، y = رقم الخط × التباعد (كما في بطاقة التحليل)\n    fun xM(col: Float) = col / (cols - 1).coerceAtLeast(1) * cfg.lineLengthM\n    fun yM(row: Float) = row * cfg.lineSpacingM\n    val ok = d?.takeIf { it.depthM.isFinite() }\n    Card(\n        Modifier.fillMaxWidth(),\n        colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.primaryContainer)\n    ) {\n        Column(Modifier.padding(8.dp), verticalArrangement = Arrangement.spacedBy(2.dp)) {\n            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {\n                FiTile(\n                    "العمق المقدَّر",\n                    if (ok != null) stringResource(R.string.final_depth_value, ok.depthM) else "—",\n                    if (ok != null) stringResource(R.string.final_depth_range, ok.minDepthM, ok.maxDepthM) else "",\n                    dens.fiBig, Modifier.weight(1.3f)\n                )\n                FiTile(\n                    "الذروة",\n                    stringResource(R.string.final_xy, xM(a.peakCol.toFloat()), yM(a.peakRow.toFloat())),\n                    stringResource(R.string.final_peak_position, a.peakRow + 1, a.peakCol + 1),\n                    dens.fiSmall, Modifier.weight(1f)\n                )\n                FiTile(\n                    "المركز",\n                    stringResource(R.string.final_xy, xM(a.centroidCol), yM(a.centroidRow)),\n                    stringResource(R.string.final_centroid_position, a.centroidRow + 1f, a.centroidCol + 1f),\n                    dens.fiSmall, Modifier.weight(1f)\n                )\n            }\n            if (dens.showNote) Text(\n                stringResource(R.string.network_dimensions, rows, cols),\n                style = MaterialTheme.typography.bodySmall\n            )\n        }\n    }\n}\n\n@Composable\nprivate fun FiTile(label: String, value: String, sub: String, valueSize: TextUnit, modifier: Modifier) {\n    Column(modifier, horizontalAlignment = Alignment.CenterHorizontally) {\n        Text(label, style = MaterialTheme.typography.labelMedium)\n        Text(\n            value,\n            fontSize = valueSize,\n            fontWeight = FontWeight.Bold,\n            fontFamily = FontFamily.Monospace,\n            textAlign = TextAlign.Center\n        )\n        if (sub.isNotEmpty()) Text(sub, style = MaterialTheme.typography.bodySmall, textAlign = TextAlign.Center)\n    }\n}\n\nprivate fun fiBgLabel(b: Background): String = when (b) {\n    Background.None -> "بدون"\n    Background.GlobalMean -> "متوسط عام"\n    Background.LineMean -> "متوسط الخط"\n}\n\nprivate fun Float.fx(digits: Int = 2): String = String.format(Locale.US, "%.${digits}f", this)\n\n// ------------------------------------------------------------- بيانات تجريبية\n\nprivate class FiDemo(val s1: List<FloatArray>, val s2: List<FloatArray>, val config: GridConfig)\n\n/** هدف وهمي عند x≈6.5 م و y≈5.5 م: الحساس السفلي S1 أقرب فيرى شذوذاً أقوى من S2 */\nprivate fun fiDemoData(): FiDemo {\n    val cfg = GridConfig(lines = 12, pointsPerLine = 24, lineLengthM = 12f, lineSpacingM = 1f, zigzag = true)\n    val rows = cfg.lines\n    val cols = cfg.pointsPerLine\n    fun field(x: Float, y: Float, z: Float, amp: Float): Float {\n        val dx = x - 6.5f\n        val dy = y - 5.5f\n        return amp * (1f + (dx * dx + dy * dy) / (z * z)).pow(-1.5f)\n    }\n    val s1 = List(rows) { r ->\n        FloatArray(cols) { c ->\n            val x = c / (cols - 1f) * cfg.lineLengthM\n            20000f + field(x, r * cfg.lineSpacingM, 1.6f, 900f) + 6f * sin(r * 12.9f + c * 7.7f)\n        }\n    }\n    val s2 = List(rows) { r ->\n        FloatArray(cols) { c ->\n            val x = c / (cols - 1f) * cfg.lineLengthM\n            20000f + field(x, r * cfg.lineSpacingM, 2.2f, 500f) + 6f * sin(r * 5.3f + c * 3.1f)\n        }\n    }\n    return FiDemo(s1, s2, cfg)\n}\n', 'app/src/main/java/io/mycompany/gradiometer/bluetooth/SurveyStore.kt': 'package io.mycompany.gradiometer.bluetooth\n\nimport android.content.Context\nimport android.os.Environment\nimport org.json.JSONArray\nimport org.json.JSONObject\nimport java.io.File\nimport java.io.OutputStream\nimport java.text.SimpleDateFormat\nimport java.util.Date\nimport java.util.Locale\n\n/** وصف مختصر لمسح محفوظ (للعرض في القائمة) */\nclass SurveyMeta(\n    val file: File,\n    val name: String,\n    val kind: String,        // "gradiometer" أو "magnetometer"\n    val timeMs: Long,\n    val lines: Int,\n    val points: Int\n)\n\nclass SavedSurvey(\n    val meta: SurveyMeta,\n    val config: GridConfig,\n    val s1: List<FloatArray>,\n    val s2: List<FloatArray>\n)\n\n/**\n * حفظ/قراءة المسوحات كملفات JSON في مجلد التطبيق على التخزين الخارجي.\n * - إن وُجدت بطاقة SD قابلة للإزالة تُحفظ عليها، وإلا في ذاكرة الجهاز.\n * - لا يحتاج أذونات. المسار: Android/data/<الحزمة>/files/surveys\n * - ملاحظة: مجلد التطبيق يُحذف عند إلغاء تثبيت التطبيق، فاستخدم «تصدير CSV» لنسخة دائمة.\n * القيم غير المقاسة (NaN) تُحفظ null.\n */\nobject SurveyStore {\n\n    private fun allDirs(ctx: Context): List<File> {\n        val ext = ctx.getExternalFilesDirs("surveys").filterNotNull()\n        return (ext + File(ctx.filesDir, "surveys")).distinct()\n    }\n\n    private fun sdDir(ctx: Context): File? =\n        ctx.getExternalFilesDirs("surveys").filterNotNull().firstOrNull {\n            try { Environment.isExternalStorageRemovable(it) } catch (e: Exception) { false }\n        }\n\n    fun saveDir(ctx: Context): File {\n        val dir = sdDir(ctx)\n            ?: ctx.getExternalFilesDirs("surveys").filterNotNull().firstOrNull()\n            ?: File(ctx.filesDir, "surveys")\n        dir.mkdirs()\n        return dir\n    }\n\n    /** اسم موقع الحفظ الحالي للعرض */\n    fun storageLabel(ctx: Context): String =\n        if (sdDir(ctx) != null) "بطاقة الذاكرة SD" else "ذاكرة الجهاز"\n\n    fun save(\n        ctx: Context, kind: String, name: String,\n        cfg: GridConfig, s1: List<FloatArray>, s2: List<FloatArray>\n    ): File {\n        val t = System.currentTimeMillis()\n        val obj = JSONObject()\n        obj.put("v", 1)\n        obj.put("kind", kind)\n        obj.put("name", name)\n        obj.put("time", t)\n        obj.put(\n            "config", JSONObject()\n                .put("lines", cfg.lines)\n                .put("pointsPerLine", cfg.pointsPerLine)\n                .put("lineLengthM", cfg.lineLengthM.toString().toDouble())\n                .put("lineSpacingM", cfg.lineSpacingM.toString().toDouble())\n                .put("zigzag", cfg.zigzag)\n        )\n        obj.put("s1", toJson(s1))\n        obj.put("s2", toJson(s2))\n        val stamp = SimpleDateFormat("yyyyMMdd_HHmmss", Locale.US).format(Date(t))\n        val f = File(saveDir(ctx), "survey_${kind}_$stamp.json")\n        f.writeText(obj.toString(), Charsets.UTF_8)\n        return f\n    }\n\n    fun load(file: File): SavedSurvey? = try {\n        val o = JSONObject(file.readText(Charsets.UTF_8))\n        val c = o.getJSONObject("config")\n        val cfg = GridConfig(\n            c.getInt("lines"), c.getInt("pointsPerLine"),\n            c.getDouble("lineLengthM").toFloat(), c.getDouble("lineSpacingM").toFloat(),\n            c.optBoolean("zigzag", true)\n        )\n        val s1 = fromJson(o.getJSONArray("s1"))\n        val s2 = fromJson(o.getJSONArray("s2"))\n        val meta = SurveyMeta(\n            file, o.optString("name", file.nameWithoutExtension),\n            o.optString("kind", "gradiometer"), o.optLong("time", file.lastModified()),\n            s1.size, if (s1.isNotEmpty()) s1[0].size else 0\n        )\n        SavedSurvey(meta, cfg, s1, s2)\n    } catch (e: Exception) {\n        null\n    }\n\n    /** قائمة المسوحات (الأحدث أولاً) من كل مواقع الحفظ، مع تصفية النوع اختيارياً */\n    fun list(ctx: Context, kind: String?): List<SurveyMeta> =\n        allDirs(ctx)\n            .flatMap { d -> d.listFiles { f -> f.name.startsWith("survey_") && f.name.endsWith(".json") }?.toList() ?: emptyList() }\n            .mapNotNull { load(it)?.meta }\n            .filter { kind == null || it.kind == kind }\n            .sortedByDescending { it.timeMs }\n\n    /** CSV: line,point,x_m,y_m,s1,s2,diff (مع BOM ليقرأه Excel بترميز UTF-8) */\n    fun writeCsv(out: OutputStream, s: SavedSurvey) {\n        val w = out.bufferedWriter(Charsets.UTF_8)\n        w.write("\\uFEFF")\n        w.write("line,point,x_m,y_m,s1,s2,diff_s1_minus_s2\\n")\n        val cols = if (s.s1.isNotEmpty()) s.s1[0].size else 0\n        fun num(v: Float): String = if (v.isFinite()) String.format(Locale.US, "%.4f", v) else ""\n        for (r in s.s1.indices) for (c in 0 until cols) {\n            val v1 = s.s1[r][c]\n            val v2 = s.s2.getOrNull(r)?.getOrNull(c) ?: Float.NaN\n            val x = c / (cols - 1).coerceAtLeast(1).toFloat() * s.config.lineLengthM\n            val y = r * s.config.lineSpacingM\n            w.write("${r + 1},${c + 1},${num(x)},${num(y)},${num(v1)},${num(v2)},${num(v1 - v2)}\\n")\n        }\n        w.flush()\n    }\n\n    private fun toJson(m: List<FloatArray>): JSONArray {\n        val a = JSONArray()\n        for (row in m) {\n            val r = JSONArray()\n            for (v in row) {\n                if (v.isFinite()) r.put(v.toString().toDouble()) else r.put(JSONObject.NULL)\n            }\n            a.put(r)\n        }\n        return a\n    }\n\n    private fun fromJson(a: JSONArray): List<FloatArray> = List(a.length()) { r ->\n        val row = a.getJSONArray(r)\n        FloatArray(row.length()) { c -> if (row.isNull(c)) Float.NaN else row.getDouble(c).toFloat() }\n    }\n}\n', 'app/src/main/java/io/mycompany/gradiometer/bluetooth/SurveyArchive.kt': 'package io.mycompany.gradiometer.bluetooth\n\nimport androidx.activity.compose.rememberLauncherForActivityResult\nimport androidx.activity.result.contract.ActivityResultContracts\nimport androidx.compose.foundation.layout.Arrangement\nimport androidx.compose.foundation.layout.Column\nimport androidx.compose.foundation.layout.Row\nimport androidx.compose.foundation.layout.fillMaxSize\nimport androidx.compose.foundation.layout.fillMaxWidth\nimport androidx.compose.foundation.layout.padding\nimport androidx.compose.foundation.lazy.LazyColumn\nimport androidx.compose.foundation.lazy.items\nimport androidx.compose.material3.AlertDialog\nimport androidx.compose.material3.Button\nimport androidx.compose.material3.Card\nimport androidx.compose.material3.FilledTonalButton\nimport androidx.compose.material3.MaterialTheme\nimport androidx.compose.material3.OutlinedButton\nimport androidx.compose.material3.OutlinedTextField\nimport androidx.compose.material3.Surface\nimport io.mycompany.gradiometer.R\nimport io.mycompany.gradiometer.i18n.Text\nimport androidx.compose.material3.TextButton\nimport androidx.compose.runtime.Composable\nimport androidx.compose.runtime.LaunchedEffect\nimport androidx.compose.runtime.getValue\nimport androidx.compose.runtime.mutableIntStateOf\nimport androidx.compose.runtime.mutableStateOf\nimport androidx.compose.runtime.remember\nimport androidx.compose.runtime.rememberCoroutineScope\nimport androidx.compose.runtime.setValue\nimport androidx.compose.ui.Alignment\nimport androidx.compose.ui.Modifier\nimport androidx.compose.ui.res.stringResource\nimport androidx.compose.ui.platform.LocalContext\nimport androidx.compose.ui.text.font.FontWeight\nimport androidx.compose.ui.unit.dp\nimport androidx.compose.ui.window.Dialog\nimport androidx.compose.ui.window.DialogProperties\nimport androidx.lifecycle.compose.collectAsStateWithLifecycle\nimport kotlinx.coroutines.Dispatchers\nimport kotlinx.coroutines.launch\nimport kotlinx.coroutines.withContext\nimport java.text.SimpleDateFormat\nimport java.util.Date\nimport java.util.Locale\n\nprivate fun defaultSurveyName(): String =\n    "مسح " + SimpleDateFormat("yyyy-MM-dd HH:mm", Locale.US).format(Date())\n\nprivate fun fmtSurveyDate(ms: Long): String =\n    SimpleDateFormat("yyyy-MM-dd HH:mm", Locale.US).format(Date(ms))\n\n/**\n * شريط «حفظ النتائج / المحفوظات» لأي جلسة مسح (vm).\n * - حفظ: اسم + حفظ على بطاقة SD إن وُجدت وإلا ذاكرة الجهاز.\n * - المحفوظات: قائمة بملء الشاشة: فتح (يحمّل المسح في الواجهة ليعرض الخريطة والعمق)، تصدير CSV، حذف.\n * kind: "gradiometer" أو "magnetometer" (لا تُعرض إلا مسوحات النوع نفسه).\n */\n@Composable\nfun SurveyArchiveBar(vm: GridScanViewModel, kind: String, modifier: Modifier = Modifier) {\n    val ui by vm.ui.collectAsStateWithLifecycle()\n    val ctx = LocalContext.current\n    val scope = rememberCoroutineScope()\n\n    var showSave by remember { mutableStateOf(false) }\n    var showArchive by remember { mutableStateOf(false) }\n    var status by remember { mutableStateOf<String?>(null) }\n    var items by remember { mutableStateOf<List<SurveyMeta>>(emptyList()) }\n    var refresh by remember { mutableIntStateOf(0) }\n    var pendingLoad by remember { mutableStateOf<SavedSurvey?>(null) }\n    var pendingDelete by remember { mutableStateOf<SurveyMeta?>(null) }\n    var pendingExport by remember { mutableStateOf<SavedSurvey?>(null) }\n\n    val hasData = ui.s1.any { row -> row.any { it.isFinite() } }\n\n    val exportLauncher = rememberLauncherForActivityResult(\n        ActivityResultContracts.CreateDocument("text/csv")\n    ) { uri ->\n        val sv = pendingExport\n        pendingExport = null\n        if (uri != null && sv != null) {\n            scope.launch {\n                val ok = withContext(Dispatchers.IO) {\n                    try {\n                        ctx.contentResolver.openOutputStream(uri)?.use { SurveyStore.writeCsv(it, sv) } != null\n                    } catch (e: Exception) {\n                        false\n                    }\n                }\n                status = if (ok) "تم تصدير CSV" else "تعذّر التصدير"\n            }\n        }\n    }\n\n    LaunchedEffect(showArchive, refresh) {\n        if (showArchive) items = withContext(Dispatchers.IO) { SurveyStore.list(ctx, kind) }\n    }\n\n    Column(modifier.fillMaxWidth(), verticalArrangement = Arrangement.spacedBy(4.dp)) {\n        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(8.dp)) {\n            FilledTonalButton(\n                onClick = { showSave = true },\n                enabled = hasData,\n                modifier = Modifier.weight(1f)\n            ) { Text("حفظ النتائج") }\n            OutlinedButton(\n                onClick = { showArchive = true },\n                modifier = Modifier.weight(1f)\n            ) { Text("المحفوظات") }\n        }\n        status?.let { Text(it, style = MaterialTheme.typography.bodySmall) }\n    }\n\n    // ---- حوار الحفظ ----\n    if (showSave) {\n        var name by remember { mutableStateOf(defaultSurveyName()) }\n        AlertDialog(\n            onDismissRequest = { showSave = false },\n            title = { Text("حفظ نتائج المسح") },\n            text = {\n                Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {\n                    OutlinedTextField(\n                        value = name, onValueChange = { name = it },\n                        singleLine = true, label = { Text("اسم المسح") }\n                    )\n                    Text(stringResource(R.string.archive_storage_place, SurveyStore.storageLabel(ctx)), style = MaterialTheme.typography.bodySmall)\n                }\n            },\n            confirmButton = {\n                TextButton(onClick = {\n                    val s1 = ui.s1\n                    val s2 = ui.s2\n                    val cfg = ui.config\n                    val nm = name.trim().ifEmpty { defaultSurveyName() }\n                    showSave = false\n                    scope.launch {\n                        val res = withContext(Dispatchers.IO) {\n                            try { SurveyStore.save(ctx, kind, nm, cfg, s1, s2) } catch (e: Exception) { null }\n                        }\n                        status = if (res != null) ctx.getString(R.string.archive_saved, SurveyStore.storageLabel(ctx), res.name) else "تعذّر الحفظ"\n                        refresh++\n                    }\n                }) { Text("حفظ") }\n            },\n            dismissButton = { TextButton(onClick = { showSave = false }) { Text("إلغاء") } }\n        )\n    }\n\n    // ---- قائمة المحفوظات (ملء الشاشة) ----\n    if (showArchive) {\n        Dialog(\n            onDismissRequest = { showArchive = false },\n            properties = DialogProperties(usePlatformDefaultWidth = false)\n        ) {\n            Surface(Modifier.fillMaxSize(), color = MaterialTheme.colorScheme.background) {\n                Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {\n                    Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {\n                        Text(\n                            "المسوحات المحفوظة",\n                            style = MaterialTheme.typography.titleMedium,\n                            fontWeight = FontWeight.Bold,\n                            modifier = Modifier.weight(1f)\n                        )\n                        TextButton(onClick = { showArchive = false }) { Text("إغلاق") }\n                    }\n                    Text(\n                        stringResource(R.string.archive_hidden_items, SurveyStore.storageLabel(ctx), items.size),\n                        style = MaterialTheme.typography.bodySmall\n                    )\n                    if (items.isEmpty()) {\n                        Text("لا توجد مسوحات محفوظة بعد.", style = MaterialTheme.typography.bodyMedium)\n                    } else {\n                        LazyColumn(\n                            Modifier.weight(1f),\n                            verticalArrangement = Arrangement.spacedBy(8.dp)\n                        ) {\n                            items(items, key = { it.file.absolutePath }) { m ->\n                                Card(Modifier.fillMaxWidth()) {\n                                    Column(Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {\n                                        Text(m.name, style = MaterialTheme.typography.labelLarge, fontWeight = FontWeight.Bold)\n                                        Text(\n                                            stringResource(R.string.archive_survey_summary, fmtSurveyDate(m.timeMs), m.lines, m.points),\n                                            style = MaterialTheme.typography.bodySmall\n                                        )\n                                        Row(horizontalArrangement = Arrangement.spacedBy(4.dp)) {\n                                            Button(onClick = {\n                                                scope.launch {\n                                                    val sv = withContext(Dispatchers.IO) { SurveyStore.load(m.file) }\n                                                    if (sv == null) {\n                                                        status = "الملف تالف أو غير مقروء"\n                                                    } else if (ui.phase == ScanPhase.Recording || ui.phase == ScanPhase.ReadyForLine) {\n                                                        pendingLoad = sv\n                                                    } else {\n                                                        vm.loadSaved(sv.config, sv.s1, sv.s2)\n                                                        showArchive = false\n                                                        status = ctx.getString(R.string.archive_opened, m.name)\n                                                    }\n                                                }\n                                            }) { Text("فتح") }\n                                            OutlinedButton(onClick = {\n                                                scope.launch {\n                                                    val sv = withContext(Dispatchers.IO) { SurveyStore.load(m.file) }\n                                                    if (sv != null) {\n                                                        pendingExport = sv\n                                                        exportLauncher.launch(m.file.nameWithoutExtension + ".csv")\n                                                    }\n                                                }\n                                            }) { Text("تصدير CSV") }\n                                            TextButton(onClick = { pendingDelete = m }) { Text("حذف") }\n                                        }\n                                    }\n                                }\n                            }\n                        }\n                    }\n                }\n            }\n        }\n    }\n\n    // ---- تأكيد الاستبدال أثناء جلسة جارية ----\n    pendingLoad?.let { sv ->\n        AlertDialog(\n            onDismissRequest = { pendingLoad = null },\n            title = { Text("استبدال الجلسة الحالية؟") },\n            text = { Text("هناك جلسة مسح جارية، وفتح المسح المحفوظ سيستبدلها.") },\n            confirmButton = {\n                TextButton(onClick = {\n                    vm.loadSaved(sv.config, sv.s1, sv.s2)\n                    pendingLoad = null\n                    showArchive = false\n                    status = ctx.getString(R.string.archive_opened, sv.meta.name)\n                }) { Text("استبدال") }\n            },\n            dismissButton = { TextButton(onClick = { pendingLoad = null }) { Text("إلغاء") } }\n        )\n    }\n\n    // ---- تأكيد الحذف ----\n    pendingDelete?.let { m ->\n        AlertDialog(\n            onDismissRequest = { pendingDelete = null },\n            title = { Text("حذف المسح؟") },\n            text = { Text(stringResource(R.string.archive_delete_confirm, m.name)) },\n            confirmButton = {\n                TextButton(onClick = {\n                    pendingDelete = null\n                    scope.launch {\n                        withContext(Dispatchers.IO) { m.file.delete() }\n                        refresh++\n                    }\n                }) { Text("حذف") }\n            },\n            dismissButton = { TextButton(onClick = { pendingDelete = null }) { Text("إلغاء") } }\n        )\n    }\n}\n', 'app/src/main/java/io/mycompany/gradiometer/bluetooth/GridScanScreen.kt': 'package io.mycompany.gradiometer.bluetooth\n\nimport androidx.compose.ui.res.stringResource\nimport io.mycompany.gradiometer.R\n\nimport android.graphics.Bitmap\nimport android.os.SystemClock\nimport androidx.activity.compose.BackHandler\nimport androidx.compose.foundation.BorderStroke\nimport androidx.compose.foundation.Canvas\nimport androidx.compose.foundation.background\nimport androidx.compose.foundation.clickable\nimport androidx.compose.foundation.layout.Box\nimport androidx.compose.foundation.layout.PaddingValues\nimport androidx.compose.runtime.mutableIntStateOf\nimport androidx.compose.ui.unit.Dp\nimport androidx.compose.ui.unit.TextUnit\nimport androidx.compose.foundation.layout.size\nimport androidx.compose.foundation.layout.width\nimport androidx.compose.foundation.layout.ExperimentalLayoutApi\nimport androidx.compose.foundation.layout.FlowRow\nimport androidx.compose.material3.Slider\nimport androidx.compose.runtime.CompositionLocalProvider\nimport androidx.compose.runtime.mutableFloatStateOf\nimport androidx.compose.ui.graphics.FilterQuality\nimport androidx.compose.ui.graphics.ImageBitmap\nimport androidx.compose.ui.graphics.asImageBitmap\nimport androidx.compose.ui.graphics.toArgb\nimport androidx.compose.ui.platform.LocalLayoutDirection\nimport androidx.compose.ui.unit.IntOffset\nimport androidx.compose.ui.unit.IntSize\nimport androidx.compose.ui.unit.LayoutDirection\nimport kotlin.math.roundToInt\nimport androidx.compose.foundation.gestures.detectTapGestures\nimport androidx.compose.foundation.layout.Arrangement\nimport androidx.compose.foundation.layout.Column\nimport androidx.compose.foundation.layout.Row\nimport androidx.compose.foundation.layout.Spacer\nimport androidx.compose.foundation.layout.aspectRatio\nimport androidx.compose.foundation.layout.fillMaxSize\nimport androidx.compose.foundation.layout.fillMaxWidth\nimport androidx.compose.foundation.layout.height\nimport androidx.compose.foundation.layout.padding\nimport androidx.compose.foundation.rememberScrollState\nimport androidx.compose.foundation.shape.RoundedCornerShape\nimport androidx.compose.foundation.verticalScroll\nimport androidx.compose.material3.Button\nimport androidx.compose.material3.Card\nimport androidx.compose.material3.CardDefaults\nimport androidx.compose.material3.ExperimentalMaterial3Api\nimport androidx.compose.material3.FilledTonalButton\nimport androidx.compose.material3.FilterChip\nimport androidx.compose.material3.HorizontalDivider\nimport androidx.compose.material3.LinearProgressIndicator\nimport androidx.compose.material3.MaterialTheme\nimport androidx.compose.material3.OutlinedButton\nimport io.mycompany.gradiometer.i18n.Text\nimport androidx.compose.material3.TextButton\nimport androidx.compose.material3.Surface\nimport androidx.compose.runtime.Composable\nimport androidx.compose.runtime.LaunchedEffect\nimport androidx.compose.runtime.getValue\nimport androidx.compose.runtime.mutableStateOf\nimport androidx.compose.runtime.remember\nimport androidx.compose.runtime.saveable.rememberSaveable\nimport androidx.compose.runtime.setValue\nimport androidx.compose.ui.Alignment\nimport androidx.compose.ui.Modifier\nimport androidx.compose.ui.draw.clip\nimport androidx.compose.ui.geometry.Offset\nimport androidx.compose.ui.geometry.Size\nimport androidx.compose.ui.graphics.Brush\nimport androidx.compose.ui.graphics.Color\nimport androidx.compose.ui.graphics.Path\nimport androidx.compose.ui.graphics.drawscope.DrawScope\nimport androidx.compose.ui.graphics.drawscope.Stroke\nimport androidx.compose.ui.graphics.lerp\nimport androidx.compose.ui.input.pointer.pointerInput\nimport androidx.compose.ui.text.font.FontFamily\nimport androidx.compose.ui.text.font.FontWeight\nimport androidx.compose.ui.unit.dp\nimport androidx.compose.ui.unit.sp\nimport androidx.lifecycle.compose.collectAsStateWithLifecycle\nimport androidx.lifecycle.viewmodel.compose.viewModel\nimport kotlinx.coroutines.flow.Flow\nimport java.util.Locale\n\n// ===================================================================== الشاشة\n\n/** حشوة مضغوطة للأزرار الصغيرة (تُستخدم أيضاً في الفحص النهائي) */\ninternal val CompactButtonPadding = PaddingValues(horizontal = 10.dp, vertical = 0.dp)\n\n/** أحجام الكتابة والأزرار مقابل الخريطة (0 = كتابة أكبر، 1 = متوسط، 2 = كتابة أصغر وخريطة أكبر) */\ninternal class Dens(\n    val btnH: Dp, val font: TextUnit, val title: TextUnit,\n    val valueFont: TextUnit, val tilePad: Dp, val swatch: Dp, val caption: Boolean,\n    val fiBig: TextUnit, val fiSmall: TextUnit, val showNote: Boolean\n)\n\ninternal fun densityOf(level: Int): Dens = when (level) {\n    0 -> Dens(44.dp, 15.sp, 18.sp, 22.sp, 8.dp, 18.dp, true, 28.sp, 15.sp, true)\n    1 -> Dens(36.dp, 13.sp, 16.sp, 20.sp, 4.dp, 14.dp, true, 28.sp, 15.sp, true)\n    else -> Dens(30.dp, 11.sp, 13.sp, 15.sp, 2.dp, 10.dp, false, 20.sp, 12.sp, false)\n}\n\n/** بطاقة إعداد: حجم الخريطة مقابل الكتابة والأزرار */\n@OptIn(ExperimentalLayoutApi::class)\n@Composable\ninternal fun DensityCard(density: Int, onDensity: (Int) -> Unit) {\n    Card(Modifier.fillMaxWidth()) {\n        Column(Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {\n            Text("حجم الخريطة مقابل الكتابة والأزرار", style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.SemiBold)\n            FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {\n                listOf(0 to "كتابة أكبر • خريطة أصغر", 1 to "متوسط", 2 to "كتابة أصغر • خريطة أكبر").forEach { (v, label) ->\n                    FilterChip(selected = density == v, onClick = { onDensity(v) }, label = { Text(label) })\n                }\n            }\n        }\n    }\n}\n\n/**\n * @param readings تدفق العينات الحيّة (مثلاً BluetoothControlViewModel.readings).\n *                 يُربط مرة واحدة بالـ ViewModel ويستمر الجمع حتى لو غادرت الشاشة.\n */\n@OptIn(ExperimentalMaterial3Api::class, ExperimentalLayoutApi::class)\n@Composable\nfun GridScanScreen(\n    readings: Flow<GradiometerReading>,\n    modifier: Modifier = Modifier,\n    vm: GridScanViewModel = viewModel(),\n    /** إن لم يكن null يُثبَّت مصدر البيانات (مثلاً الماغنومتر = حساس واحد) وتختفي أزرار اختيار المصدر */\n    fixedSource: FieldSource? = null,\n    /** عنوان اختياري يظهر أعلى الشاشة */\n    title: String? = null,\n    /** عند تثبيت المصدر (الماغنومتر): يُستدعى لتغيير الحساس السفلي من الشاشة الرئيسية أو من الإعدادات */\n    onFixedSourceChange: ((FieldSource) -> Unit)? = null\n) {\n    val ui by vm.ui.collectAsStateWithLifecycle()\n    LaunchedEffect(readings) { vm.bind(readings) }\n\n    // ---- صفحة الإعدادات (بملء الشاشة) ----\n    var showSettings by rememberSaveable { mutableStateOf(false) }\n\n    // ---- متغيرات الواجهة (تبقى هنا لتُحفظ عند التنقل بين الصفحتين) ----\n    var sourceChoice by rememberSaveable { mutableStateOf(FieldSource.Gradient) }\n    val source = fixedSource ?: sourceChoice\n    var bg by rememberSaveable { mutableStateOf(Background.GlobalMean) }\n    var view3d by rememberSaveable { mutableStateOf(false) }\n    var selected by remember(ui.s1) { mutableStateOf<Pair<Int, Int>?>(null) }\n\n    // ---- ألوان الخريطة + العمق ----\n    var palette by rememberSaveable { mutableStateOf(Palette.Thermal) }\n    var scaleMode by rememberSaveable { mutableStateOf(ScaleMode.Auto) }\n    var customLo by rememberSaveable { mutableFloatStateOf(Float.NaN) }\n    var customHi by rememberSaveable { mutableFloatStateOf(Float.NaN) }\n    var smooth by rememberSaveable { mutableStateOf(true) }\n    var density by rememberSaveable { mutableIntStateOf(1) }\n    val d = densityOf(density)\n    var shape by rememberSaveable { mutableStateOf(SourceShape.Point) }\n    var sensorH by rememberSaveable { mutableFloatStateOf(0.3f) }\n\n    // يُعاد الحساب فقط عند اكتمال خط/بدء جلسة أو تغيير خيارات التحليل\n    val analysis = remember(ui.s1, ui.s2, source, bg) { analyze(ui.s1, ui.s2, source, bg) }\n    val scale = remember(analysis, scaleMode, customLo, customHi, palette) {\n        analysis?.let { resolveScale(it, scaleMode, customLo, customHi, palette) }\n    }\n    val depth = remember(analysis, ui.config, source, shape, sensorH) {\n        analysis?.let { estimateDepth(it, ui.config, source, shape, sensorH) }\n    }\n    val heatBitmap = remember(analysis, scale, smooth, view3d) {\n        if (analysis != null && scale != null && smooth && !view3d) buildHeatBitmap(analysis, scale) else null\n    }\n\n    // زر الرجوع في النظام يغلق صفحة الإعدادات بدل الخروج من الشاشة\n    BackHandler(enabled = showSettings) { showSettings = false }\n\n    if (showSettings) {\n        ScanSettingsPage(\n            modifier = modifier,\n            ui = ui,\n            analysis = analysis,\n            fixedSource = fixedSource,\n            source = source,\n            onSource = { sourceChoice = it },\n            bg = bg,\n            onBg = { bg = it },\n            view3d = view3d,\n            onView3d = { view3d = it },\n            smooth = smooth,\n            onSmooth = { smooth = it },\n            palette = palette,\n            onPalette = { palette = it },\n            scaleMode = scaleMode,\n            onScaleMode = { scaleMode = it },\n            customLo = customLo,\n            customHi = customHi,\n            onCustomRange = { lo, hi -> customLo = lo; customHi = hi },\n            onLines = vm::setLines,\n            onPoints = vm::setPoints,\n            onLineLength = vm::setLineLength,\n            onLineSpacing = vm::setLineSpacing,\n            vm = vm,\n            onFixedSource = onFixedSourceChange,\n            shape = shape,\n            onShape = { shape = it },\n            sensorH = sensorH,\n            onSensorH = { sensorH = it },\n            depth = depth,\n            onDiscardLine = vm::discardLine,\n            onStopSession = vm::stopSession,\n            density = density,\n            onDensity = { density = it },\n            onBack = { showSettings = false }\n        )\n        return\n    }\n\n    // اختيار المصدر من بطاقات القيم الحيّة (الجراديومتر: أي بطاقة، الماغنومتر: الحساس السفلي فقط)\n    val onTileSelect: (FieldSource) -> Unit = { s ->\n        if (fixedSource == null) sourceChoice = s\n        else if (s != FieldSource.Gradient) onFixedSourceChange?.invoke(s)\n    }\n\n    Column(\n        modifier = modifier\n            .fillMaxSize()\n            .padding(horizontal = 8.dp, vertical = 4.dp),\n        verticalArrangement = Arrangement.spacedBy(6.dp)\n    ) {\n        // ---- العنوان + زر الإعدادات ----\n        Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {\n            Column(Modifier.weight(1f)) {\n                Text(\n                    title.orEmpty(),\n                    style = MaterialTheme.typography.titleMedium,\n                    fontSize = d.title,\n                    fontWeight = FontWeight.Bold,\n                    maxLines = 2\n                )\n                if (fixedSource != null) {\n                    Text(\n                        stringResource(R.string.grid_sensor_selected, sourceLabel(fixedSource)),\n                        style = MaterialTheme.typography.bodySmall,\n                        color = MaterialTheme.colorScheme.primary\n                    )\n                }\n            }\n            Spacer(Modifier.width(8.dp))\n            FilledTonalButton(\n                onClick = { showSettings = true },\n                modifier = Modifier.height(d.btnH),\n                contentPadding = CompactButtonPadding\n            ) { Text("⚙️ الإعدادات", fontSize = d.font, maxLines = 1) }\n        }\n\n        // ---- حالة الجلسة (سطر واحد) ----\n        ScanStatusLine(ui, d.font)\n\n        // ---- S1 / S2 / الفرق (حيّة) ----\n        LiveValuesRow(readings = readings, selected = source, onSelect = onTileSelect, dens = d)\n\n        // ---- الخريطة: كل المساحة المتبقية ----\n        val cfg = ui.config\n        val rows = if (ui.s1.isNotEmpty()) ui.s1.size else cfg.lines\n        val cols = if (ui.s1.isNotEmpty()) ui.s1[0].size else cfg.pointsPerLine\n\n        Box(\n            Modifier\n                .weight(1f)\n                .fillMaxWidth()\n                .clip(RoundedCornerShape(12.dp))\n                .background(MaterialTheme.colorScheme.surfaceVariant.copy(alpha = 0.3f)),\n            contentAlignment = Alignment.Center\n        ) {\n            if (view3d) {\n                Canvas(Modifier.fillMaxSize()) { drawBars3D(analysis, scale, rows, cols) }\n            } else {\n                Canvas(\n                    Modifier\n                        .fillMaxSize()\n                        .pointerInput(rows, cols) {\n                            detectTapGestures { p ->\n                                val c = (p.x / size.width * cols).toInt().coerceIn(0, cols - 1)\n                                val r = (p.y / size.height * rows).toInt().coerceIn(0, rows - 1)\n                                selected = r to c\n                            }\n                        }\n                ) {\n                    drawHeatmap2D(analysis, scale, heatBitmap, rows, cols, ui, selected)\n                }\n            }\n\n            // ---- تقدير العمق على الشاشة الرئيسية (النقر يفتح الإعدادات لتعديل شكل الهدف وارتفاع الحساس) ----\n            val dep = depth\n            if (analysis != null && dep != null) {\n                val ok = dep.depthM.isFinite()\n                val peakTxt = stringResource(R.string.grid_peak_position, analysis.peakRow + 1, analysis.peakCol + 1)\n                val depthTxt = if (ok) {\n                    stringResource(R.string.grid_depth_summary, dep.depthM, dep.minDepthM, dep.maxDepthM, peakTxt) +\n                            if (dep.warnings.isNotEmpty()) " ⚠" else ""\n                } else {\n                    stringResource(R.string.grid_depth_error, dep.warnings.firstOrNull()?.let { depthWarningText(it) }.orEmpty())\n                }\n                Text(\n                    depthTxt,\n                    fontSize = d.font,\n                    fontWeight = FontWeight.SemiBold,\n                    color = if (ok) MaterialTheme.colorScheme.onPrimaryContainer else MaterialTheme.colorScheme.error,\n                    modifier = Modifier\n                        .align(Alignment.TopCenter)\n                        .padding(6.dp)\n                        .clip(RoundedCornerShape(8.dp))\n                        .clickable { showSettings = true }\n                        .background(MaterialTheme.colorScheme.primaryContainer.copy(alpha = 0.92f))\n                        .padding(horizontal = 8.dp, vertical = 4.dp)\n                )\n            }\n\n            val sel = selected\n            val note: String? = when {\n                sel != null && !view3d -> {\n                    val r = sel.first\n                    val c = sel.second\n                    val base = stringResource(R.string.grid_line_point, r + 1, c + 1)\n\n                    if (fixedSource == null) {\n                        // وضع الجراديومتر: عرض القيمتين والفرق\n                        val s1Val = ui.s1.getOrNull(r)?.getOrNull(c) ?: Float.NaN\n                        val s2Val = ui.s2.getOrNull(r)?.getOrNull(c) ?: Float.NaN\n                        if (s1Val.isFinite()) {\n                            if (s2Val.isFinite()) {\n                                stringResource(R.string.grid_cell_both, base, s1Val, s2Val, s1Val - s2Val)\n                            } else {\n                                stringResource(R.string.grid_cell_one, base, s1Val)\n                            }\n                        } else {\n                            stringResource(R.string.grid_cell_unmeasured, base)\n                        }\n                    } else {\n                        // وضع الماغنومتر: عرض قيمة الحساس السفلي فقط\n                        val valS = if (fixedSource == FieldSource.S1)\n                            ui.s1.getOrNull(r)?.getOrNull(c) ?: Float.NaN\n                        else\n                            ui.s2.getOrNull(r)?.getOrNull(c) ?: Float.NaN\n\n                        if (valS.isFinite()) stringResource(R.string.grid_cell_single, base, valS, UNIT_LABEL) else stringResource(R.string.grid_cell_unmeasured, base)\n                    }\n                }\n                scale == null ->\n                    if (ui.phase == ScanPhase.Idle) "ابدأ جلسة لعرض الخريطة" else "لا توجد بيانات مكتملة بعد"\n                else -> null\n            }\n            if (note != null) {\n                Text(\n                    note,\n                    style = MaterialTheme.typography.bodySmall,\n                    fontWeight = FontWeight.Medium,\n                    modifier = Modifier\n                        .align(Alignment.BottomCenter)\n                        .padding(6.dp)\n                        .background(MaterialTheme.colorScheme.surface.copy(alpha = 0.75f), RoundedCornerShape(6.dp))\n                        .padding(horizontal = 8.dp, vertical = 4.dp)\n                )\n            }\n        }\n\n        // ---- شريط الألوان + أزرار المسح ----\n        scale?.let { ColorBar(it) }\n\n        ControlButtons(\n            ui = ui,\n            onStartSession = vm::startSession,\n            onStartLine = vm::startLine,\n            onFinishLine = vm::finishLine,\n            onReset = vm::resetSession,\n            dens = d\n        )\n    }\n}\n\n// ============================================================ صفحة الإعدادات\n\n/**\n * صفحة إعدادات بملء الشاشة. لا تحتفظ بأي حالة خاصة بها:\n * كل القيم تأتي من [GridScanScreen] (rememberSaveable) وتعود إليه عبر الـ callbacks.\n */\n@OptIn(ExperimentalLayoutApi::class)\n@Composable\nprivate fun ScanSettingsPage(\n    ui: GridScanUiState,\n    analysis: FieldAnalysis?,\n    fixedSource: FieldSource?,\n    source: FieldSource,\n    onSource: (FieldSource) -> Unit,\n    bg: Background,\n    onBg: (Background) -> Unit,\n    view3d: Boolean,\n    onView3d: (Boolean) -> Unit,\n    smooth: Boolean,\n    onSmooth: (Boolean) -> Unit,\n    palette: Palette,\n    onPalette: (Palette) -> Unit,\n    scaleMode: ScaleMode,\n    onScaleMode: (ScaleMode) -> Unit,\n    customLo: Float,\n    customHi: Float,\n    onCustomRange: (Float, Float) -> Unit,\n    onLines: (Int) -> Unit,\n    onPoints: (Int) -> Unit,\n    onLineLength: (Float) -> Unit,\n    onLineSpacing: (Float) -> Unit,\n    vm: GridScanViewModel,\n    onFixedSource: ((FieldSource) -> Unit)?,\n    shape: SourceShape,\n    onShape: (SourceShape) -> Unit,\n    sensorH: Float,\n    onSensorH: (Float) -> Unit,\n    depth: DepthEstimate?,\n    onDiscardLine: () -> Unit,\n    onStopSession: () -> Unit,\n    density: Int,\n    onDensity: (Int) -> Unit,\n    onBack: () -> Unit,\n    modifier: Modifier = Modifier\n) {\n    val cfg = ui.config\n    val locked = ui.phase != ScanPhase.Idle\n\n    Column(modifier.fillMaxSize()) {\n        // ---- الشريط العلوي ----\n        Surface(tonalElevation = 3.dp, modifier = Modifier.fillMaxWidth()) {\n            Row(\n                Modifier\n                    .fillMaxWidth()\n                    .padding(horizontal = 8.dp, vertical = 6.dp),\n                verticalAlignment = Alignment.CenterVertically\n            ) {\n                TextButton(onClick = onBack) { Text("← رجوع للمسح") }\n                Spacer(Modifier.weight(1f))\n                Text(\n                    "الإعدادات",\n                    style = MaterialTheme.typography.titleMedium,\n                    fontWeight = FontWeight.Bold,\n                    modifier = Modifier.padding(end = 8.dp)\n                )\n            }\n        }\n\n        Column(\n            Modifier\n                .weight(1f)\n                .verticalScroll(rememberScrollState())\n                .padding(16.dp),\n            verticalArrangement = Arrangement.spacedBy(12.dp)\n        ) {\n            // ================= 0) حفظ النتائج والمحفوظات =================\n            SurveyArchiveBar(vm, if (fixedSource != null) "magnetometer" else "gradiometer", Modifier.fillMaxWidth())\n\n            // ================= 0.1) إدارة الجلسة =================\n            Card(Modifier.fillMaxWidth()) {\n                Column(Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {\n                    Text("إدارة الجلسة", style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.SemiBold)\n                    OutlinedButton(\n                        onClick = onDiscardLine,\n                        enabled = ui.phase == ScanPhase.Recording,\n                        modifier = Modifier.fillMaxWidth()\n                    ) { Text("تجاهل الخط الحالي") }\n                    OutlinedButton(\n                        onClick = onStopSession,\n                        enabled = ui.phase == ScanPhase.ReadyForLine && ui.completedLines > 0,\n                        modifier = Modifier.fillMaxWidth()\n                    ) { Text("إيقاف الجلسة بالخطوط المكتملة") }\n                }\n            }\n\n            // ================= 0.2) حجم الخريطة مقابل الكتابة =================\n            DensityCard(density, onDensity)\n\n            // ================= 1) أبعاد مساحة المسح =================\n            Card(Modifier.fillMaxWidth()) {\n                Column(Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {\n                    Text("أبعاد مساحة المسح", style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.SemiBold)\n                    if (locked) {\n                        Text(\n                            "الجلسة بدأت — اضغط «إعادة الضبط» في الشاشة الرئيسية لتعديل الأبعاد.",\n                            style = MaterialTheme.typography.bodySmall,\n                            color = MaterialTheme.colorScheme.error\n                        )\n                    }\n\n                    Text(stringResource(R.string.grid_lines_count, cfg.lines), style = MaterialTheme.typography.bodyMedium)\n                    Slider(\n                        value = cfg.lines.toFloat(),\n                        onValueChange = { onLines(it.roundToInt()) },\n                        valueRange = 1f..200f,\n                        steps = 198,\n                        enabled = !locked\n                    )\n\n                    Text(stringResource(R.string.grid_points_per_line, cfg.pointsPerLine), style = MaterialTheme.typography.bodyMedium)\n                    Slider(\n                        value = cfg.pointsPerLine.toFloat(),\n                        onValueChange = { onPoints(it.roundToInt()) },\n                        valueRange = 2f..300f,\n                        steps = 297,\n                        enabled = !locked\n                    )\n\n                    Text(stringResource(R.string.grid_line_length, cfg.lineLengthM), style = MaterialTheme.typography.bodyMedium)\n                    Slider(\n                        value = cfg.lineLengthM,\n                        onValueChange = { onLineLength((it * 2f).roundToInt() / 2f) },\n                        valueRange = 0.5f..500f,\n                        enabled = !locked\n                    )\n\n                    Text(stringResource(R.string.grid_line_spacing, cfg.lineSpacingM), style = MaterialTheme.typography.bodyMedium)\n                    Slider(\n                        value = cfg.lineSpacingM,\n                        onValueChange = { onLineSpacing((it * 10f).roundToInt() / 10f) },\n                        valueRange = 0.1f..50f,\n                        enabled = !locked\n                    )\n\n                    HorizontalDivider()\n                    val area = cfg.lineLengthM * cfg.lines * cfg.lineSpacingM\n                    StatRow("إجمالي المساحة", stringResource(R.string.grid_total_area, area))\n                }\n            }\n\n            // ================= 2) البيانات والتحليل =================\n            Card(Modifier.fillMaxWidth()) {\n                Column(Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {\n                    Text("البيانات والتحليل", style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.SemiBold)\n\n                    Text("مصدر البيانات", style = MaterialTheme.typography.labelLarge)\n                    if (fixedSource == null) {\n                        FlowRow(\n                            horizontalArrangement = Arrangement.spacedBy(8.dp),\n                            verticalArrangement = Arrangement.spacedBy(4.dp)\n                        ) {\n                            listOf(\n                                FieldSource.S1 to "الحساس 1",\n                                FieldSource.S2 to "الحساس 2",\n                                FieldSource.Gradient to "الفرق S1−S2"\n                            ).forEach { (v, label) ->\n                                FilterChip(selected = source == v, onClick = { onSource(v) }, label = { Text(label) })\n                            }\n                        }\n                    } else if (onFixedSource != null) {\n                        Text("الحساس السفلي (مصدر الماغنومتر)", style = MaterialTheme.typography.bodySmall)\n                        FlowRow(\n                            horizontalArrangement = Arrangement.spacedBy(8.dp),\n                            verticalArrangement = Arrangement.spacedBy(4.dp)\n                        ) {\n                            listOf(\n                                FieldSource.S1 to "الحساس 1",\n                                FieldSource.S2 to "الحساس 2"\n                            ).forEach { (v, label) ->\n                                FilterChip(selected = fixedSource == v, onClick = { onFixedSource(v) }, label = { Text(label) })\n                            }\n                        }\n                    } else {\n                        Text(\n                            sourceLabel(fixedSource),\n                            style = MaterialTheme.typography.bodyMedium,\n                            fontWeight = FontWeight.Medium\n                        )\n                    }\n\n                    Text("طرح الخلفية", style = MaterialTheme.typography.labelLarge)\n                    FlowRow(\n                        horizontalArrangement = Arrangement.spacedBy(8.dp),\n                        verticalArrangement = Arrangement.spacedBy(4.dp)\n                    ) {\n                        listOf(\n                            Background.None to "بدون",\n                            Background.GlobalMean to "متوسط عام",\n                            Background.LineMean to "متوسط الخط"\n                        ).forEach { (v, label) ->\n                            FilterChip(selected = bg == v, onClick = { onBg(v) }, label = { Text(label) })\n                        }\n                    }\n                }\n            }\n\n            // ================= 3) الخريطة والألوان =================\n            Card(Modifier.fillMaxWidth()) {\n                Column(Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {\n                    Text("الخريطة والألوان", style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.SemiBold)\n\n                    Text("نمط العرض", style = MaterialTheme.typography.labelLarge)\n                    FlowRow(\n                        horizontalArrangement = Arrangement.spacedBy(8.dp),\n                        verticalArrangement = Arrangement.spacedBy(4.dp)\n                    ) {\n                        FilterChip(selected = !view3d, onClick = { onView3d(false) }, label = { Text("خريطة حرارية 2D") })\n                        FilterChip(selected = view3d, onClick = { onView3d(true) }, label = { Text("أعمدة 3D") })\n                    }\n                    if (!view3d) {\n                        FilterChip(\n                            selected = smooth,\n                            onClick = { onSmooth(!smooth) },\n                            label = { Text("تنعيم الألوان (استيفاء)") }\n                        )\n                    }\n\n                    Text("لوحة الألوان", style = MaterialTheme.typography.labelLarge)\n                    FlowRow(\n                        horizontalArrangement = Arrangement.spacedBy(8.dp),\n                        verticalArrangement = Arrangement.spacedBy(4.dp)\n                    ) {\n                        Palette.values().forEach { p ->\n                            FilterChip(selected = palette == p, onClick = { onPalette(p) }, label = { Text(p.label) })\n                        }\n                    }\n                    Canvas(\n                        Modifier\n                            .fillMaxWidth()\n                            .height(10.dp)\n                            .clip(RoundedCornerShape(5.dp))\n                    ) { drawRect(Brush.horizontalGradient(palette.stops)) }\n\n                    Text("نطاق الألوان", style = MaterialTheme.typography.labelLarge)\n                    FlowRow(\n                        horizontalArrangement = Arrangement.spacedBy(8.dp),\n                        verticalArrangement = Arrangement.spacedBy(4.dp)\n                    ) {\n                        ScaleMode.values().forEach { m ->\n                            FilterChip(\n                                selected = scaleMode == m,\n                                onClick = {\n                                    onScaleMode(m)\n                                    if (m == ScaleMode.Custom && analysis != null && customLo.isNaN()) {\n                                        onCustomRange(analysis.lo, analysis.hi)\n                                    }\n                                },\n                                label = { Text(m.label) }\n                            )\n                        }\n                    }\n                    if (scaleMode == ScaleMode.Custom && analysis != null && analysis.max - analysis.min > 1e-6f) {\n                        val lo0 = analysis.min\n                        val hi0 = analysis.max\n                        val gap = (hi0 - lo0) * 0.01f\n                        val curLo = (if (customLo.isFinite()) customLo else analysis.lo).coerceIn(lo0, hi0)\n                        val curHi = (if (customHi.isFinite()) customHi else analysis.hi).coerceIn(lo0, hi0)\n                        Text(stringResource(R.string.grid_low_color, curLo, UNIT_LABEL), style = MaterialTheme.typography.bodySmall)\n                        Slider(\n                            value = curLo,\n                            onValueChange = { onCustomRange(minOf(it, curHi - gap), curHi) },\n                            valueRange = lo0..hi0\n                        )\n                        Text(stringResource(R.string.grid_high_color, curHi, UNIT_LABEL), style = MaterialTheme.typography.bodySmall)\n                        Slider(\n                            value = curHi,\n                            onValueChange = { onCustomRange(curLo, maxOf(it, curLo + gap)) },\n                            valueRange = lo0..hi0\n                        )\n                        TextButton(onClick = {\n                            onCustomRange(Float.NaN, Float.NaN); onScaleMode(ScaleMode.Auto)\n                        }) { Text("إعادة إلى التلقائي") }\n                    }\n                }\n            }\n\n            // ================= 4) التحليل وتقدير العمق =================\n            if (analysis != null) {\n                AnalysisCard(\n                    a = analysis, cfg = cfg, depth = depth,\n                    shape = shape, onShape = onShape,\n                    sensorH = sensorH, onSensorH = onSensorH\n                )\n            }\n\n            Spacer(Modifier.height(16.dp))\n        }\n    }\n}\n\n// ================================================================= أزرار التحكم\n\n@Composable\nprivate fun ControlButtons(\n    ui: GridScanUiState,\n    onStartSession: () -> Unit,\n    onStartLine: () -> Unit,\n    onFinishLine: () -> Unit,\n    onReset: () -> Unit,\n    dens: Dens\n) {\n    val phase = ui.phase\n    val btn = Modifier.height(dens.btnH)\n    Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {\n        Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {\n            Button(\n                onClick = onStartSession,\n                enabled = phase == ScanPhase.Idle || phase == ScanPhase.Finished,\n                modifier = btn.weight(1f),\n                contentPadding = CompactButtonPadding\n            ) { Text("بدء الجلسة", fontSize = dens.font, maxLines = 1) }\n\n            FilledTonalButton(\n                onClick = onStartLine,\n                enabled = phase == ScanPhase.ReadyForLine,\n                modifier = btn.weight(1f),\n                contentPadding = CompactButtonPadding\n            ) { Text("بدء تسجيل خط", fontSize = dens.font, maxLines = 1) }\n        }\n        Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {\n            FilledTonalButton(\n                onClick = onFinishLine,\n                enabled = phase == ScanPhase.Recording,\n                modifier = btn.weight(1f),\n                contentPadding = CompactButtonPadding\n            ) { Text("إنهاء الخط", fontSize = dens.font, maxLines = 1) }\n\n            OutlinedButton(\n                onClick = onReset,\n                enabled = phase != ScanPhase.Idle,\n                modifier = btn.weight(1f),\n                contentPadding = CompactButtonPadding\n            ) { Text("إعادة الضبط", fontSize = dens.font, maxLines = 1) }\n        }\n    }\n}\n\n/** سطر حالة مضغوط (بدل البطاقة): المرحلة + اتجاه المشي + شريط التقدم + رسالة الخطأ */\n@Composable\nprivate fun ScanStatusLine(ui: GridScanUiState, fontSize: TextUnit) {\n    val c = ui.config\n    val arrow = if (!c.zigzag || ui.currentLine % 2 == 0) "من اليسار ➜" else "من اليمين ⬅"\n    Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {\n        Text(\n            when (ui.phase) {\n                ScanPhase.Idle -> "جاهز — اضغط «بدء الجلسة»"\n                ScanPhase.ReadyForLine -> stringResource(R.string.grid_ready_line_status, ui.currentLine + 1, c.lines, arrow)\n                ScanPhase.Recording -> stringResource(R.string.grid_recording_status, ui.currentLine + 1, ui.lineSamples, arrow)\n                ScanPhase.Finished -> stringResource(R.string.grid_finished_status, ui.completedLines)\n            },\n            style = MaterialTheme.typography.bodyMedium,\n            fontSize = fontSize,\n            fontWeight = FontWeight.SemiBold\n        )\n        if (ui.phase != ScanPhase.Idle) {\n            LinearProgressIndicator(\n                progress = { if (c.lines > 0) ui.completedLines / c.lines.toFloat() else 0f },\n                modifier = Modifier.fillMaxWidth()\n            )\n        }\n        ui.message?.let {\n            Text(it, color = MaterialTheme.colorScheme.error, style = MaterialTheme.typography.bodySmall)\n        }\n    }\n}\n\n// ============================================================== القيم الحيّة (نفس تصميم البحث الحي)\n\nprivate val GsSensor1Color = Color(0xFF1E88E5)\nprivate val GsSensor2Color = Color(0xFFE53935)\nprivate val GsDiffColor = Color(0xFF8E24AA)\n\n/**\n * S1 / S2 / S1−S2 مباشرة من تدفق العينات. تُحدَّث كل ~150ms فقط، وهذا المكوّن وحده يُعاد رسمه\n * (لا يؤثر على الخريطة). النقر على البطاقة يختار المصدر المعروض.\n */\n@Composable\nprivate fun LiveValuesRow(\n    readings: Flow<GradiometerReading>,\n    selected: FieldSource,\n    onSelect: (FieldSource) -> Unit,\n    dens: Dens,\n    modifier: Modifier = Modifier\n) {\n    var v1 by remember { mutableStateOf<Float?>(null) }\n    var v2 by remember { mutableStateOf<Float?>(null) }\n    LaunchedEffect(readings) {\n        var last = 0L\n        readings.collect { r ->\n            val now = SystemClock.elapsedRealtime()\n            if (now - last >= 150L) {\n                last = now\n                v1 = r.values.getOrNull(0)?.let { (it * VALUE_SCALE).toFloat() }\n                v2 = r.values.getOrNull(1)?.let { (it * VALUE_SCALE).toFloat() }\n            }\n        }\n    }\n    val a = v1\n    val b = v2\n    val d = if (a != null && b != null) a - b else null\n\n    Row(modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(8.dp)) {\n        LiveValueTile("S1", a, GsSensor1Color, selected == FieldSource.S1,\n            { onSelect(FieldSource.S1) }, dens, Modifier.weight(1f))\n        LiveValueTile("S2", b, GsSensor2Color, selected == FieldSource.S2,\n            { onSelect(FieldSource.S2) }, dens, Modifier.weight(1f))\n        LiveValueTile("S1−S2", d, GsDiffColor, selected == FieldSource.Gradient,\n            { onSelect(FieldSource.Gradient) }, dens, Modifier.weight(1f))\n    }\n}\n\n@Composable\nprivate fun LiveValueTile(\n    label: String, value: Float?, color: Color,\n    selected: Boolean, onClick: () -> Unit, dens: Dens, modifier: Modifier = Modifier\n) {\n    Card(\n        modifier = modifier.clickable(onClick = onClick),\n        border = if (selected) BorderStroke(2.dp, MaterialTheme.colorScheme.primary) else null\n    ) {\n        Column(Modifier.padding(horizontal = 10.dp, vertical = dens.tilePad)) {\n            Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {\n                Text(label, style = MaterialTheme.typography.labelLarge, fontWeight = FontWeight.Bold, modifier = Modifier.weight(1f))\n                Box(\n                    Modifier\n                        .size(dens.swatch)\n                        .clip(RoundedCornerShape(4.dp))\n                        .background(color)\n                )\n            }\n            Text(\n                if (value != null && value.isFinite()) value.f(1) else "—",\n                fontSize = dens.valueFont,\n                fontFamily = FontFamily.Monospace,\n                fontWeight = FontWeight.Bold,\n                maxLines = 1\n            )\n            if (dens.caption) Text("مباشر", fontSize = 10.sp, color = MaterialTheme.colorScheme.onSurfaceVariant)\n        }\n    }\n}\n\n// ============================================================== بطاقة التحليل\n\n@OptIn(ExperimentalLayoutApi::class)\n@Composable\nprivate fun AnalysisCard(\n    a: FieldAnalysis,\n    cfg: GridConfig,\n    depth: DepthEstimate?,\n    shape: SourceShape,\n    onShape: (SourceShape) -> Unit,\n    sensorH: Float,\n    onSensorH: (Float) -> Unit\n) {\n    // موضع النقطة بالمتر: العمود يمتد على طول الخط، والصف = رقم الخط × التباعد\n    fun xM(col: Float) = col / (cfg.pointsPerLine - 1).coerceAtLeast(1) * cfg.lineLengthM\n    fun yM(row: Float) = row * cfg.lineSpacingM\n    val d = depth?.takeIf { it.depthM.isFinite() }\n\n    Card(Modifier.fillMaxWidth()) {\n        Column(Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {\n            Text("تفاصيل التحليل", style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.SemiBold)\n            HorizontalDivider()\n\n            // ---- ملخص الهدف: الإحداثيات + العمق ----\n            Card(\n                Modifier.fillMaxWidth(),\n                colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.primaryContainer)\n            ) {\n                Column(Modifier.padding(10.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {\n                    Text("الهدف المقدَّر", style = MaterialTheme.typography.labelLarge, fontWeight = FontWeight.Bold)\n                    StatRow("الذروة (x , y)", stringResource(R.string.grid_peak_coordinates, xM(a.peakCol.toFloat()), yM(a.peakRow.toFloat())))\n                    StatRow("المركز (x , y)", stringResource(R.string.grid_centroid_coordinates, xM(a.centroidCol), yM(a.centroidRow)))\n                    StatRow("العمق المقدَّر", if (d != null) stringResource(R.string.grid_depth_value, d.depthM) else "—")\n                }\n            }\n\n            HorizontalDivider()\n            Text("الذروة (Peak)", style = MaterialTheme.typography.labelLarge, color = MaterialTheme.colorScheme.primary)\n            StatRow("القيمة", stringResource(R.string.grid_peak_value, a.peakValue, UNIT_LABEL))\n            StatRow("الموضع", stringResource(R.string.grid_position, a.peakRow + 1, a.peakCol + 1))\n            StatRow("الإحداثي", stringResource(R.string.grid_peak_coordinates, xM(a.peakCol.toFloat()), yM(a.peakRow.toFloat())))\n\n            HorizontalDivider()\n            Text("المركز المقدَّر (Centroid)", style = MaterialTheme.typography.labelLarge, color = MaterialTheme.colorScheme.primary)\n            StatRow("الموضع", stringResource(R.string.grid_centroid_position, a.centroidRow + 1f, a.centroidCol + 1f))\n            StatRow("الإحداثي", stringResource(R.string.grid_centroid_coordinates, xM(a.centroidCol), yM(a.centroidRow)))\n\n            HorizontalDivider()\n            Text("تقدير العمق (Depth)", style = MaterialTheme.typography.labelLarge, color = MaterialTheme.colorScheme.primary)\n            Text("شكل الهدف", style = MaterialTheme.typography.bodySmall)\n            FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp)) {\n                SourceShape.values().forEach { s ->\n                    FilterChip(selected = shape == s, onClick = { onShape(s) }, label = { Text(s.label) })\n                }\n            }\n            Text(stringResource(R.string.grid_sensor_height, sensorH), style = MaterialTheme.typography.bodySmall)\n            Slider(\n                value = sensorH,\n                onValueChange = { onSensorH((it * 20f).roundToInt() / 20f) },\n                valueRange = 0f..2f\n            )\n            if (d != null) {\n                d.parts.forEach { StatRow(depthPartLabel(it), stringResource(R.string.grid_distance_value, it.distanceM)) }\n                StatRow("المسافة حساس ← مركز الهدف", stringResource(R.string.grid_distance_value, d.distanceM))\n                StatRow("العمق تحت السطح", stringResource(R.string.grid_depth_value, d.depthM))\n                StatRow("المدى", stringResource(R.string.grid_depth_range, d.minDepthM, d.maxDepthM))\n                StatRow("أُسّ التناقص N", d.exponent.f(0))\n            }\n            depth?.warnings.orEmpty().forEach { warning ->\n                Text(depthWarningText(warning), style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)\n            }\n            Text(\n                "تقدير تقريبي (عادة ±30%): يفترض هدفاً معزولاً وخلفية مطروحة جيداً.",\n                style = MaterialTheme.typography.bodySmall,\n                color = MaterialTheme.colorScheme.onSurfaceVariant\n            )\n\n            HorizontalDivider()\n            Text("الإحصاءات", style = MaterialTheme.typography.labelLarge, color = MaterialTheme.colorScheme.primary)\n            StatRow("الأدنى / الأعلى", stringResource(R.string.grid_depth_range, a.min, a.max))\n            StatRow("المتوسط", a.mean.f(2))\n            StatRow("الانحراف المعياري", a.std.f(2))\n            StatRow("مدى الألوان (lo…hi)", stringResource(R.string.grid_statistics_range, a.lo, a.hi, UNIT_LABEL))\n        }\n    }\n}\n\n@Composable\nprivate fun StatRow(label: String, value: String) {\n    Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {\n        Text(label, style = MaterialTheme.typography.bodyMedium, color = MaterialTheme.colorScheme.onSurfaceVariant)\n        Text(value, style = MaterialTheme.typography.bodyMedium, fontFamily = FontFamily.Monospace, fontWeight = FontWeight.Medium)\n    }\n}\n\n@Composable\ninternal fun ColorBar(sc: ColorScale) {\n    Column {\n        Canvas(\n            Modifier\n                .fillMaxWidth()\n                .height(14.dp)\n                .clip(RoundedCornerShape(6.dp))\n        ) {\n            drawRect(Brush.horizontalGradient(sc.palette.stops))\n            if (sc.lo < 0f && sc.hi > 0f) { // علامة الصفر\n                val x = (-sc.lo / (sc.hi - sc.lo)) * size.width\n                drawLine(Color.Black, Offset(x, 0f), Offset(x, size.height), 4f)\n                drawLine(Color.White, Offset(x, 0f), Offset(x, size.height), 2f)\n            }\n        }\n        Spacer(Modifier.height(2.dp))\n        // التدرج يُرسم يسار←يمين دائماً، لذا نثبّت اتجاه الأرقام حتى في واجهة RTL\n        CompositionLocalProvider(LocalLayoutDirection provides LayoutDirection.Ltr) {\n            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {\n                Text(sc.lo.f(1), fontSize = 11.sp, fontFamily = FontFamily.Monospace)\n                Text(UNIT_LABEL, fontSize = 11.sp, color = MaterialTheme.colorScheme.onSurfaceVariant)\n                Text(sc.hi.f(1), fontSize = 11.sp, fontFamily = FontFamily.Monospace)\n            }\n        }\n    }\n}\n\n// ============================================================== الرسم (2D)\n\ninternal fun DrawScope.drawHeatmap2D(\n    a: FieldAnalysis?,\n    sc: ColorScale?, bmp: ImageBitmap?,\n    rows: Int, cols: Int,\n    ui: GridScanUiState,\n    selected: Pair<Int, Int>?\n) {\n    val cw = size.width / cols\n    val ch = size.height / rows\n    val empty = Color(0xFF2B2B2B)\n\n    if (bmp != null) { // وضع التنعيم: صورة صغيرة (cols×rows) تُكبَّر باستيفاء ثنائي الخطية\n        drawImage(\n            image = bmp,\n            srcOffset = IntOffset.Zero,\n            srcSize = IntSize(bmp.width, bmp.height),\n            dstOffset = IntOffset.Zero,\n            dstSize = IntSize(size.width.toInt(), size.height.toInt()),\n            filterQuality = FilterQuality.High\n        )\n    } else for (r in 0 until rows) for (c in 0 until cols) {\n        val v = a?.matrix?.getOrNull(r)?.getOrNull(c)\n        val color = if (sc != null && v != null && v.isFinite()) sc.color(v) else empty\n        // +0.5 لتفادي خطوط شعرية بين المربعات\n        drawRect(color, Offset(c * cw, r * ch), Size(cw + 0.5f, ch + 0.5f))\n    }\n\n    // إبراز الخط الحالي\n    if (ui.phase == ScanPhase.ReadyForLine || ui.phase == ScanPhase.Recording) {\n        drawRect(\n            color = if (ui.phase == ScanPhase.Recording) Color.White else Color.White.copy(alpha = 0.6f),\n            topLeft = Offset(0f, ui.currentLine * ch),\n            size = Size(size.width, ch),\n            style = Stroke(width = 3f)\n        )\n    }\n\n    // المربع المحدد\n    selected?.let { (r, c) ->\n        drawRect(Color.Black, Offset(c * cw, r * ch), Size(cw, ch), style = Stroke(5f))\n        drawRect(Color.White, Offset(c * cw, r * ch), Size(cw, ch), style = Stroke(2.5f))\n    }\n\n    if (a != null) {\n        // الذروة: حلقة\n        val pc = Offset((a.peakCol + 0.5f) * cw, (a.peakRow + 0.5f) * ch)\n        val rad = minOf(cw, ch) * 0.8f\n        drawCircle(Color.Black, rad, pc, style = Stroke(5f))\n        drawCircle(Color.White, rad, pc, style = Stroke(2.5f))\n\n        // المركز: علامة +\n        val cc = Offset((a.centroidCol + 0.5f) * cw, (a.centroidRow + 0.5f) * ch)\n        val arm = minOf(cw, ch) * 1.2f\n        for ((col, w) in listOf(Color.Black to 6f, Color.White to 3f)) {\n            drawLine(col, Offset(cc.x - arm, cc.y), Offset(cc.x + arm, cc.y), w)\n            drawLine(col, Offset(cc.x, cc.y - arm), Offset(cc.x, cc.y + arm), w)\n        }\n    }\n}\n\n// ============================================================== الرسم (3D)\n\nprivate const val COS30 = 0.866f\n\n/** عرض أيزومتري: كل خلية عمود ارتفاعه يتناسب مع القيمة المُطبَّعة (الرسم من الخلف للأمام). */\ninternal fun DrawScope.drawBars3D(a: FieldAnalysis?, cs: ColorScale?, rows: Int, cols: Int) {\n    val hMax = maxOf(rows, cols) * 0.35f\n\n    val minX = -rows * COS30\n    val maxX = cols * COS30\n    val minY = -hMax\n    val maxY = (rows + cols) * 0.5f\n    val sc = minOf(size.width / (maxX - minX), size.height / (maxY - minY)) * 0.95f\n    val ox = -minX * sc + (size.width - (maxX - minX) * sc) / 2f\n    val oy = -minY * sc + (size.height - (maxY - minY) * sc) / 2f\n\n    fun pt(x: Float, y: Float, z: Float) =\n        Offset(ox + (x - y) * COS30 * sc, oy + ((x + y) * 0.5f - z) * sc)\n\n    fun poly(color: Color, p0: Offset, p1: Offset, p2: Offset, p3: Offset) {\n        val path = Path().apply {\n            moveTo(p0.x, p0.y); lineTo(p1.x, p1.y); lineTo(p2.x, p2.y); lineTo(p3.x, p3.y); close()\n        }\n        drawPath(path, color)\n    }\n\n    for (d in 0..(rows + cols - 2)) {\n        for (r in maxOf(0, d - cols + 1)..minOf(rows - 1, d)) {\n            val c = d - r\n            val v = a?.matrix?.getOrNull(r)?.getOrNull(c)\n            val valid = a != null && cs != null && v != null && v.isFinite()\n            val t = if (valid) cs!!.norm(v!!) else 0f\n            val z = t * hMax\n            val top = if (valid) paletteColor(cs!!.palette, t) else Color(0xFF3A3A3A)\n            val side = lerp(top, Color.Black, 0.35f)\n            val side2 = lerp(top, Color.Black, 0.2f)\n            val x0 = c.toFloat(); val x1 = x0 + 1f\n            val y0 = r.toFloat(); val y1 = y0 + 1f\n\n            if (z > 0.01f) {\n                poly(side, pt(x1, y0, z), pt(x1, y1, z), pt(x1, y1, 0f), pt(x1, y0, 0f)) // الوجه الأيمن\n                poly(side2, pt(x0, y1, z), pt(x1, y1, z), pt(x1, y1, 0f), pt(x0, y1, 0f)) // الوجه الأمامي\n            }\n            poly(top, pt(x0, y0, z), pt(x1, y0, z), pt(x1, y1, z), pt(x0, y1, z))\n        }\n    }\n}\n\n// ===================================================================== ألوان (الصورة المنعّمة)\n\n/** صورة بحجم الشبكة (عمود = بكسل) تُلوَّن وفق النطاق الحالي؛ الخلايا غير المقاسة رمادية */\ninternal fun buildHeatBitmap(a: FieldAnalysis, sc: ColorScale): ImageBitmap? {\n    val rows = a.matrix.size\n    val cols = if (rows > 0) a.matrix[0].size else 0\n    if (rows < 1 || cols < 1) return null\n    val empty = Color(0xFF2B2B2B).toArgb()\n    val px = IntArray(rows * cols)\n    for (r in 0 until rows) for (c in 0 until cols) {\n        val v = a.matrix[r][c]\n        px[r * cols + c] = if (v.isFinite()) sc.color(v).toArgb() else empty\n    }\n    val bmp = Bitmap.createBitmap(cols, rows, Bitmap.Config.ARGB_8888)\n    bmp.setPixels(px, 0, cols, 0, 0, cols, rows)\n    return bmp.asImageBitmap()\n}\n\nprivate fun sourceLabel(s: FieldSource): String = when (s) {\n    FieldSource.S1 -> "الحساس 1"\n    FieldSource.S2 -> "الحساس 2"\n    FieldSource.Gradient -> "الفرق S1−S2"\n}\n\nprivate fun Float.f(digits: Int = 2): String = String.format(Locale.US, "%.${digits}f", this)\n', 'app/src/main/java/io/mycompany/gradiometer/bluetooth/GradiometerDataScreen.kt': 'package io.mycompany.gradiometer.bluetooth\n\nimport androidx.compose.runtime.Composable\nimport androidx.compose.ui.Modifier\nimport androidx.lifecycle.viewmodel.compose.viewModel\nimport kotlinx.coroutines.flow.Flow\n\n/**\n * تبويب 2: الجراديومتر — تجميع البيانات.\n * مسح شبكي بالحساسين معاً: الحساس 1 / الحساس 2 / الفرق S1−S2، مع الخريطة والتحليل.\n * له ViewModel مستقل (key = "gradiometer") فلا تختلط جلسته بجلسة الماغنومتر.\n */\n@Composable\nfun GradiometerDataScreen(\n    readings: Flow<GradiometerReading>,\n    modifier: Modifier = Modifier,\n    vm: GridScanViewModel = viewModel<GridScanViewModel>(key = "gradiometer")\n) {\n    GridScanScreen(\n        readings = readings,\n        modifier = modifier,\n        vm = vm,\n        fixedSource = null,\n        title = "الجراديومتر — تجميع البيانات (الحساس 1 + الحساس 2)"\n    )\n}\n', 'app/src/main/java/io/mycompany/gradiometer/bluetooth/MagnetometerDataScreen.kt': 'package io.mycompany.gradiometer.bluetooth\n\nimport androidx.compose.runtime.Composable\nimport androidx.compose.runtime.getValue\nimport androidx.compose.runtime.mutableIntStateOf\nimport androidx.compose.runtime.saveable.rememberSaveable\nimport androidx.compose.runtime.setValue\nimport androidx.compose.ui.Modifier\nimport androidx.lifecycle.viewmodel.compose.viewModel\nimport kotlinx.coroutines.flow.Flow\n\n/**\n * تبويب 3: الماغنومتر — تجميع البيانات.\n * نفس محرك المسح الشبكي لكن بمصدر واحد ثابت: الحساس السفلي فقط (بلا فرق ولا حساس ثانٍ).\n * له ViewModel مستقل (key = "magnetometer").\n *\n * الشاشة نظيفة: اختيار الحساس السفلي صار في صفحة الإعدادات ⚙️ (ويظهر المختار تحت العنوان،\n * ويمكن تبديله بالنقر على بطاقة S1 أو S2 في الأعلى). الحالة محفوظة هنا فلا تضيع عند التنقل.\n */\n@Composable\nfun MagnetometerDataScreen(\n    readings: Flow<GradiometerReading>,\n    modifier: Modifier = Modifier,\n    vm: GridScanViewModel = viewModel<GridScanViewModel>(key = "magnetometer")\n) {\n    // 1 = الحساس 1 (أول قيمة)، 2 = الحساس 2 (ثاني قيمة)\n    var lower by rememberSaveable { mutableIntStateOf(1) }\n\n    GridScanScreen(\n        readings = readings,\n        modifier = modifier,\n        vm = vm,\n        fixedSource = if (lower == 1) FieldSource.S1 else FieldSource.S2,\n        title = "الماغنومتر — تجميع البيانات (الحساس السفلي فقط)",\n        onFixedSourceChange = { lower = if (it == FieldSource.S2) 2 else 1 }\n    )\n}\n', 'app/src/main/java/io/mycompany/gradiometer/community/CircuitPost.kt': 'package io.mycompany.gradiometer.community\n\nimport android.net.Uri\n\n/** تصنيف الاختراع/الدائرة (يُستخدم للتصفية في القائمة). */\nenum class CircuitCategory(val label: String) {\n    ESP32("ESP32"),\n    MAGNETOMETER("ماغنومتر"),\n    GRADIOMETER("جراديومتر"),\n    OTHER("أخرى")\n}\n\n/**\n * مشاركة منشورة. الحقول مطابقة لوثيقة Firestore المستقبلية:\n * imagePath مسار محلي الآن، ويصير رابط Firebase Storage لاحقاً.\n */\ndata class CircuitPost(\n    val id: String,\n    val title: String,\n    val description: String,\n    val author: String,\n    /** معرّف ثابت للكاتب (لا الاسم المعروض) يُستعمل للحظر والملكية؛ يصير uid في Firebase Auth لاحقاً */\n    val authorId: String,\n    val category: CircuitCategory,\n    val components: List<String>,\n    val imagePath: String?,\n    val createdAtMs: Long,\n    val likes: Int = 0,\n    val likedByMe: Boolean = false\n)\n\n/** ما يُدخله المستخدم في النموذج قبل النشر. */\nclass NewCircuit(\n    val title: String,\n    val description: String,\n    val author: String,\n    val category: CircuitCategory,\n    val components: List<String>,\n    val imageUri: Uri?\n)\n', 'app/src/main/java/io/mycompany/gradiometer/community/SafetyModels.kt': 'package io.mycompany.gradiometer.community\n\n/** أسباب الإبلاغ المعروضة للمستخدم. */\nenum class ReportReason(val label: String) {\n    SPAM("محتوى مزعج أو إعلانات"),\n    INAPPROPRIATE("محتوى جنسي أو مسيء"),\n    DANGEROUS("محتوى خطِر أو غير قانوني (أسلحة، متفجرات، إيذاء)"),\n    HARASSMENT("تحرّش أو كراهية أو تنمّر"),\n    COPYRIGHT("انتهاك حقوق ملكية"),\n    OTHER("سبب آخر")\n}\n\nclass BlockedUser(val id: String, val name: String)\n\n/** حالة الأمان الخاصة بهذا الجهاز/المستخدم. */\nclass SafetyState(\n    val userId: String = "",\n    val termsAccepted: Boolean = false,\n    val blocked: List<BlockedUser> = emptyList(),\n    val hiddenPostIds: Set<String> = emptySet()\n)\n\n/**\n * سجل بلاغ. يُحفظ محلياً الآن (community_reports.json)،\n * ويُرفع لاحقاً إلى مجموعة Firestore باسم reports ليراجعها المشرف.\n */\nclass ReportRecord(\n    val id: String,\n    val postId: String,\n    val authorId: String,\n    val reason: ReportReason,\n    val details: String,\n    val createdAtMs: Long\n)\n', 'app/src/main/java/io/mycompany/gradiometer/community/ContentFilter.kt': 'package io.mycompany.gradiometer.community\n\nimport java.util.Locale\n\n/**\n * خط دفاع أول على الجهاز قبل النشر: حدود الأطوال + قائمة عبارات ممنوعة واضحة.\n * ليس بديلاً عن الإشراف: عند ربط السحابة يجب تكرار الفحص في الخادم (Cloud Functions)\n * وإبقاء القائمة محدَّثة من مصدر بعيد (Remote Config).\n */\nobject ContentFilter {\n    const val MAX_TITLE = 80\n    const val MAX_DESCRIPTION = 2000\n    const val MAX_COMPONENTS_TEXT = 600\n    const val MAX_AUTHOR = 40\n\n    private val banned = listOf(\n        "porn", "nudes", "sex video", "child porn",\n        "bomb making", "build a bomb", "make a bomb", "pipe bomb", "kill yourself",\n        "سكس", "إباحي", "اباحي",\n        "عبوة ناسفة", "صناعة قنبلة", "صنع قنبلة", "صنع متفجرات", "اقتل نفسك"\n    )\n\n    /** true إن كانت كل النصوص خالية من العبارات الممنوعة. */\n    fun isAllowed(vararg texts: String): Boolean {\n        val all = texts.joinToString(" ").lowercase(Locale.ROOT)\n        return banned.none { all.contains(it) }\n    }\n}\n', 'app/src/main/java/io/mycompany/gradiometer/community/ImageUtils.kt': 'package io.mycompany.gradiometer.community\n\nimport android.graphics.Bitmap\nimport android.graphics.BitmapFactory\nimport android.graphics.Canvas\nimport android.graphics.Color\nimport android.graphics.Matrix\nimport android.media.ExifInterface\nimport java.io.InputStream\nimport kotlin.math.max\n\n/**\n * يفك ترميز صورة بحجم مناسب للعرض بلا مكتبات خارجية:\n * تصغير بـ inSampleSize + تصحيح دوران EXIF + تسطيح الشفافية على خلفية بيضاء\n * (مهم لمخططات PNG الشفافة حتى لا تصير سوداء عند الحفظ كـ JPEG).\n * [open] تُستدعى أكثر من مرة (قياس، فك ترميز، قراءة EXIF) لذا تفتح مجرى جديداً كل مرة.\n */\ninternal fun decodeSampled(open: () -> InputStream?, maxPx: Int): Bitmap? {\n    return try {\n        val bounds = BitmapFactory.Options().apply { inJustDecodeBounds = true }\n        open()?.use { BitmapFactory.decodeStream(it, null, bounds) }\n        if (bounds.outWidth <= 0 || bounds.outHeight <= 0) return null\n\n        var sample = 1\n        while (max(bounds.outWidth, bounds.outHeight) / sample > maxPx) sample *= 2\n\n        val opts = BitmapFactory.Options().apply { inSampleSize = sample }\n        val raw = open()?.use { BitmapFactory.decodeStream(it, null, opts) } ?: return null\n\n        var bmp = raw\n        val degrees = open()?.use { exifDegrees(it) } ?: 0\n        if (degrees != 0) {\n            val m = Matrix().apply { postRotate(degrees.toFloat()) }\n            bmp = Bitmap.createBitmap(raw, 0, 0, raw.width, raw.height, m, true)\n            if (bmp !== raw) raw.recycle()\n        }\n        if (bmp.hasAlpha()) {\n            val flat = Bitmap.createBitmap(bmp.width, bmp.height, Bitmap.Config.ARGB_8888)\n            Canvas(flat).apply {\n                drawColor(Color.WHITE)\n                drawBitmap(bmp, 0f, 0f, null)\n            }\n            bmp.recycle()\n            bmp = flat\n        }\n        bmp\n    } catch (e: Exception) {\n        null\n    } catch (e: OutOfMemoryError) {\n        null\n    }\n}\n\nprivate fun exifDegrees(input: InputStream): Int = try {\n    when (ExifInterface(input).getAttributeInt(ExifInterface.TAG_ORIENTATION, ExifInterface.ORIENTATION_NORMAL)) {\n        ExifInterface.ORIENTATION_ROTATE_90 -> 90\n        ExifInterface.ORIENTATION_ROTATE_180 -> 180\n        ExifInterface.ORIENTATION_ROTATE_270 -> 270\n        else -> 0\n    }\n} catch (e: Exception) {\n    0\n}\n', 'app/src/main/java/io/mycompany/gradiometer/community/CommunityRepository.kt': 'package io.mycompany.gradiometer.community\n\nimport android.content.Context\nimport android.graphics.Bitmap\nimport android.net.Uri\nimport kotlinx.coroutines.Dispatchers\nimport kotlinx.coroutines.flow.Flow\nimport kotlinx.coroutines.flow.MutableStateFlow\nimport kotlinx.coroutines.flow.asStateFlow\nimport kotlinx.coroutines.sync.Mutex\nimport kotlinx.coroutines.sync.withLock\nimport kotlinx.coroutines.withContext\nimport org.json.JSONArray\nimport org.json.JSONObject\nimport java.io.File\nimport java.io.FileOutputStream\nimport java.util.UUID\n\n/**\n * طبقة البيانات خلف واجهة واحدة. الشاشة والـ ViewModel لا يعرفان أين تُخزَّن المنشورات.\n * التنفيذ المستعمل الآن: FirestoreCommunityRepository (سحابي). LocalCommunityRepository بقي للاختبار دون اتصال.\n * (الخطوات أدناه كانت خطة الانتقال وقد نُفِّذت.)\n *\n * للانتقال إلى Firebase لاحقاً (بدون لمس الواجهة):\n *  1) أضف إضافة google-services + تبعيات firebase-firestore و firebase-storage و firebase-auth (عبر firebase-bom).\n *  2) أنشئ FirestoreCommunityRepository : CommunityRepository:\n *       - posts  = callbackFlow { collection("circuits").orderBy("createdAtMs", DESCENDING).addSnapshotListener {...} }\n *       - add    = ارفع الصورة إلى Storage ثم أضف الوثيقة (imagePath = downloadUrl، authorId = auth.uid)\n *       - report = أضف وثيقة إلى مجموعة reports (لوحة/وظيفة تنبّه المشرف، وتُخفي المنشور تلقائياً بعد عدد بلاغات)\n *       - blocked/hidden = خزّنها في وثيقة المستخدم users/{uid} لتتزامن بين أجهزته\n *       - toggleLike = معاملة transaction على عدّاد likes (ويُفضّل مجموعة فرعية لمنع التكرار لكل مستخدم)\n *  3) قواعد Firestore: اسمح بالكتابة للمستخدم المسجّل فقط، والحذف لصاحب المنشور فقط.\n *  4) استبدل LocalCommunityRepository في CommunityViewModel.\n *  5) اعرض الصور البعيدة بمكتبة Coil (AsyncImage) بدل rememberBitmap.\n *  6) (سياسة Google Play للمحتوى الذي ينشئه المستخدمون) يجب مراجعة البلاغات والتصرف بها في وقت معقول،\n *     وتوفير رابط سياسة الخصوصية، وإن أنشأت حسابات فيجب إتاحة حذف الحساب من داخل التطبيق ومن الويب.\n */\ninterface CommunityRepository {\n    val posts: Flow<List<CircuitPost>>\n    val safety: Flow<SafetyState>\n    suspend fun refresh()\n    suspend fun add(draft: NewCircuit)\n    suspend fun toggleLike(id: String)\n    suspend fun deleteOwn(id: String)\n\n    // ---- الأمان والإشراف\n    suspend fun acceptTerms()\n    suspend fun report(post: CircuitPost, reason: ReportReason, details: String)\n    suspend fun blockUser(authorId: String, name: String)\n    suspend fun unblockUser(authorId: String)\n    suspend fun hidePost(id: String)\n    suspend fun restoreHidden()\n}\n\n/** تخزين محلي: ملفات JSON + مجلد صور داخل ذاكرة التطبيق (نفس أسلوب SurveyStore، بلا مكتبات إضافية). */\nclass LocalCommunityRepository(private val ctx: Context) : CommunityRepository {\n\n    private val file = File(ctx.filesDir, "community_posts.json")\n    private val safetyFile = File(ctx.filesDir, "community_safety.json")\n    private val reportsFile = File(ctx.filesDir, "community_reports.json")\n    private val imgDir = File(ctx.filesDir, "community_images")\n    private val mutex = Mutex()\n    private val state = MutableStateFlow<List<CircuitPost>>(emptyList())\n    private val safetyState = MutableStateFlow(SafetyState())\n\n    override val posts: Flow<List<CircuitPost>> = state.asStateFlow()\n    override val safety: Flow<SafetyState> = safetyState.asStateFlow()\n\n    override suspend fun refresh() {\n        withContext(Dispatchers.IO) {\n            mutex.withLock {\n                // الأمان أولاً: نحتاج userId قبل أي نشر\n                val st = runCatching { safetyFromJson(JSONObject(safetyFile.readText())) }.getOrNull()\n                    ?.takeIf { it.userId.isNotBlank() }\n                    ?: SafetyState(userId = UUID.randomUUID().toString())\n                persistSafety(st)\n                safetyState.value = st\n\n                val list = if (file.exists()) {\n                    runCatching {\n                        val arr = JSONArray(file.readText())\n                        List(arr.length()) { fromJson(arr.getJSONObject(it)) }\n                    }.getOrDefault(emptyList())\n                } else {\n                    seedPosts(System.currentTimeMillis()).also { persist(it) }\n                }\n                state.value = list\n            }\n        }\n    }\n\n    override suspend fun add(draft: NewCircuit) {\n        withContext(Dispatchers.IO) {\n            val img = draft.imageUri?.let { saveImage(it) }\n            mutex.withLock {\n                val post = CircuitPost(\n                    id = UUID.randomUUID().toString(),\n                    title = draft.title.trim(),\n                    description = draft.description.trim(),\n                    author = draft.author.trim().ifBlank { "مجهول" },\n                    authorId = safetyState.value.userId,\n                    category = draft.category,\n                    components = draft.components,\n                    imagePath = img,\n                    createdAtMs = System.currentTimeMillis()\n                )\n                val list = listOf(post) + state.value\n                persist(list)\n                state.value = list\n            }\n        }\n    }\n\n    override suspend fun toggleLike(id: String) {\n        withContext(Dispatchers.IO) {\n            mutex.withLock {\n                val list = state.value.map {\n                    if (it.id != id) it\n                    else it.copy(\n                        likedByMe = !it.likedByMe,\n                        likes = (it.likes + if (it.likedByMe) -1 else 1).coerceAtLeast(0)\n                    )\n                }\n                persist(list)\n                state.value = list\n            }\n        }\n    }\n\n    /** يحذف منشور المستخدم نفسه فقط (والصورة المرتبطة به). */\n    override suspend fun deleteOwn(id: String) {\n        withContext(Dispatchers.IO) {\n            mutex.withLock {\n                val me = safetyState.value.userId\n                val target = state.value.firstOrNull { it.id == id && it.authorId == me } ?: return@withLock\n                target.imagePath?.let { runCatching { File(it).delete() } }\n                val list = state.value.filter { it.id != target.id }\n                persist(list)\n                state.value = list\n            }\n        }\n    }\n\n    // ------------------------------------------------------------ الأمان والإشراف\n\n    override suspend fun acceptTerms() = updateSafety { SafetyState(it.userId, true, it.blocked, it.hiddenPostIds) }\n\n    /** يسجّل البلاغ ويُخفي المنشور فوراً عن المُبلِّغ. */\n    override suspend fun report(post: CircuitPost, reason: ReportReason, details: String) {\n        withContext(Dispatchers.IO) {\n            mutex.withLock {\n                val rec = ReportRecord(\n                    id = UUID.randomUUID().toString(),\n                    postId = post.id,\n                    authorId = post.authorId,\n                    reason = reason,\n                    details = details.trim().take(300),\n                    createdAtMs = System.currentTimeMillis()\n                )\n                val arr = runCatching { JSONArray(reportsFile.readText()) }.getOrDefault(JSONArray())\n                arr.put(JSONObject().apply {\n                    put("id", rec.id)\n                    put("postId", rec.postId)\n                    put("authorId", rec.authorId)\n                    put("reason", rec.reason.name)\n                    put("details", rec.details)\n                    put("createdAtMs", rec.createdAtMs)\n                })\n                reportsFile.writeText(arr.toString())\n\n                val cur = safetyState.value\n                val st = SafetyState(cur.userId, cur.termsAccepted, cur.blocked, cur.hiddenPostIds + post.id)\n                persistSafety(st)\n                safetyState.value = st\n            }\n        }\n    }\n\n    override suspend fun blockUser(authorId: String, name: String) = updateSafety {\n        if (authorId.isBlank() || authorId == it.userId || it.blocked.any { b -> b.id == authorId }) it\n        else SafetyState(it.userId, it.termsAccepted, it.blocked + BlockedUser(authorId, name), it.hiddenPostIds)\n    }\n\n    override suspend fun unblockUser(authorId: String) = updateSafety {\n        SafetyState(it.userId, it.termsAccepted, it.blocked.filter { b -> b.id != authorId }, it.hiddenPostIds)\n    }\n\n    override suspend fun hidePost(id: String) = updateSafety {\n        SafetyState(it.userId, it.termsAccepted, it.blocked, it.hiddenPostIds + id)\n    }\n\n    override suspend fun restoreHidden() = updateSafety {\n        SafetyState(it.userId, it.termsAccepted, it.blocked, emptySet())\n    }\n\n    private suspend fun updateSafety(change: (SafetyState) -> SafetyState) {\n        withContext(Dispatchers.IO) {\n            mutex.withLock {\n                val st = change(safetyState.value)\n                persistSafety(st)\n                safetyState.value = st\n            }\n        }\n    }\n\n    // ------------------------------------------------------------ داخلي\n\n    /** ينسخ الصورة المختارة إلى ذاكرة التطبيق مصغّرة (حد أقصى 1600px، JPEG 85) فتبقى متاحة وخفيفة للرفع لاحقاً. */\n    private fun saveImage(uri: Uri): String? {\n        val bmp: Bitmap = decodeSampled({ ctx.contentResolver.openInputStream(uri) }, 1600) ?: return null\n        return try {\n            imgDir.mkdirs()\n            val out = File(imgDir, UUID.randomUUID().toString() + ".jpg")\n            FileOutputStream(out).use { bmp.compress(Bitmap.CompressFormat.JPEG, 85, it) }\n            out.absolutePath\n        } catch (e: Exception) {\n            null\n        } finally {\n            bmp.recycle()\n        }\n    }\n\n    private fun persist(list: List<CircuitPost>) {\n        val arr = JSONArray()\n        list.forEach { arr.put(toJson(it)) }\n        file.writeText(arr.toString())\n    }\n\n    private fun persistSafety(s: SafetyState) {\n        val blocked = JSONArray()\n        s.blocked.forEach { blocked.put(JSONObject().put("id", it.id).put("name", it.name)) }\n        val o = JSONObject()\n            .put("userId", s.userId)\n            .put("termsAccepted", s.termsAccepted)\n            .put("blocked", blocked)\n            .put("hidden", JSONArray(s.hiddenPostIds.toList()))\n        safetyFile.writeText(o.toString())\n    }\n\n    private fun safetyFromJson(o: JSONObject): SafetyState {\n        val b = o.optJSONArray("blocked")\n        val h = o.optJSONArray("hidden")\n        return SafetyState(\n            userId = o.optString("userId"),\n            termsAccepted = o.optBoolean("termsAccepted"),\n            blocked = List(b?.length() ?: 0) {\n                val x = b!!.getJSONObject(it)\n                BlockedUser(x.getString("id"), x.optString("name"))\n            },\n            hiddenPostIds = (0 until (h?.length() ?: 0)).map { h!!.getString(it) }.toSet()\n        )\n    }\n\n    private fun toJson(p: CircuitPost): JSONObject = JSONObject().apply {\n        put("id", p.id)\n        put("title", p.title)\n        put("description", p.description)\n        put("author", p.author)\n        put("authorId", p.authorId)\n        put("category", p.category.name)\n        put("components", JSONArray(p.components))\n        put("imagePath", p.imagePath ?: JSONObject.NULL)\n        put("createdAtMs", p.createdAtMs)\n        put("likes", p.likes)\n        put("likedByMe", p.likedByMe)\n    }\n\n    private fun fromJson(o: JSONObject): CircuitPost {\n        val comps = o.optJSONArray("components")\n        return CircuitPost(\n            id = o.getString("id"),\n            title = o.optString("title"),\n            description = o.optString("description"),\n            author = o.optString("author", "مجهول"),\n            authorId = o.optString("authorId"),\n            category = runCatching { CircuitCategory.valueOf(o.optString("category")) }\n                .getOrDefault(CircuitCategory.OTHER),\n            components = List(comps?.length() ?: 0) { comps!!.getString(it) },\n            imagePath = if (o.isNull("imagePath")) null else o.optString("imagePath").takeIf { it.isNotBlank() },\n            createdAtMs = o.optLong("createdAtMs"),\n            likes = o.optInt("likes"),\n            likedByMe = o.optBoolean("likedByMe")\n        )\n    }\n\n    /** منشورات تعريفية تظهر عند أول تشغيل ليبدو التبويب حيّاً. */\n    private fun seedPosts(now: Long): List<CircuitPost> {\n        val day = 24L * 60 * 60 * 1000\n        return listOf(\n            CircuitPost(\n                id = "seed-1",\n                title = "جراديومتر بحساسين على عمود PVC",\n                description = "حساسان QMC5883L على مسافة ثابتة فوق بعضهما، والفرق بين قراءتيهما يلغي المجال الأرضي ويُبرز الأجسام المدفونة. " +\n                    "للحساسين العنوان I2C نفسه لذا استعملت مضاعف TCA9548A لقراءتهما من ESP32 واحد.",\n                author = "فريق Gradiometer",\n                authorId = "team",\n                category = CircuitCategory.GRADIOMETER,\n                components = listOf("ESP32 DevKit V1", "2× QMC5883L", "TCA9548A", "عمود PVC", "بطارية 18650"),\n                imagePath = null,\n                createdAtMs = now - 2 * day,\n                likes = 12\n            ),\n            CircuitPost(\n                id = "seed-2",\n                title = "ESP32 يرسل القراءات عبر Bluetooth SPP",\n                description = "يرسل الجهاز سطراً نصياً لكل عينة بالشكل S1,S2 وينتهي بسطر جديد، وهو ما يقرؤه التطبيق مباشرة. " +\n                    "استعمل مكتبة BluetoothSerial وأرسل SCAN عند ضغط زر المسح.",\n                author = "فريق Gradiometer",\n                authorId = "team",\n                category = CircuitCategory.ESP32,\n                components = listOf("ESP32", "زر ضغط", "مقاومة 10k"),\n                imagePath = null,\n                createdAtMs = now - 5 * day,\n                likes = 7\n            ),\n            CircuitPost(\n                id = "seed-3",\n                title = "ماغنومتر محمول بحساس واحد",\n                description = "نسخة مبسطة للمسح الشبكي بحساس سفلي واحد مناسبة لتجارب الكشف السريعة، مع مفتاح تشغيل وبطارية قابلة للشحن.",\n                author = "فريق Gradiometer",\n                authorId = "team",\n                category = CircuitCategory.MAGNETOMETER,\n                components = listOf("ESP32", "QMC5883L", "TP4056", "مفتاح تشغيل"),\n                imagePath = null,\n                createdAtMs = now - 9 * day,\n                likes = 4\n            )\n        )\n    }\n}\n', 'app/src/main/java/io/mycompany/gradiometer/community/FirestoreCommunityRepository.kt': 'package io.mycompany.gradiometer.community\n\nimport android.content.Context\nimport android.graphics.Bitmap\nimport android.net.Uri\nimport android.util.Log\nimport com.google.android.gms.tasks.Task\nimport com.google.firebase.auth.FirebaseAuth\nimport com.google.firebase.firestore.DocumentSnapshot\nimport com.google.firebase.firestore.FieldPath\nimport com.google.firebase.firestore.FieldValue\nimport com.google.firebase.firestore.FirebaseFirestore\nimport com.google.firebase.functions.FirebaseFunctions\nimport com.google.firebase.firestore.Query\nimport com.google.firebase.firestore.SetOptions\nimport com.google.firebase.storage.FirebaseStorage\nimport com.google.firebase.storage.StorageMetadata\nimport kotlinx.coroutines.Dispatchers\nimport kotlinx.coroutines.ExperimentalCoroutinesApi\nimport kotlinx.coroutines.channels.awaitClose\nimport kotlinx.coroutines.flow.Flow\nimport kotlinx.coroutines.flow.MutableStateFlow\nimport kotlinx.coroutines.flow.callbackFlow\nimport kotlinx.coroutines.flow.filterNotNull\nimport kotlinx.coroutines.flow.flatMapLatest\nimport kotlinx.coroutines.tasks.await\nimport kotlinx.coroutines.withContext\nimport kotlinx.coroutines.withTimeoutOrNull\nimport java.io.ByteArrayOutputStream\nimport java.io.IOException\nimport java.util.UUID\n\n/**\n * تنفيذ سحابي لـ [CommunityRepository] فوق Firebase:\n *  - Auth (دخول مجهول): الـ uid هو authorId، فيصلح للحظر والملكية وقواعد الأمان.\n *  - Firestore:\n *      circuits/{id}  : title, description, author, authorId, category, components[], imageUrl,\n *                       createdAtMs, likedBy[] (uids)، hidden (يضبطه المشرف لإخفاء منشور لدى الجميع)\n *      users/{uid}    : termsAccepted, blocked{authorId: name}, hiddenPostIds[]   (تتزامن بين أجهزة المستخدم)\n *      reports/{auto} : reporterId, postId, postTitle, authorId, reason, details, status="open", createdAtMs\n *                       (لا يقرؤها إلا المشرف: مستخدم عليه claim admin، أو من لوحة Firebase)\n *  - Storage: circuit_images/{uid}/{postId}.jpg ويُحفظ downloadUrl الحقيقي في الحقل imageUrl.\n *\n * الكتابات الخفيفة (إعجاب، حظر، إخفاء) لا تنتظر تأكيد الخادم: Firestore يطبّقها محلياً فوراً\n * ويرسلها عند توفر الإنترنت، فتبقى الواجهة سلسة حتى دون اتصال.\n * مع الرفع (النشر) والحذف والبلاغ ننتظر النتيجة بمهلة فتظهر أخطاء القواعد/الصلاحيات للمستخدم.\n */\n@OptIn(ExperimentalCoroutinesApi::class)\nclass FirestoreCommunityRepository(private val ctx: Context) : CommunityRepository {\n\n    private val auth = FirebaseAuth.getInstance()\n    private val db = FirebaseFirestore.getInstance()\n    private val storage = FirebaseStorage.getInstance()\n    private val functions = FirebaseFunctions.getInstance()\n\n    private val circuits get() = db.collection("circuits")\n    private fun userDoc(uid: String) = db.collection("users").document(uid)\n\n    private val uidFlow = MutableStateFlow<String?>(null)\n\n    /** آخر قائمة وصلت من الخادم (لمعرفة حالة الإعجاب ومسار الصورة عند الحذف) */\n    @Volatile\n    private var cached: List<CircuitPost> = emptyList()\n\n    override val posts: Flow<List<CircuitPost>> = uidFlow.filterNotNull().flatMapLatest { me ->\n        callbackFlow<List<CircuitPost>> {\n            val reg = circuits\n                .orderBy("createdAtMs", Query.Direction.DESCENDING)\n                .limit(200)\n                .addSnapshotListener { snap, err ->\n                    if (err != null) {\n                        Log.w(TAG, "posts listener", err)\n                        return@addSnapshotListener\n                    }\n                    if (snap == null) return@addSnapshotListener\n                    val list = snap.documents.mapNotNull { toPost(it, me) }\n                    cached = list\n                    trySend(list)\n                }\n            awaitClose { reg.remove() }\n        }\n    }\n\n    override val safety: Flow<SafetyState> = uidFlow.filterNotNull().flatMapLatest { me ->\n        callbackFlow<SafetyState> {\n            val reg = userDoc(me).addSnapshotListener { snap, err ->\n                if (err != null) {\n                    Log.w(TAG, "safety listener", err)\n                    return@addSnapshotListener\n                }\n                trySend(toSafety(me, snap))\n            }\n            awaitClose { reg.remove() }\n        }\n    }\n\n    // ------------------------------------------------------------ الدخول\n\n    /** يسجّل دخولاً مجهولاً (مرة واحدة؛ الجلسة تبقى محفوظة). يتطلب تفعيل Anonymous في Firebase Authentication. */\n    override suspend fun refresh() {\n        val user = auth.currentUser\n            ?: auth.signInAnonymously().await().user\n            ?: throw IllegalStateException("فشل تسجيل الدخول")\n        uidFlow.value = user.uid\n    }\n\n    private suspend fun ensureUid(): String {\n        uidFlow.value?.let { return it }\n        refresh()\n        return uidFlow.value ?: throw IllegalStateException("غير مسجّل الدخول")\n    }\n\n    // ------------------------------------------------------------ المنشورات\n\n    override suspend fun add(draft: NewCircuit) {\n        val me = ensureUid()\n        val id = UUID.randomUUID().toString()\n        val imageUrl = draft.imageUri?.let { uploadImage(me, id, it) }\n\n        val data = hashMapOf<String, Any?>(\n            "title" to draft.title.trim(),\n            "description" to draft.description.trim(),\n            "author" to draft.author.trim().ifBlank { "مجهول" },\n            "authorId" to me,\n            "category" to draft.category.name,\n            "components" to draft.components,\n            "imageUrl" to imageUrl,\n            "createdAtMs" to System.currentTimeMillis(),\n            "likedBy" to emptyList<String>(),\n            "hidden" to false,\n            "reportCount" to 0\n        )\n        val task = circuits.document(id).set(data).logFailure("add")\n        // دون اتصال: الكتابة تُحفظ في الطابور وتُرسل لاحقاً، فلا نعلّق الواجهة أكثر من 15 ثانية\n        withTimeoutOrNull(15_000) { task.await() }\n    }\n\n    override suspend fun toggleLike(id: String) {\n        val me = ensureUid()\n        val liked = cached.firstOrNull { it.id == id }?.likedByMe ?: return\n        circuits.document(id)\n            .update("likedBy", if (liked) FieldValue.arrayRemove(me) else FieldValue.arrayUnion(me))\n            .logFailure("like")\n    }\n\n    /** يحذف منشور المستخدم نفسه (والصورة من Storage). القواعد تمنع حذف منشور غيرك في الخادم أيضاً. */\n    override suspend fun deleteOwn(id: String) {\n        val me = ensureUid()\n        val post = cached.firstOrNull { it.id == id && it.authorId == me } ?: return\n        withTimeoutOrNull(15_000) { circuits.document(id).delete().await() }\n        val url = post.imagePath\n        if (url != null && url.startsWith("http")) {\n            try {\n                withTimeoutOrNull(15_000) { storage.getReferenceFromUrl(url).delete().await() }\n            } catch (e: Exception) {\n                Log.w(TAG, "image delete", e)\n            }\n        }\n    }\n\n    // ------------------------------------------------------------ الأمان والإشراف\n\n    override suspend fun acceptTerms() {\n        val me = ensureUid()\n        mergeUser(me, mapOf("termsAccepted" to true, "termsAcceptedAtMs" to System.currentTimeMillis()))\n    }\n\n    /** Server-counted report: the callable enforces one report per user and hides at threshold 3. */\n    override suspend fun report(post: CircuitPost, reason: ReportReason, details: String) {\n        ensureUid()\n        functions.getHttpsCallable("reportCircuit").call(\n            mapOf("postId" to post.id, "reason" to reason.name, "details" to details.trim().take(300))\n        ).await()\n        val me = ensureUid()\n        mergeUser(me, mapOf("hiddenPostIds" to FieldValue.arrayUnion(post.id)))\n    }\n\n    override suspend fun blockUser(authorId: String, name: String) {\n        val me = ensureUid()\n        if (authorId.isBlank() || authorId == me) return\n        mergeUser(me, mapOf("blocked" to mapOf(authorId to name)))\n    }\n\n    override suspend fun unblockUser(authorId: String) {\n        val me = ensureUid()\n        userDoc(me).update(FieldPath.of("blocked", authorId), FieldValue.delete()).logFailure("unblock")\n    }\n\n    override suspend fun hidePost(id: String) {\n        val me = ensureUid()\n        mergeUser(me, mapOf("hiddenPostIds" to FieldValue.arrayUnion(id)))\n    }\n\n    override suspend fun restoreHidden() {\n        val me = ensureUid()\n        mergeUser(me, mapOf("hiddenPostIds" to emptyList<String>()))\n    }\n\n    // ------------------------------------------------------------ داخلي\n\n    private fun mergeUser(me: String, data: Map<String, Any>) {\n        userDoc(me).set(data, SetOptions.merge()).logFailure("user")\n    }\n\n    /** يصغّر الصورة (1600px، JPEG 85) ويرفعها إلى Storage ويرجع downloadUrl الحقيقي. */\n    private suspend fun uploadImage(me: String, postId: String, uri: Uri): String? {\n        val bytes: ByteArray = withContext(Dispatchers.IO) {\n            val bmp = decodeSampled({ ctx.contentResolver.openInputStream(uri) }, 1600)\n            if (bmp == null) {\n                null\n            } else {\n                try {\n                    ByteArrayOutputStream().also { bmp.compress(Bitmap.CompressFormat.JPEG, 85, it) }.toByteArray()\n                } finally {\n                    bmp.recycle()\n                }\n            }\n        } ?: return null\n\n        val ref = storage.reference.child("circuit_images/$me/$postId.jpg")\n        val meta = StorageMetadata.Builder().setContentType("image/jpeg").build()\n        return withTimeoutOrNull(90_000) {\n            ref.putBytes(bytes, meta).await()\n            ref.downloadUrl.await().toString()\n        } ?: throw IOException("انتهت مهلة رفع الصورة، تحقق من الاتصال وأعد المحاولة")\n    }\n\n    private fun toPost(d: DocumentSnapshot, me: String): CircuitPost? {\n        if (d.getBoolean("hidden") == true) return null // أخفاه المشرف لدى الجميع\n        val likedBy = (d.get("likedBy") as? List<*>)?.mapNotNull { it as? String }.orEmpty()\n        return CircuitPost(\n            id = d.id,\n            title = d.getString("title").orEmpty(),\n            description = d.getString("description").orEmpty(),\n            author = d.getString("author") ?: "مجهول",\n            authorId = d.getString("authorId").orEmpty(),\n            category = runCatching { CircuitCategory.valueOf(d.getString("category").orEmpty()) }\n                .getOrDefault(CircuitCategory.OTHER),\n            components = (d.get("components") as? List<*>)?.mapNotNull { it as? String }.orEmpty(),\n            imagePath = d.getString("imageUrl")?.takeIf { it.isNotBlank() },\n            createdAtMs = d.getLong("createdAtMs") ?: 0L,\n            likes = likedBy.size,\n            likedByMe = me in likedBy\n        )\n    }\n\n    private fun toSafety(me: String, s: DocumentSnapshot?): SafetyState {\n        val blocked = (s?.get("blocked") as? Map<*, *>)\n            ?.map { BlockedUser(it.key.toString(), it.value?.toString().orEmpty()) }\n            .orEmpty()\n        val hidden = (s?.get("hiddenPostIds") as? List<*>)?.mapNotNull { it as? String }?.toSet().orEmpty()\n        return SafetyState(me, s?.getBoolean("termsAccepted") == true, blocked, hidden)\n    }\n\n    private fun <T> Task<T>.logFailure(what: String): Task<T> =\n        addOnFailureListener { Log.w(TAG, "$what failed", it) }\n\n    private companion object {\n        const val TAG = "CommunityRepo"\n    }\n}\n', 'app/src/main/java/io/mycompany/gradiometer/community/CommunityViewModel.kt': 'package io.mycompany.gradiometer.community\n\nimport android.app.Application\nimport android.util.Log\nimport androidx.lifecycle.AndroidViewModel\nimport io.mycompany.gradiometer.R\nimport androidx.lifecycle.viewModelScope\nimport kotlinx.coroutines.CancellationException\nimport kotlinx.coroutines.flow.MutableStateFlow\nimport kotlinx.coroutines.flow.SharingStarted\nimport kotlinx.coroutines.flow.StateFlow\nimport kotlinx.coroutines.flow.asStateFlow\nimport kotlinx.coroutines.flow.combine\nimport kotlinx.coroutines.flow.stateIn\nimport kotlinx.coroutines.launch\n\n/** حالة تبويب المجتمع: القائمة المصفّاة (تصنيف + محظورون + مخفي)، حالة التحميل والنشر، وأوامر الإشراف. */\nclass CommunityViewModel(app: Application) : AndroidViewModel(app) {\n\n    // نقطة التبديل الوحيدة: سحابي (Firebase). LocalCommunityRepository ما زال متاحاً للاختبار دون اتصال.\n    private val repo: CommunityRepository = FirestoreCommunityRepository(app.applicationContext)\n\n    private val _filter = MutableStateFlow<CircuitCategory?>(null)\n    val filter: StateFlow<CircuitCategory?> = _filter.asStateFlow()\n\n    private val _loading = MutableStateFlow(true)\n    val loading: StateFlow<Boolean> = _loading.asStateFlow()\n\n    private val _saving = MutableStateFlow(false)\n    val saving: StateFlow<Boolean> = _saving.asStateFlow()\n\n    private val _message = MutableStateFlow<String?>(null)\n    val message: StateFlow<String?> = _message.asStateFlow()\n\n    val safety: StateFlow<SafetyState> = repo.safety\n        .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), SafetyState())\n\n    /** القائمة المعروضة: لا تتضمن المنشورات المخفية ولا منشورات المحظورين. */\n    val posts: StateFlow<List<CircuitPost>> =\n        combine(repo.posts, _filter, repo.safety) { all, f, s ->\n            all.filter { p ->\n                p.id !in s.hiddenPostIds &&\n                    s.blocked.none { it.id == p.authorId } &&\n                    (f == null || p.category == f)\n            }\n        }.stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), emptyList())\n\n    init {\n        connect()\n    }\n\n    /** يسجّل الدخول ويبدأ الاستماع للسحابة. يُستدعى عند فتح التبويب وعند إعادة المحاولة. */\n    fun connect() {\n        viewModelScope.launch {\n            _loading.value = true\n            try {\n                repo.refresh()\n            } catch (e: CancellationException) {\n                throw e\n            } catch (e: Exception) {\n                Log.w(TAG, "connect", e)\n                _message.value = "تعذّر الاتصال بالسحابة. تحقق من الإنترنت وتفعيل الدخول المجهول في Firebase"\n            } finally {\n                _loading.value = false\n            }\n        }\n    }\n\n    fun setFilter(c: CircuitCategory?) {\n        _filter.value = c\n    }\n\n    fun consumeMessage() {\n        _message.value = null\n    }\n\n    /** يشغّل عملية سحابية ويحوّل أي خطأ (صلاحيات/شبكة) إلى رسالة بدل إسقاط التطبيق. */\n    private fun launchSafe(errorMsg: String, okMsg: String? = null, block: suspend () -> Unit) {\n        viewModelScope.launch {\n            try {\n                block()\n                if (okMsg != null) _message.value = okMsg\n            } catch (e: CancellationException) {\n                throw e\n            } catch (e: Exception) {\n                Log.w(TAG, errorMsg, e)\n                _message.value = errorMsg\n            }\n        }\n    }\n\n    fun toggleLike(id: String) = launchSafe("تعذّر تسجيل الإعجاب") { repo.toggleLike(id) }\n\n    fun acceptTerms() = launchSafe("تعذّر حفظ الموافقة، حاول مرة أخرى") { repo.acceptTerms() }\n\n    /** ينشر الدائرة بعد التحقق من الموافقة على الشروط ومن المحتوى، ثم يستدعي [onDone]. */\n    fun submit(draft: NewCircuit, onDone: () -> Unit) {\n        if (_saving.value) return\n        if (!safety.value.termsAccepted) {\n            _message.value = "يجب الموافقة على شروط المجتمع قبل النشر"\n            return\n        }\n        if (!ContentFilter.isAllowed(draft.title, draft.description, draft.author, *draft.components.toTypedArray())) {\n            _message.value = "النص يحتوي عبارات غير مسموحة بحسب شروط المجتمع، يرجى تعديله"\n            return\n        }\n        viewModelScope.launch {\n            _saving.value = true\n            try {\n                repo.add(draft)\n                onDone()\n            } catch (e: CancellationException) {\n                throw e\n            } catch (e: Exception) {\n                Log.w(TAG, "submit", e)\n                _message.value = getApplication<Application>().getString(R.string.community_publish_error, e.message ?: "تحقق من الاتصال والصلاحيات")\n            } finally {\n                _saving.value = false\n            }\n        }\n    }\n\n    fun deleteOwn(post: CircuitPost) =\n        launchSafe("تعذّر حذف المنشور", "تم حذف منشورك") { repo.deleteOwn(post.id) }\n\n    // ---- الإشراف (يتزامن مع السحابة: reports و users)\n\n    fun report(post: CircuitPost, reason: ReportReason, details: String) =\n        launchSafe("تعذّر إرسال البلاغ، حاول مرة أخرى", "شكراً لك. تم إرسال البلاغ إلى المشرف وإخفاء المنشور من قائمتك") {\n            repo.report(post, reason, details)\n        }\n\n    fun blockUser(post: CircuitPost) =\n        launchSafe("تعذّر حظر المستخدم", getApplication<Application>().getString(R.string.community_blocked_user, post.author)) {\n            repo.blockUser(post.authorId, post.author)\n        }\n\n    fun unblockUser(id: String) = launchSafe("تعذّر إلغاء الحظر") { repo.unblockUser(id) }\n\n    fun hidePost(id: String) = launchSafe("تعذّر إخفاء المنشور", "تم إخفاء المنشور") { repo.hidePost(id) }\n\n    fun restoreHidden() = launchSafe("تعذّر إظهار المنشورات") { repo.restoreHidden() }\n\n    private companion object {\n        const val TAG = "CommunityVM"\n    }\n}\n', 'firestore.rules': "rules_version = '2';\nservice cloud.firestore {\n match /databases/{database}/documents {\n  function signedIn() { return request.auth != null; }\n  function isAdmin() { return signedIn() && request.auth.token.admin == true; }\n  match /circuits/{id} {\n   allow read: if signedIn();\n   allow create: if signedIn() && request.resource.data.authorId == request.auth.uid && request.resource.data.title is string && request.resource.data.title.size() >= 3 && request.resource.data.title.size() <= 80 && request.resource.data.description is string && request.resource.data.description.size() <= 2000 && request.resource.data.likedBy.size() == 0 && request.resource.data.hidden == false && request.resource.data.reportCount == 0;\n   allow update: if signedIn() && request.resource.data.diff(resource.data).affectedKeys().hasOnly(['likedBy']) && request.resource.data.likedBy.toSet().difference(resource.data.likedBy.toSet()).hasOnly([request.auth.uid]) && resource.data.likedBy.toSet().difference(request.resource.data.likedBy.toSet()).hasOnly([request.auth.uid]);\n   allow update: if isAdmin();\n   allow delete: if isAdmin() || (signedIn() && resource.data.authorId == request.auth.uid);\n  }\n  match /purchases/{deviceId} { allow read: if signedIn(); allow write: if false; }\n  match /reports/{id} { allow read: if isAdmin(); allow write: if false; }\n  match /users/{uid} {\n   allow read: if signedIn() && request.auth.uid == uid;\n   allow create: if signedIn() && request.auth.uid == uid;\n   allow update: if signedIn() && request.auth.uid == uid && request.resource.data.diff(resource.data).affectedKeys().hasOnly(['termsAccepted','termsAcceptedAtMs','blocked','hiddenPostIds']);\n   allow delete: if false;\n  }\n }\n}\n", 'storage.rules': "rules_version = '2';\nservice firebase.storage {\n  match /b/{bucket}/o {\n    // صور الدوائر: كل مستخدم يرفع داخل مجلده فقط، بحد 5MB وصور فقط\n    match /circuit_images/{uid}/{file} {\n      allow read: if request.auth != null;\n      allow create: if request.auth != null\n        && request.auth.uid == uid\n        && request.resource.size < 5 * 1024 * 1024\n        && request.resource.contentType.matches('image/.*');\n      allow delete: if request.auth != null\n        && (request.auth.uid == uid || request.auth.token.admin == true);\n    }\n  }\n}\n", 'app/src/main/java/io/mycompany/gradiometer/community/CommunityScreen.kt': 'package io.mycompany.gradiometer.community\n\nimport android.graphics.Bitmap\nimport android.net.Uri\nimport android.util.LruCache\nimport androidx.activity.compose.BackHandler\nimport androidx.activity.compose.rememberLauncherForActivityResult\nimport androidx.activity.result.PickVisualMediaRequest\nimport androidx.activity.result.contract.ActivityResultContracts\nimport androidx.compose.foundation.Image\nimport androidx.compose.foundation.clickable\nimport androidx.compose.foundation.layout.Arrangement\nimport androidx.compose.foundation.layout.Box\nimport androidx.compose.foundation.layout.Column\nimport androidx.compose.foundation.layout.ExperimentalLayoutApi\nimport androidx.compose.foundation.layout.FlowRow\nimport androidx.compose.foundation.layout.PaddingValues\nimport androidx.compose.foundation.layout.Row\nimport androidx.compose.foundation.layout.Spacer\nimport androidx.compose.foundation.layout.fillMaxSize\nimport androidx.compose.foundation.layout.fillMaxWidth\nimport androidx.compose.foundation.layout.height\nimport androidx.compose.foundation.layout.padding\nimport androidx.compose.foundation.lazy.LazyColumn\nimport androidx.compose.foundation.lazy.LazyRow\nimport androidx.compose.foundation.lazy.items\nimport androidx.compose.foundation.rememberScrollState\nimport androidx.compose.foundation.shape.RoundedCornerShape\nimport androidx.compose.foundation.verticalScroll\nimport androidx.compose.material3.AlertDialog\nimport androidx.compose.material3.Button\nimport androidx.compose.material3.Card\nimport androidx.compose.material3.CircularProgressIndicator\nimport androidx.compose.material3.DropdownMenu\nimport androidx.compose.material3.DropdownMenuItem\nimport androidx.compose.material3.ExtendedFloatingActionButton\nimport androidx.compose.material3.FilterChip\nimport androidx.compose.material3.HorizontalDivider\nimport androidx.compose.material3.IconButton\nimport androidx.compose.material3.MaterialTheme\nimport androidx.compose.material3.OutlinedButton\nimport androidx.compose.material3.OutlinedTextField\nimport androidx.compose.material3.RadioButton\nimport androidx.compose.material3.SnackbarHost\nimport androidx.compose.material3.SnackbarHostState\nimport androidx.compose.material3.Surface\nimport io.mycompany.gradiometer.R\nimport io.mycompany.gradiometer.i18n.Text\nimport io.mycompany.gradiometer.i18n.localizedString\nimport androidx.compose.material3.TextButton\nimport androidx.compose.runtime.Composable\nimport androidx.compose.runtime.LaunchedEffect\nimport androidx.compose.runtime.getValue\nimport androidx.compose.runtime.mutableStateOf\nimport androidx.compose.runtime.remember\nimport androidx.compose.runtime.saveable.rememberSaveable\nimport androidx.compose.runtime.setValue\nimport androidx.compose.ui.Alignment\nimport androidx.compose.ui.Modifier\nimport androidx.compose.ui.draw.clip\nimport androidx.compose.ui.graphics.ImageBitmap\nimport androidx.compose.ui.graphics.asImageBitmap\nimport androidx.compose.ui.layout.ContentScale\nimport androidx.compose.ui.platform.LocalContext\nimport androidx.compose.ui.res.stringResource\nimport androidx.compose.ui.text.font.FontWeight\nimport androidx.compose.ui.text.style.TextOverflow\nimport androidx.compose.ui.unit.dp\nimport androidx.compose.ui.unit.sp\nimport androidx.lifecycle.compose.collectAsStateWithLifecycle\nimport androidx.lifecycle.viewmodel.compose.viewModel\nimport coil.compose.AsyncImage\nimport kotlinx.coroutines.Dispatchers\nimport kotlinx.coroutines.withContext\nimport java.text.SimpleDateFormat\nimport java.util.Date\nimport java.util.Locale\n\n/**\n * تبويب 5: المجتمع — دوائر واختراعات DIY.\n * قائمة مشاركات مع تصفية بالتصنيف، وزر «أضف دائرتك» يفتح نموذج النشر بملء التبويب.\n * البيانات عبر [CommunityViewModel] (محلي الآن، وجاهز للتبديل إلى Firestore).\n */\n@Composable\nfun CommunityScreen(\n    modifier: Modifier = Modifier,\n    vm: CommunityViewModel = viewModel()\n) {\n    val posts by vm.posts.collectAsStateWithLifecycle()\n    val filter by vm.filter.collectAsStateWithLifecycle()\n    val loading by vm.loading.collectAsStateWithLifecycle()\n    val saving by vm.saving.collectAsStateWithLifecycle()\n    val safety by vm.safety.collectAsStateWithLifecycle()\n    val message by vm.message.collectAsStateWithLifecycle()\n\n    var showForm by rememberSaveable { mutableStateOf(false) }\n    var showTerms by remember { mutableStateOf(false) }\n    var showSafety by remember { mutableStateOf(false) }\n    var reportTarget by remember { mutableStateOf<CircuitPost?>(null) }\n    var blockTarget by remember { mutableStateOf<CircuitPost?>(null) }\n    var deleteTarget by remember { mutableStateOf<CircuitPost?>(null) }\n    val snack = remember { SnackbarHostState() }\n\n    val localizedMessage = message?.let { localizedString(it) }\n    LaunchedEffect(localizedMessage) {\n        localizedMessage?.let {\n            snack.showSnackbar(it)\n            vm.consumeMessage()\n        }\n    }\n\n    Box(modifier.fillMaxSize()) {\n        if (showForm) {\n            BackHandler { showForm = false }\n            CircuitForm(\n                saving = saving,\n                onCancel = { showForm = false },\n                onSubmit = { draft -> vm.submit(draft) { showForm = false } }\n            )\n        } else {\n            LazyColumn(\n                Modifier.fillMaxSize(),\n                contentPadding = PaddingValues(start = 12.dp, end = 12.dp, top = 10.dp, bottom = 88.dp),\n                verticalArrangement = Arrangement.spacedBy(12.dp)\n            ) {\n                item(key = "header") {\n                    Header(\n                        filter = filter,\n                        safetyCount = safety.blocked.size + safety.hiddenPostIds.size,\n                        onFilter = vm::setFilter,\n                        onSafety = { showSafety = true }\n                    )\n                }\n                when {\n                    loading -> item(key = "loading") {\n                        Box(Modifier.fillMaxWidth().padding(32.dp), contentAlignment = Alignment.Center) {\n                            CircularProgressIndicator()\n                        }\n                    }\n                    posts.isEmpty() -> item(key = "empty") {\n                        Text(\n                            "لا توجد مشاركات في هذا التصنيف بعد. كن أول من يشارك!",\n                            Modifier.fillMaxWidth().padding(32.dp),\n                            color = MaterialTheme.colorScheme.onSurfaceVariant\n                        )\n                    }\n                    else -> items(posts, key = { it.id }) { post ->\n                        PostCard(\n                            post = post,\n                            isMine = post.authorId == safety.userId,\n                            onLike = { vm.toggleLike(post.id) },\n                            onReport = { reportTarget = post },\n                            onBlock = { blockTarget = post },\n                            onHide = { vm.hidePost(post.id) },\n                            onDelete = { deleteTarget = post }\n                        )\n                    }\n                }\n            }\n            ExtendedFloatingActionButton(\n                onClick = { if (safety.termsAccepted) showForm = true else showTerms = true },\n                modifier = Modifier.align(Alignment.BottomEnd).padding(16.dp)\n            ) { Text("➕  أضف دائرتك") }\n        }\n\n        SnackbarHost(snack, Modifier.align(Alignment.BottomCenter).padding(bottom = 80.dp))\n    }\n\n    // ---- الحوارات\n    if (showTerms) {\n        TermsDialog(\n            acceptLabel = if (safety.termsAccepted) "حسناً" else "أوافق وأتابع",\n            onAccept = {\n                if (!safety.termsAccepted) {\n                    vm.acceptTerms()\n                    showForm = true\n                }\n                showTerms = false\n            },\n            onDismiss = { showTerms = false }\n        )\n    }\n    reportTarget?.let { post ->\n        ReportDialog(\n            onDismiss = { reportTarget = null },\n            onSubmit = { reason, details -> vm.report(post, reason, details); reportTarget = null }\n        )\n    }\n    blockTarget?.let { post ->\n        ConfirmDialog(\n            title = stringResource(R.string.community_block_confirm_title, post.author),\n            text = "لن تظهر لك منشورات هذا المستخدم بعد الآن. يمكنك إلغاء الحظر من «الأمان والمحظورون».",\n            confirmLabel = "حظر",\n            onConfirm = { vm.blockUser(post); blockTarget = null },\n            onDismiss = { blockTarget = null }\n        )\n    }\n    deleteTarget?.let { post ->\n        ConfirmDialog(\n            title = "حذف منشورك؟",\n            text = "سيُحذف المنشور وصورته نهائياً.",\n            confirmLabel = "حذف",\n            onConfirm = { vm.deleteOwn(post); deleteTarget = null },\n            onDismiss = { deleteTarget = null }\n        )\n    }\n    if (showSafety) {\n        SafetyDialog(\n            safety = safety,\n            onUnblock = vm::unblockUser,\n            onRestoreHidden = vm::restoreHidden,\n            onShowTerms = { showSafety = false; showTerms = true },\n            onDismiss = { showSafety = false }\n        )\n    }\n}\n\n// ===================================================================== الرأس + التصفية\n\n@Composable\nprivate fun Header(\n    filter: CircuitCategory?,\n    safetyCount: Int,\n    onFilter: (CircuitCategory?) -> Unit,\n    onSafety: () -> Unit\n) {\n    Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {\n        Text(\n            "مجتمع الاختراعات والدوائر",\n            style = MaterialTheme.typography.titleLarge,\n            fontWeight = FontWeight.Bold\n        )\n        Text(\n            "شارك دائرتك ومخططاتك (ESP32، ماغنومتر، جراديومتر…) واطّلع على تجارب الآخرين",\n            style = MaterialTheme.typography.bodySmall,\n            color = MaterialTheme.colorScheme.onSurfaceVariant\n        )\n        TextButton(onClick = onSafety) {\n            Text(stringResource(R.string.community_safety_count, safetyCount))\n        }\n        LazyRow(horizontalArrangement = Arrangement.spacedBy(8.dp)) {\n            item {\n                FilterChip(selected = filter == null, onClick = { onFilter(null) }, label = { Text("الكل") })\n            }\n            items(CircuitCategory.entries) { c ->\n                FilterChip(selected = filter == c, onClick = { onFilter(c) }, label = { Text(c.label) })\n            }\n        }\n    }\n}\n\n// ===================================================================== بطاقة المشاركة\n\n@OptIn(ExperimentalLayoutApi::class)\n@Composable\nprivate fun PostCard(\n    post: CircuitPost,\n    isMine: Boolean,\n    onLike: () -> Unit,\n    onReport: () -> Unit,\n    onBlock: () -> Unit,\n    onHide: () -> Unit,\n    onDelete: () -> Unit\n) {\n    var expanded by rememberSaveable(post.id) { mutableStateOf(false) }\n    var menu by remember { mutableStateOf(false) }\n\n    Card(onClick = { expanded = !expanded }, modifier = Modifier.fillMaxWidth()) {\n        Column {\n            post.imagePath?.let { path ->\n                // رابط Storage (downloadUrl) أو مسار محلي: Coil يتولى التحميل والتخزين المؤقت\n                AsyncImage(\n                    model = path,\n                    contentDescription = post.title,\n                    contentScale = ContentScale.Crop,\n                    modifier = Modifier.fillMaxWidth().height(180.dp)\n                )\n            }\n            Column(Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {\n                Row(verticalAlignment = Alignment.CenterVertically) {\n                    Tag(post.category.label)\n                    Spacer(Modifier.weight(1f))\n                    Text(\n                        formatDate(post.createdAtMs),\n                        style = MaterialTheme.typography.labelSmall,\n                        color = MaterialTheme.colorScheme.onSurfaceVariant\n                    )\n                    Box {\n                        IconButton(onClick = { menu = true }) { Text("⋮", fontSize = 20.sp) }\n                        DropdownMenu(expanded = menu, onDismissRequest = { menu = false }) {\n                            if (isMine) {\n                                DropdownMenuItem(\n                                    text = { Text("🗑 حذف منشوري") },\n                                    onClick = { menu = false; onDelete() }\n                                )\n                            } else {\n                                DropdownMenuItem(\n                                    text = { Text("🙈 إخفاء المنشور") },\n                                    onClick = { menu = false; onHide() }\n                                )\n                            }\n                        }\n                    }\n                }\n                Text(post.title, style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Bold)\n                Text(\n                    post.description,\n                    style = MaterialTheme.typography.bodyMedium,\n                    maxLines = if (expanded) Int.MAX_VALUE else 3,\n                    overflow = TextOverflow.Ellipsis\n                )\n                if (post.components.isNotEmpty()) {\n                    val shown = if (expanded) post.components else post.components.take(4)\n                    FlowRow(\n                        horizontalArrangement = Arrangement.spacedBy(6.dp),\n                        verticalArrangement = Arrangement.spacedBy(6.dp)\n                    ) {\n                        shown.forEach { Tag(it) }\n                        if (!expanded && post.components.size > 4) Tag(stringResource(R.string.community_more_components, post.components.size - 4))\n                    }\n                }\n                Row(verticalAlignment = Alignment.CenterVertically) {\n                    Text(\n                        if (isMine) "👤 أنت" else stringResource(R.string.community_author, post.author),\n                        style = MaterialTheme.typography.labelMedium,\n                        color = MaterialTheme.colorScheme.onSurfaceVariant\n                    )\n                    TextButton(onClick = onLike) {\n                        Text((if (post.likedByMe) "❤️ " else "🤍 ") + post.likes)\n                    }\n                    Spacer(Modifier.weight(1f))\n                    if (!isMine) {\n                        Column(horizontalAlignment = Alignment.End) {\n                            TextButton(onClick = onReport) { Text("🚩 إبلاغ عن المنشور") }\n                            TextButton(onClick = onBlock) { Text("🚫 حظر المستخدم") }\n                        }\n                    }\n                }\n            }\n        }\n    }\n}\n\n@Composable\nprivate fun Tag(text: String) {\n    Surface(shape = RoundedCornerShape(50), color = MaterialTheme.colorScheme.secondaryContainer) {\n        Text(text, Modifier.padding(horizontal = 10.dp, vertical = 4.dp), fontSize = 12.sp)\n    }\n}\n\n// ===================================================================== نموذج الإضافة\n\n@OptIn(ExperimentalLayoutApi::class)\n@Composable\nprivate fun CircuitForm(\n    saving: Boolean,\n    onCancel: () -> Unit,\n    onSubmit: (NewCircuit) -> Unit,\n    modifier: Modifier = Modifier\n) {\n    val ctx = LocalContext.current\n    var title by rememberSaveable { mutableStateOf("") }\n    var description by rememberSaveable { mutableStateOf("") }\n    var author by rememberSaveable { mutableStateOf("") }\n    var componentsText by rememberSaveable { mutableStateOf("") }\n    var category by rememberSaveable { mutableStateOf(CircuitCategory.ESP32) }\n    var imageUri by rememberSaveable { mutableStateOf<Uri?>(null) }\n    var tried by rememberSaveable { mutableStateOf(false) }\n\n    val picker = rememberLauncherForActivityResult(ActivityResultContracts.PickVisualMedia()) { uri ->\n        if (uri != null) imageUri = uri\n    }\n\n    val components = parseComponents(componentsText)\n    val titleOk = title.trim().length >= 3\n    val descOk = description.trim().length >= 10\n    val clean = ContentFilter.isAllowed(title, description, author, componentsText)\n\n    Column(\n        modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(16.dp),\n        verticalArrangement = Arrangement.spacedBy(12.dp)\n    ) {\n        Text("أضف دائرتك أو اختراعك", style = MaterialTheme.typography.titleLarge, fontWeight = FontWeight.Bold)\n\n        OutlinedTextField(\n            value = title, onValueChange = { if (it.length <= ContentFilter.MAX_TITLE) title = it },\n            label = { Text("العنوان") }, singleLine = true,\n            isError = tried && !titleOk,\n            supportingText = { if (tried && !titleOk) Text("3 أحرف على الأقل") },\n            modifier = Modifier.fillMaxWidth()\n        )\n\n        Text("التصنيف", style = MaterialTheme.typography.labelLarge)\n        FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp)) {\n            CircuitCategory.entries.forEach { c ->\n                FilterChip(selected = category == c, onClick = { category = c }, label = { Text(c.label) })\n            }\n        }\n\n        OutlinedTextField(\n            value = description, onValueChange = { if (it.length <= ContentFilter.MAX_DESCRIPTION) description = it },\n            label = { Text("الوصف (فكرة العمل، التوصيلات، الملاحظات)") }, minLines = 4,\n            isError = tried && (!descOk || !clean),\n            supportingText = {\n                if (tried && !clean) Text("النص يحتوي عبارات غير مسموحة بحسب شروط المجتمع")\n                else if (tried && !descOk) Text("10 أحرف على الأقل")\n            },\n            modifier = Modifier.fillMaxWidth()\n        )\n\n        OutlinedTextField(\n            value = componentsText, onValueChange = { if (it.length <= ContentFilter.MAX_COMPONENTS_TEXT) componentsText = it },\n            label = { Text("المكونات (افصل بينها بفاصلة أو سطر جديد)") }, minLines = 2,\n            modifier = Modifier.fillMaxWidth()\n        )\n        if (components.isNotEmpty()) {\n            FlowRow(\n                horizontalArrangement = Arrangement.spacedBy(6.dp),\n                verticalArrangement = Arrangement.spacedBy(6.dp)\n            ) { components.forEach { Tag(it) } }\n        }\n\n        OutlinedTextField(\n            value = author, onValueChange = { if (it.length <= ContentFilter.MAX_AUTHOR) author = it },\n            label = { Text("اسمك (اختياري)") }, singleLine = true,\n            modifier = Modifier.fillMaxWidth()\n        )\n\n        // صورة أو مخطط\n        val uri = imageUri\n        if (uri != null) {\n            val bmp = rememberBitmap(uri) { decodeSampled({ ctx.contentResolver.openInputStream(uri) }, 1024) }\n            if (bmp != null) {\n                Image(\n                    bitmap = bmp,\n                    contentDescription = "الصورة المختارة",\n                    contentScale = ContentScale.Crop,\n                    modifier = Modifier.fillMaxWidth().height(180.dp).clip(RoundedCornerShape(12.dp))\n                )\n            }\n            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {\n                OutlinedButton(onClick = {\n                    picker.launch(PickVisualMediaRequest(ActivityResultContracts.PickVisualMedia.ImageOnly))\n                }) { Text("تغيير الصورة") }\n                TextButton(onClick = { imageUri = null }) { Text("إزالة") }\n            }\n        } else {\n            OutlinedButton(\n                onClick = { picker.launch(PickVisualMediaRequest(ActivityResultContracts.PickVisualMedia.ImageOnly)) },\n                modifier = Modifier.fillMaxWidth()\n            ) { Text("📷  اختر صورة أو مخطط الدائرة") }\n        }\n\n        Text(\n            "بالنشر توافق على شروط المجتمع: يُمنع المحتوى المسيء أو الخطِر أو المخالف للحقوق، ويمكن للآخرين الإبلاغ عنه.",\n            style = MaterialTheme.typography.labelSmall,\n            color = MaterialTheme.colorScheme.onSurfaceVariant\n        )\n\n        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(8.dp)) {\n            OutlinedButton(onClick = onCancel, enabled = !saving, modifier = Modifier.weight(1f)) { Text("إلغاء") }\n            Button(\n                onClick = {\n                    tried = true\n                    if (titleOk && descOk && clean) {\n                        onSubmit(NewCircuit(title, description, author, category, components, imageUri))\n                    }\n                },\n                enabled = !saving,\n                modifier = Modifier.weight(1f)\n            ) { Text(if (saving) "جارٍ النشر…" else "نشر") }\n        }\n    }\n}\n\n// ===================================================================== حوارات الأمان\n\nprivate const val TERMS_TEXT =\n    "بنشرك أي محتوى في المجتمع فإنك توافق على التالي:\\n\\n" +\n    "• يُمنع المحتوى الجنسي أو الفاضح، وخطاب الكراهية والتحرش والتنمّر والتهديد والعنف.\\n\\n" +\n    "• يُمنع نشر تعليمات صنع الأسلحة أو المتفجرات، أو دوائر مصمَّمة لإيذاء الأشخاص أو التجسس عليهم أو تعطيل الخدمات.\\n\\n" +\n    "• يُمنع المحتوى المزعج أو المضلِّل أو المنتحِل، وانتهاك حقوق الملكية الفكرية.\\n\\n" +\n    "• لا تنشر معلومات شخصية لك أو لغيرك في الوصف أو الصور.\\n\\n" +\n    "• أنت المسؤول عمّا تنشره وتؤكد أن لك الحق في نشره.\\n\\n" +\n    "• يمكن لأي مستخدم الإبلاغ عن أي منشور وحظر أي مستخدم من قائمة ⋮ في المنشور. " +\n    "ويحق لنا حذف المحتوى المخالف وإيقاف أصحابه دون إشعار مسبق. لا تسامح مع المحتوى المسيء."\n\n@Composable\nprivate fun TermsDialog(acceptLabel: String, onAccept: () -> Unit, onDismiss: () -> Unit) {\n    AlertDialog(\n        onDismissRequest = onDismiss,\n        title = { Text("شروط المجتمع") },\n        text = { Column(Modifier.verticalScroll(rememberScrollState())) { Text(TERMS_TEXT) } },\n        confirmButton = { Button(onClick = onAccept) { Text(acceptLabel) } },\n        dismissButton = { TextButton(onClick = onDismiss) { Text("إلغاء") } }\n    )\n}\n\n@Composable\nprivate fun ReportDialog(onDismiss: () -> Unit, onSubmit: (ReportReason, String) -> Unit) {\n    var reason by remember { mutableStateOf<ReportReason?>(null) }\n    var details by remember { mutableStateOf("") }\n    AlertDialog(\n        onDismissRequest = onDismiss,\n        title = { Text("الإبلاغ عن المنشور") },\n        text = {\n            Column(Modifier.verticalScroll(rememberScrollState()), verticalArrangement = Arrangement.spacedBy(4.dp)) {\n                ReportReason.entries.forEach { r ->\n                    Row(\n                        Modifier.fillMaxWidth().clickable { reason = r },\n                        verticalAlignment = Alignment.CenterVertically\n                    ) {\n                        RadioButton(selected = reason == r, onClick = { reason = r })\n                        Text(r.label, style = MaterialTheme.typography.bodyMedium)\n                    }\n                }\n                OutlinedTextField(\n                    value = details,\n                    onValueChange = { if (it.length <= 300) details = it },\n                    label = { Text("تفاصيل إضافية (اختياري)") },\n                    minLines = 2,\n                    modifier = Modifier.fillMaxWidth()\n                )\n            }\n        },\n        confirmButton = {\n            Button(onClick = { reason?.let { onSubmit(it, details) } }, enabled = reason != null) {\n                Text("إرسال البلاغ")\n            }\n        },\n        dismissButton = { TextButton(onClick = onDismiss) { Text("إلغاء") } }\n    )\n}\n\n@Composable\nprivate fun ConfirmDialog(\n    title: String,\n    text: String,\n    confirmLabel: String,\n    onConfirm: () -> Unit,\n    onDismiss: () -> Unit\n) {\n    AlertDialog(\n        onDismissRequest = onDismiss,\n        title = { Text(title) },\n        text = { Text(text) },\n        confirmButton = { Button(onClick = onConfirm) { Text(confirmLabel) } },\n        dismissButton = { TextButton(onClick = onDismiss) { Text("إلغاء") } }\n    )\n}\n\n/** إدارة المحظورين والمنشورات المخفية + إعادة قراءة الشروط. */\n@Composable\nprivate fun SafetyDialog(\n    safety: SafetyState,\n    onUnblock: (String) -> Unit,\n    onRestoreHidden: () -> Unit,\n    onShowTerms: () -> Unit,\n    onDismiss: () -> Unit\n) {\n    AlertDialog(\n        onDismissRequest = onDismiss,\n        title = { Text("الأمان والمحظورون") },\n        text = {\n            Column(Modifier.verticalScroll(rememberScrollState()), verticalArrangement = Arrangement.spacedBy(8.dp)) {\n                Text("المستخدمون المحظورون", style = MaterialTheme.typography.labelLarge)\n                if (safety.blocked.isEmpty()) {\n                    Text(\n                        "لا يوجد مستخدمون محظورون.",\n                        style = MaterialTheme.typography.bodySmall,\n                        color = MaterialTheme.colorScheme.onSurfaceVariant\n                    )\n                }\n                safety.blocked.forEach { b ->\n                    Row(verticalAlignment = Alignment.CenterVertically) {\n                        Text(stringResource(R.string.community_blocked_name, b.name), Modifier.weight(1f))\n                        TextButton(onClick = { onUnblock(b.id) }) { Text("إلغاء الحظر") }\n                    }\n                }\n                HorizontalDivider()\n                Text(stringResource(R.string.community_hidden_count, safety.hiddenPostIds.size), style = MaterialTheme.typography.labelLarge)\n                OutlinedButton(\n                    onClick = onRestoreHidden,\n                    enabled = safety.hiddenPostIds.isNotEmpty(),\n                    modifier = Modifier.fillMaxWidth()\n                ) { Text("إظهار المنشورات المخفية") }\n                HorizontalDivider()\n                TextButton(onClick = onShowTerms) { Text("📄 قراءة شروط المجتمع") }\n            }\n        },\n        confirmButton = { TextButton(onClick = onDismiss) { Text("إغلاق") } }\n    )\n}\n\n// ===================================================================== أدوات\n\nprivate fun parseComponents(text: String): List<String> =\n    text.split(\',\', \'،\', \'\\n\').map { it.trim() }.filter { it.isNotEmpty() }.distinct()\n\nprivate fun formatDate(ms: Long): String =\n    SimpleDateFormat("yyyy-MM-dd", Locale.US).format(Date(ms))\n\n/** ذاكرة مؤقتة صغيرة للصور المفكوكة كي لا يُعاد فك ترميزها عند التمرير في القائمة. */\nprivate val bitmapCache = LruCache<String, ImageBitmap>(24)\n\n@Composable\nprivate fun rememberBitmap(key: Any, load: () -> Bitmap?): ImageBitmap? {\n    val k = key.toString()\n    var bmp by remember(k) { mutableStateOf<ImageBitmap?>(bitmapCache.get(k)) }\n    LaunchedEffect(k) {\n        if (bmp == null) {\n            val loaded = withContext(Dispatchers.IO) { load()?.asImageBitmap() }\n            if (loaded != null) {\n                bitmapCache.put(k, loaded)\n                bmp = loaded\n            }\n        }\n    }\n    return bmp\n}\n', 'app/src/main/java/io/mycompany/gradiometer/i18n/AppLanguage.kt': 'package io.mycompany.gradiometer.i18n\n\nimport android.content.Context\nimport androidx.appcompat.app.AppCompatDelegate\nimport androidx.compose.material3.LocalTextStyle\nimport androidx.compose.runtime.Composable\nimport androidx.compose.runtime.getValue\nimport androidx.compose.runtime.mutableStateOf\nimport androidx.compose.runtime.setValue\nimport androidx.compose.ui.Modifier\nimport androidx.compose.ui.graphics.Color\nimport androidx.compose.ui.res.stringResource\nimport androidx.compose.ui.text.TextLayoutResult\nimport androidx.compose.ui.text.TextStyle\nimport androidx.compose.ui.text.font.FontFamily\nimport androidx.compose.ui.text.font.FontStyle\nimport androidx.compose.ui.text.font.FontWeight\nimport androidx.compose.ui.text.style.TextAlign\nimport androidx.compose.ui.text.style.TextDecoration\nimport androidx.compose.ui.text.style.TextOverflow\nimport androidx.compose.ui.unit.TextUnit\nimport androidx.core.os.LocaleListCompat\n\n/** Uses AndroidX per-app locales; translations live in values/strings.xml and values-ar/strings.xml. */\nobject AppLanguage {\n    private const val PREFS = "app_language_prefs"\n    private const val KEY_ENGLISH = "english"\n    var english by mutableStateOf(false)\n        private set\n\n    fun init(context: Context) {\n        english = context.applicationContext.getSharedPreferences(PREFS, Context.MODE_PRIVATE).getBoolean(KEY_ENGLISH, false)\n        applyLocale(english)\n    }\n\n    fun set(context: Context, useEnglish: Boolean) {\n        english = useEnglish\n        context.applicationContext.getSharedPreferences(PREFS, Context.MODE_PRIVATE).edit().putBoolean(KEY_ENGLISH, useEnglish).apply()\n        applyLocale(useEnglish)\n    }\n\n    private fun applyLocale(useEnglish: Boolean) {\n        AppCompatDelegate.setApplicationLocales(LocaleListCompat.forLanguageTags(if (useEnglish) "en" else "ar"))\n    }\n}\n\n/** Resolve the generated Android string resource for a literal UI string. */\n@Composable\nfun localizedString(text: String): String {\n    // Dynamic Kotlin strings must use stringResource(id, args...) at their call site.\n    if (\'$\' in text || \'{\' in text) return text\n    val id = StringResourceMap.ids[text] ?: return text\n    return stringResource(id = id)\n}\n\n/** Text adapter retained for existing Compose call sites; actual text is resolved from Android resources. */\n@Composable\nfun Text(\n    text: String,\n    modifier: Modifier = Modifier,\n    color: Color = Color.Unspecified,\n    fontSize: TextUnit = TextUnit.Unspecified,\n    fontStyle: FontStyle? = null,\n    fontWeight: FontWeight? = null,\n    fontFamily: FontFamily? = null,\n    letterSpacing: TextUnit = TextUnit.Unspecified,\n    textDecoration: TextDecoration? = null,\n    textAlign: TextAlign? = null,\n    lineHeight: TextUnit = TextUnit.Unspecified,\n    overflow: TextOverflow = TextOverflow.Clip,\n    softWrap: Boolean = true,\n    maxLines: Int = Int.MAX_VALUE,\n    minLines: Int = 1,\n    onTextLayout: ((TextLayoutResult) -> Unit)? = null,\n    style: TextStyle = LocalTextStyle.current\n) {\n    androidx.compose.material3.Text(\n        text = localizedString(text), modifier = modifier, color = color, fontSize = fontSize,\n        fontStyle = fontStyle, fontWeight = fontWeight, fontFamily = fontFamily,\n        letterSpacing = letterSpacing, textDecoration = textDecoration, textAlign = textAlign,\n        lineHeight = lineHeight, overflow = overflow, softWrap = softWrap, maxLines = maxLines,\n        minLines = minLines, onTextLayout = onTextLayout, style = style\n    )\n}\n\n/** Appearance preference (light by default / dark). */\nobject AppTheme {\n    private const val PREFS = "app_theme_prefs"\n    private const val KEY_DARK = "dark"\n    var dark by mutableStateOf(false)\n        private set\n    fun init(context: Context) { dark = context.applicationContext.getSharedPreferences(PREFS, Context.MODE_PRIVATE).getBoolean(KEY_DARK, false) }\n    fun set(context: Context, useDark: Boolean) {\n        dark = useDark\n        context.applicationContext.getSharedPreferences(PREFS, Context.MODE_PRIVATE).edit().putBoolean(KEY_DARK, useDark).apply()\n    }\n}\n', 'app/src/main/java/io/mycompany/gradiometer/i18n/LanguageScreen.kt': 'package io.mycompany.gradiometer.i18n\n\nimport androidx.compose.foundation.layout.Arrangement\nimport androidx.compose.foundation.layout.Column\nimport androidx.compose.foundation.layout.Row\nimport androidx.compose.foundation.layout.fillMaxSize\nimport androidx.compose.foundation.layout.fillMaxWidth\nimport androidx.compose.foundation.layout.padding\nimport androidx.compose.foundation.rememberScrollState\nimport androidx.compose.foundation.verticalScroll\nimport androidx.compose.material3.AlertDialog\nimport androidx.compose.material3.Button\nimport androidx.compose.material3.CircularProgressIndicator\nimport androidx.compose.material3.MaterialTheme\nimport androidx.compose.material3.OutlinedButton\nimport androidx.compose.material3.Switch\nimport androidx.compose.material3.TextButton\nimport androidx.compose.runtime.Composable\nimport androidx.compose.runtime.getValue\nimport androidx.compose.runtime.mutableStateOf\nimport androidx.compose.runtime.remember\nimport androidx.compose.runtime.rememberCoroutineScope\nimport androidx.compose.runtime.setValue\nimport androidx.compose.ui.Alignment\nimport androidx.compose.ui.Modifier\nimport androidx.compose.ui.platform.LocalContext\nimport androidx.compose.ui.platform.LocalClipboardManager\nimport androidx.compose.ui.text.AnnotatedString\nimport androidx.compose.ui.res.stringResource\nimport androidx.compose.ui.text.font.FontWeight\nimport androidx.compose.ui.unit.dp\nimport io.mycompany.gradiometer.community.AccountDeletion\nimport com.google.firebase.auth.FirebaseAuth\nimport kotlinx.coroutines.launch\n\n/** Language, appearance and account controls. */\n@Composable\nfun LanguageScreen(modifier: Modifier = Modifier) {\n    val ctx = LocalContext.current\n    val scope = rememberCoroutineScope()\n    val clipboard = LocalClipboardManager.current\n    val currentUser = FirebaseAuth.getInstance().currentUser\n    val userUid = currentUser?.uid\n    val isAnonymous = currentUser?.isAnonymous == true\n    var webDeletionToken by remember { mutableStateOf<String?>(null) }\n    var creatingToken by remember { mutableStateOf(false) }\n    val english = AppLanguage.english\n    var confirmDelete by remember { mutableStateOf(false) }\n    var deleting by remember { mutableStateOf(false) }\n    var resultMessage by remember { mutableStateOf<String?>(null) }\n    var resultIsError by remember { mutableStateOf(false) }\n\n    Column(\n        modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(16.dp),\n        verticalArrangement = Arrangement.spacedBy(12.dp)\n    ) {\n        Text("لغة التطبيق", style = MaterialTheme.typography.titleLarge, fontWeight = FontWeight.Bold)\n        Text("اختر اللغة، وسيتغير التطبيق كله فوراً (النصوص واتجاه الواجهة).")\n        LanguageChoice(label = "العربية", selected = !english, onClick = { AppLanguage.set(ctx, false) })\n        LanguageChoice(label = "English", selected = english, onClick = { AppLanguage.set(ctx, true) })\n\n        Row(Modifier.fillMaxWidth().padding(top = 12.dp), verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.SpaceBetween) {\n            Column(Modifier.weight(1f)) {\n                Text("الوضع الداكن", style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Bold)\n                Text("مظهر داكن لكل شاشات التطبيق.", style = MaterialTheme.typography.bodySmall)\n            }\n            Switch(checked = AppTheme.dark, onCheckedChange = { AppTheme.set(ctx, it) })\n        }\n\n        Button(onClick = { confirmDelete = true }, enabled = !deleting, modifier = Modifier.fillMaxWidth()) {\n            Text(if (deleting) "جارٍ حذف الحساب…" else "حذف حسابي")\n        }\n        if (!userUid.isNullOrBlank()) {\n            Text(stringResource(R.string.account_uid, userUid), style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)\n            OutlinedButton(onClick = { clipboard.setText(AnnotatedString(userUid)) }, modifier = Modifier.fillMaxWidth()) {\n                Text("نسخ UID")\n            }\n            if (isAnonymous) {\n                OutlinedButton(\n                    onClick = {\n                        scope.launch {\n                            creatingToken = true\n                            try {\n                                webDeletionToken = AccountDeletion().createAnonymousDeletionToken()\n                            } catch (e: Exception) {\n                                resultIsError = true\n                                resultMessage = "تعذّر إنشاء رمز الحذف. تحقق من الاتصال ثم حاول مجدداً."\n                            } finally { creatingToken = false }\n                        }\n                    }, enabled = !creatingToken, modifier = Modifier.fillMaxWidth()\n                ) { Text(if (creatingToken) "جارٍ إنشاء رمز الحذف…" else "إنشاء رمز حذف الحساب عبر الويب") }\n                webDeletionToken?.let { token ->\n                    Text("انسخ هذا الرمز واستخدمه في صفحة حذف الحساب. صالح لمدة 30 دقيقة ولمرة واحدة.", style = MaterialTheme.typography.bodySmall)\n                    OutlinedButton(onClick = { clipboard.setText(AnnotatedString(token)) }, modifier = Modifier.fillMaxWidth()) { Text("نسخ رمز الحذف") }\n                }\n            }\n        }\n    }\n\n    if (confirmDelete) {\n        AlertDialog(\n            onDismissRequest = { if (!deleting) confirmDelete = false },\n            title = { Text("تأكيد حذف الحساب") },\n            text = { Text("هل تريد حذف حسابك نهائياً؟ سيتم حذف ملفك الشخصي ومنشوراتك وصورك وبيانات المصادقة. لا يمكن التراجع عن هذه العملية.") },\n            confirmButton = {\n                TextButton(enabled = !deleting, onClick = {\n                    scope.launch {\n                        deleting = true\n                        try {\n                            AccountDeletion().deleteCurrentAccount()\n                            FirebaseAuth.getInstance().signOut()\n                            confirmDelete = false\n                            resultIsError = false\n                            resultMessage = "تم حذف الحساب بنجاح."\n                        } catch (e: Exception) {\n                            resultIsError = true\n                            resultMessage = "تعذّر حذف الحساب. تحقق من الاتصال ثم حاول مجدداً."\n                        } finally { deleting = false }\n                    }\n                }) { if (deleting) CircularProgressIndicator() else Text("حذف الحساب") }\n            },\n            dismissButton = { TextButton(enabled = !deleting, onClick = { confirmDelete = false }) { Text("إلغاء") } }\n        )\n    }\n    resultMessage?.let { message ->\n        AlertDialog(onDismissRequest = { resultMessage = null }, title = { Text(if (resultIsError) "تعذّر تنفيذ العملية" else "تم") }, text = { Text(message) }, confirmButton = { TextButton(onClick = { resultMessage = null }) { Text("حسناً") } })\n    }\n}\n\n@Composable\nprivate fun LanguageChoice(label: String, selected: Boolean, onClick: () -> Unit) {\n    val shown = if (selected) "✓  " + label else label\n    if (selected) Button(onClick = onClick, modifier = Modifier.fillMaxWidth()) { Text(shown) }\n    else OutlinedButton(onClick = onClick, modifier = Modifier.fillMaxWidth()) { Text(shown) }\n}\n', 'functions/package.json': '{\n  "name": "gradiometer-functions",\n  "private": true,\n  "engines": { "node": "20" },\n  "main": "index.js",\n  "scripts": { "lint": "eslint .", "serve": "firebase emulators:start --only functions,firestore,storage", "deploy": "firebase deploy --only functions" },\n  "dependencies": { "firebase-admin": "^13.0.2", "firebase-functions": "^6.3.2" }\n}\n', 'functions/index.js': 'const { onCall, HttpsError } = require("firebase-functions/v2/https");\nconst { initializeApp, getApps } = require("firebase-admin/app");\nconst { getAuth } = require("firebase-admin/auth");\nconst { getFirestore, FieldValue } = require("firebase-admin/firestore");\nconst { getStorage } = require("firebase-admin/storage");\nconst { getAppCheck } = require("firebase-admin/app-check");\nconst crypto = require("node:crypto");\n\n// This Functions code is deployed to the Gradiometer Firebase project only.\nif (!getApps().length) initializeApp();\nconst db = getFirestore();\nconst auth = getAuth();\nconst storage = getStorage();\nconst requireUser = (request) => { if (!request.auth) throw new HttpsError("unauthenticated", "Sign-in required"); return request.auth.uid; };\n\n// Server-side mirror of app/src/main/java/.../community/ContentFilter.kt.\nconst CONTENT_FILTER_BANNED = [\n  "porn", "nudes", "sex video", "child porn",\n  "bomb making", "build a bomb", "make a bomb", "pipe bomb", "kill yourself",\n  "سكس", "إباحي", "اباحي", "عبوة ناسفة", "صناعة قنبلة", "صنع قنبلة", "صنع متفجرات", "اقتل نفسك"\n];\nfunction isAllowedContent(...values) {\n  const text = values.filter((v) => typeof v === "string").join(" ").toLocaleLowerCase("en-US");\n  return !CONTENT_FILTER_BANNED.some((term) => text.includes(term));\n}\n\nexports.reportCircuit = onCall(async (request) => {\n  const uid = requireUser(request);\n  const { postId, reason, details = "" } = request.data || {};\n  const allowedReasons = ["SPAM", "INAPPROPRIATE", "DANGEROUS", "HARASSMENT", "COPYRIGHT", "OTHER"];\n  if (typeof postId !== "string" || !postId || typeof reason !== "string" || !allowedReasons.includes(reason) || typeof details !== "string" || details.length > 300) {\n    throw new HttpsError("invalid-argument", "Invalid report");\n  }\n  const postRef = db.collection("circuits").doc(postId);\n  const reportRef = db.collection("reports").doc();\n  await db.runTransaction(async (tx) => {\n    const post = await tx.get(postRef);\n    if (!post.exists) throw new HttpsError("not-found", "Post not found");\n    const postData = post.data() || {};\n    const components = Array.isArray(postData.components) ? postData.components : [];\n    // Repeat ContentFilter on the server. If the reported post bypassed the client filter,\n    // hide it immediately while still accepting the report for moderator review.\n    const contentAllowed = isAllowedContent(postData.title, postData.description, postData.author, ...components);\n    const existing = await tx.get(db.collection("reports").where("postId", "==", postId).where("reporterId", "==", uid).limit(1));\n    if (!existing.empty) throw new HttpsError("already-exists", "Already reported");\n    tx.create(reportRef, { reporterId: uid, postId, reason, details: details.trim(), status: "open", createdAt: FieldValue.serverTimestamp() });\n    const count = Number(post.get("reportCount") || 0) + 1;\n    const updates = { reportCount: count };\n    if (!contentAllowed) Object.assign(updates, { hidden: true, hiddenReason: "content_filter" });\n    else if (count >= 3) Object.assign(updates, { hidden: true, hiddenReason: "report_threshold" });\n    tx.update(postRef, updates);\n  });\n  return { ok: true };\n});\n\nexports.reviewCircuitReport = onCall(async (request) => {\n  requireUser(request);\n  if (request.auth.token.admin !== true) throw new HttpsError("permission-denied", "Admin only");\n  const { reportId, action } = request.data || {};\n  if (typeof reportId !== "string" || !["dismiss", "hide", "delete"].includes(action)) throw new HttpsError("invalid-argument", "Invalid review action");\n  const ref = db.collection("reports").doc(reportId);\n  const snap = await ref.get();\n  if (!snap.exists) throw new HttpsError("not-found", "Report not found");\n  const postRef = db.collection("circuits").doc(snap.get("postId"));\n  if (action === "hide") await postRef.update({ hidden: true, hiddenReason: "admin_review" });\n  if (action === "delete") await postRef.delete();\n  await ref.update({ status: action === "dismiss" ? "dismissed" : "resolved", reviewedBy: request.auth.uid, reviewedAt: FieldValue.serverTimestamp() });\n  return { ok: true };\n});\n\nasync function deleteAccountDataAndAuth(uid) {\n  // Delete authored posts in chunks to stay below Firestore\'s 500-write batch limit.\n  const circuits = await db.collection("circuits").where("authorId", "==", uid).get();\n  for (let i = 0; i < circuits.docs.length; i += 450) {\n    const batch = db.batch();\n    circuits.docs.slice(i, i + 450).forEach((doc) => batch.delete(doc.ref));\n    await batch.commit();\n  }\n  await db.collection("users").doc(uid).delete().catch((e) => { if (e.code !== 5) throw e; });\n  try { await storage.bucket().deleteFiles({ prefix: `circuit_images/${uid}/` }); }\n  catch (e) { if (e.code !== 404) throw e; }\n  await auth.deleteUser(uid);\n}\n\nexports.deleteMyAccount = onCall(async (request) => {\n  const uid = requireUser(request);\n  await deleteAccountDataAndAuth(uid);\n  return { ok: true };\n});\n\n// The authenticated app requests a short-lived, single-use proof. The raw token is\n// returned only to the currently authenticated user; only its SHA-256 hash is stored.\nexports.createAnonymousDeletionToken = onCall(async (request) => {\n  const uid = requireUser(request);\n  if (request.auth.token.firebase?.sign_in_provider !== "anonymous") {\n    throw new HttpsError("failed-precondition", "This flow is only for anonymous accounts");\n  }\n  const token = crypto.randomBytes(32).toString("base64url");\n  const tokenHash = crypto.createHash("sha256").update(token).digest("hex");\n  const now = Date.now();\n  await db.collection("deletion_tokens").doc(uid).set({\n    tokenHash,\n    createdAt: FieldValue.serverTimestamp(),\n    expiresAtMs: now + 30 * 60 * 1000\n  });\n  return { token, expiresAtMs: now + 30 * 60 * 1000 };\n});\n\n// Firebase App Check must be initialized on the web page with the Gradiometer\n// reCAPTCHA v3 provider. enforceAppCheck validates the callable\'s App Check token;\n// verifyToken below also verifies the explicitly supplied token bound to the form.\nexports.deleteAnonymousAccountByUid = onCall({ enforceAppCheck: true }, async (request) => {\n  const { uid, captchaToken, deletionToken } = request.data || {};\n  if (typeof uid !== "string" || !/^[A-Za-z0-9:_-]{1,128}$/.test(uid) ||\n      typeof captchaToken !== "string" || captchaToken.length < 20 ||\n      typeof deletionToken !== "string" || deletionToken.length < 20) {\n    throw new HttpsError("invalid-argument", "UID, App Check token and deletion authorization token are required");\n  }\n  try {\n    const verified = await getAppCheck().verifyToken(captchaToken);\n    if (!verified?.appId || verified.appId !== request.app?.appId) throw new Error("App Check token does not match the calling web app");\n  } catch (_) {\n    throw new HttpsError("permission-denied", "App Check verification failed");\n  }\n\n  const tokenRef = db.collection("deletion_tokens").doc(uid);\n  const requestRef = db.collection("deletion_requests").doc(uid);\n  const suppliedHash = crypto.createHash("sha256").update(deletionToken).digest("hex");\n  const now = Date.now();\n  await db.runTransaction(async (tx) => {\n    const tokenSnap = await tx.get(tokenRef);\n    const requestSnap = await tx.get(requestRef);\n    if (!tokenSnap.exists || tokenSnap.get("expiresAtMs") < now || tokenSnap.get("tokenHash") !== suppliedHash) {\n      throw new HttpsError("permission-denied", "Invalid or expired deletion authorization token");\n    }\n    const previousAt = requestSnap.exists ? requestSnap.get("requestedAtMs") : 0;\n    if (previousAt && now - previousAt < 24 * 60 * 60 * 1000) {\n      throw new HttpsError("resource-exhausted", "A deletion request was already processed in the last 24 hours");\n    }\n    tx.set(requestRef, { requestedAtMs: now, status: "processing", source: "anonymous_web", createdAt: FieldValue.serverTimestamp() });\n    tx.delete(tokenRef);\n  });\n\n  try {\n    const user = await auth.getUser(uid);\n    if (user.providerData.length !== 0) {\n      throw new HttpsError("failed-precondition", "This account is no longer anonymous; use the linked sign-in method");\n    }\n    await deleteAccountDataAndAuth(uid);\n    await requestRef.update({ status: "completed", completedAt: FieldValue.serverTimestamp() });\n    return { ok: true };\n  } catch (error) {\n    await requestRef.update({ status: "failed", failedAt: FieldValue.serverTimestamp() }).catch(() => {});\n    if (error instanceof HttpsError) throw error;\n    throw new HttpsError("internal", "Account deletion could not be completed");\n  }\n});\n', 'firebase.json': '{\n  "functions": [\n    {\n      "source": "functions",\n      "codebase": "gradiometer"\n    }\n  ],\n  "firestore": {\n    "rules": "firestore.rules"\n  },\n  "storage": {\n    "rules": "storage.rules"\n  },\n  "hosting": {\n    "public": "public",\n    "ignore": [\n      "firebase.json",\n      "**/.*",\n      "**/node_modules/**"\n    ]\n  }\n}\n', 'privacy-policy.html': '<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Gradiometer Privacy Policy</title><h1>Gradiometer Privacy Policy</h1><p>Effective date: 6 November 2026</p><p>Gradiometer uses Bluetooth to communicate with a user-selected nearby measurement device. It may process Bluetooth device name and address, sensor readings, user-submitted post text and photos, Firebase authentication UID, and app/device diagnostics needed to operate the service.</p><p>We do not request or use precise location as a feature. Bluetooth permissions are used for nearby-device connection, not location tracking.</p><p>Community posts and photos are stored in Firebase services configured by the app operator. Users can request account deletion in the app; deletion removes their Firebase account, profile document, posts and uploaded post images, subject to legally required retention.</p><p>Purchases are processed by Google Play. Gradiometer does not receive full payment-card details. Google Play purchase records are used to restore the one-time connection unlock.</p><p>Contact: replace-this-with-your-support-email@example.com</p></html>', 'DATA_SAFETY_CHECKLIST.md': '# Google Play Data safety checklist — verify before submission\n\nThis is a preparation checklist, not a declaration. Confirm actual SDK and server behavior before submitting.\n\n- [ ] App functionality: Bluetooth device name/address and sensor readings.\n- [ ] User-generated content: community post text, components and user photos.\n- [ ] Account identifiers: Firebase Authentication UID.\n- [ ] Device identifiers/diagnostics: disclose only if collected by enabled SDKs or server logs.\n- [ ] Location: app does not intentionally request or use location; re-check Android permission and SDK behavior.\n- [ ] Purchases: Google Play handles payment details; app receives product ID, purchase token/state through Play Billing.\n- [ ] Data deletion: publish the hosted privacy policy and account-deletion URL; test callable deletion end-to-end.\n- [ ] Review Firebase, Crashlytics/Analytics (if enabled), hosting logs and third-party SDK declarations.\n', 'scripts/generate_store_assets.py': '#!/usr/bin/env python3\n"""Generate temporary Play Store icon and feature graphic. Requires Pillow."""\nfrom PIL import Image, ImageDraw, ImageFont\nfrom pathlib import Path\nOUT=Path("store-assets"); OUT.mkdir(exist_ok=True)\n# Temporary icon; replace with the approved brand artwork before publishing.\nim=Image.new("RGB",(512,512),(15,28,48)); d=ImageDraw.Draw(im)\nd.rounded_rectangle((55,55,457,457),radius=90,outline=(60,210,190),width=18)\nd.line((125,340,205,170,280,300,375,125),fill=(245,190,75),width=25)\nd.ellipse((185,150,225,190),fill=(245,190,75)); d.ellipse((355,105,395,145),fill=(60,210,190))\nim.save(OUT/"icon-512.png")\nfg=Image.new("RGB",(1024,500),(15,28,48)); fd=ImageDraw.Draw(fg)\nfd.rounded_rectangle((50,50,974,450),radius=40,outline=(60,210,190),width=8)\ntry: font=ImageFont.truetype("DejaVuSans-Bold.ttf",68)\nexcept OSError: font=ImageFont.load_default()\nfd.text((110,185),"GRADIOMETER",font=font,fill=(255,255,255))\nfd.text((115,285),"Magnetic field mapping",font=ImageFont.load_default(),fill=(60,210,190))\nfg.save(OUT/"feature-graphic-1024x500.png")\nprint("Generated temporary assets in",OUT)\n', '.github/workflows/android.yml': 'name: Android CI\non:\n  push:\n    branches: [ main, master ]\n  pull_request:\n    branches: [ main, master ]\njobs:\n  build:\n    runs-on: ubuntu-latest\n    steps:\n      - uses: actions/checkout@v4\n      - uses: actions/setup-java@v4\n        with: { distribution: temurin, java-version: \'17\' }\n      - uses: gradle/actions/setup-gradle@v4\n        with: { gradle-version: \'8.13\' }\n      - name: Decode Firebase config\n        env: { GOOGLE_SERVICES_JSON: \'${{ secrets.GOOGLE_SERVICES_JSON }}\' }\n        run: |\n          mkdir -p app\n          echo "$GOOGLE_SERVICES_JSON" | base64 -d > app/google-services.json\n      - name: Run unit tests\n        run: gradle testDebugUnitTest\n      - name: Build signed release bundle\n        env:\n          KEYSTORE_FILE: ${{ github.workspace }}/release.jks\n          KEYSTORE_PASSWORD: ${{ secrets.KEYSTORE_PASSWORD }}\n          KEY_ALIAS: ${{ secrets.KEY_ALIAS }}\n          KEY_PASSWORD: ${{ secrets.KEY_PASSWORD }}\n          KEYSTORE_BASE64: ${{ secrets.KEYSTORE_BASE64 }}\n        run: |\n          echo "$KEYSTORE_BASE64" | base64 -d > "$KEYSTORE_FILE"\n          gradle bundleRelease\n      - uses: actions/upload-artifact@v4\n        with: { name: gradiometer-release-aab, path: app/build/outputs/bundle/release/*.aab }\n', 'app/src/test/java/io/mycompany/gradiometer/bluetooth/AnalysisTest.kt': 'package io.mycompany.gradiometer.bluetooth\n\nimport org.junit.Assert.*\nimport org.junit.Test\n\nclass AnalysisTest {\n    @Test fun resampleEmptyReturnsNaNs() {\n        val out = resample(floatArrayOf(), 3)\n        assertEquals(3, out.size)\n        assertTrue(out.all { it.isNaN() })\n    }\n    @Test fun resampleOneValueRepeats() {\n        assertArrayEquals(floatArrayOf(7f, 7f, 7f), resample(floatArrayOf(7f), 3), 0.0001f)\n    }\n    @Test fun resampleInterpolates() {\n        assertArrayEquals(floatArrayOf(0f, 5f, 10f), resample(floatArrayOf(0f, 10f), 3), 0.0001f)\n    }\n    @Test fun analyzeGradientAndPeak() {\n        val a = analyze(listOf(floatArrayOf(1f, 4f), floatArrayOf(2f, 3f)), listOf(floatArrayOf(0f, 1f), floatArrayOf(1f, 1f)), FieldSource.Gradient, Background.None)\n        assertNotNull(a)\n        assertEquals(3f, a!!.peakValue, 0.0001f)\n        assertEquals(0, a.peakRow)\n        assertEquals(1, a.peakCol)\n    }\n}\n', 'app/src/test/java/io/mycompany/gradiometer/bluetooth/BluetoothParserTest.kt': 'package io.mycompany.gradiometer.bluetooth\n\nimport org.junit.Assert.*\nimport org.junit.Test\n\nclass BluetoothParserTest {\n    @Test fun parsesPrefixAndDelimiters() {\n        assertArrayEquals(doubleArrayOf(12.0, -3.5), BluetoothService.parseLine("D:12; -3.5"), 0.000001)\n    }\n    @Test fun rejectsInvalidAndEmptyLines() {\n        assertNull(BluetoothService.parseLine(""))\n        assertNull(BluetoothService.parseLine("1,broken"))\n    }\n}\n', 'app/src/test/java/io/mycompany/gradiometer/community/ContentFilterTest.kt': 'package io.mycompany.gradiometer.community\n\nimport org.junit.Assert.*\nimport org.junit.Test\n\nclass ContentFilterTest {\n    @Test fun allowsOrdinaryTechnicalText() {\n        assertTrue(ContentFilter.isAllowed("ESP32 magnetometer", "DIY circuit with sensor"))\n    }\n}\n', 'app/src/main/java/io/mycompany/gradiometer/community/AccountDeletion.kt': 'package io.mycompany.gradiometer.community\n\nimport com.google.firebase.functions.FirebaseFunctions\nimport kotlinx.coroutines.tasks.await\n\n/** Account deletion helpers for the Gradiometer Firebase project. */\nclass AccountDeletion(private val functions: FirebaseFunctions = FirebaseFunctions.getInstance()) {\n    suspend fun deleteCurrentAccount() {\n        functions.getHttpsCallable("deleteMyAccount").call().await()\n    }\n\n    /** Creates a single-use, 30-minute web deletion authorization for the signed-in anonymous user. */\n    suspend fun createAnonymousDeletionToken(): String {\n        val result = functions.getHttpsCallable("createAnonymousDeletionToken").call().await()\n        return (result.data as? Map<*, *>)?.get("token") as? String\n            ?: error("The server did not return a deletion authorization token")\n    }\n}\n', 'account-deletion.html': '<!doctype html>\n<html lang="ar" dir="rtl">\n<head>\n  <meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">\n  <title>حذف حساب Gradiometer</title>\n  <style>\n    body{font:16px/1.7 system-ui,sans-serif;max-width:760px;margin:32px auto;padding:0 18px;color:#18212f;background:#f7f9fc}\n    main{background:white;border:1px solid #d8dee8;border-radius:16px;padding:24px}h1,h2{line-height:1.3}\n    section{border-top:1px solid #e3e8ef;margin-top:22px;padding-top:16px}label,input,button{display:block;width:100%;box-sizing:border-box;margin:10px 0}\n    input{padding:12px;border:1px solid #aab4c3;border-radius:8px;font:inherit}button{padding:12px;border:0;border-radius:8px;font:inherit;cursor:pointer;background:#173b59;color:white}\n    button:disabled{opacity:.55;cursor:wait}.danger{background:#a21d24}.muted{color:#566273;font-size:.94rem}#status{white-space:pre-wrap;margin-top:14px}\n  </style>\n</head>\n<body><main>\n  <h1>حذف حساب Gradiometer</h1>\n  <p>تتيح هذه الصفحة طلب حذف حساب Gradiometer وملف المستخدم ومنشوراته وصوره المخزنة وبيانات المصادقة. الحذف نهائي ولا يمكن التراجع عنه.</p>\n  <section>\n    <h2>الحساب المرتبط ببريد إلكتروني وكلمة مرور</h2>\n    <form id="email-form">\n      <label for="email">البريد الإلكتروني</label><input id="email" type="email" autocomplete="username" required>\n      <label for="password">كلمة المرور</label><input id="password" type="password" autocomplete="current-password" required>\n      <button class="danger" id="email-button" type="submit">تسجيل الدخول وحذف الحساب نهائياً</button>\n    </form>\n  </section>\n  <section>\n    <h2>إذا كنت تستخدم حساباً مجهولاً، املأ النموذج التالي</h2>\n    <p class="muted">افتح التطبيق ثم «الإعدادات ← حذف الحساب». انسخ UID ورمز تفويض حذف الويب من هناك. رمز التفويض صالح لمدة 30 دقيقة ولمرة واحدة، ويثبت أنك تملك الحساب المسجل على جهازك.</p>\n    <form id="anonymous-form">\n      <label for="uid">UID</label><input id="uid" autocomplete="off" required maxlength="128">\n      <label for="deletion-token">رمز تفويض الحذف الصادر من التطبيق</label><input id="deletion-token" autocomplete="off" required>\n      <button class="danger" id="anonymous-button" type="submit">التحقق وحذف الحساب المجهول</button>\n    </form>\n  </section>\n  <p id="status" role="status" aria-live="polite"></p>\n  <p class="muted">إذا تعذر عليك الوصول إلى التطبيق أو إتمام الطلب، تواصل مع فريق الدعم عبر قنوات الدعم المنشورة في صفحة التطبيق. لا ترسل كلمة مرورك إلى أي شخص.</p>\n</main>\n<script type="module">\n  import { initializeApp } from "https://www.gstatic.com/firebasejs/11.0.2/firebase-app.js";\n  import { getAuth, signInWithEmailAndPassword, signOut } from "https://www.gstatic.com/firebasejs/11.0.2/firebase-auth.js";\n  import { getFunctions, httpsCallable } from "https://www.gstatic.com/firebasejs/11.0.2/firebase-functions.js";\n  import { initializeAppCheck, ReCaptchaV3Provider, getToken } from "https://www.gstatic.com/firebasejs/11.0.2/firebase-app-check.js";\n\n  // Replace all values with the Gradiometer Firebase Web App config, not Zevorix.\n  const firebaseConfig = {\n    apiKey: "REPLACE_WITH_GRADIOMETER_WEB_API_KEY",\n    authDomain: "REPLACE_WITH_GRADIOMETER_PROJECT_ID.firebaseapp.com",\n    projectId: "REPLACE_WITH_GRADIOMETER_PROJECT_ID",\n    appId: "REPLACE_WITH_GRADIOMETER_WEB_APP_ID"\n  };\n  const recaptchaSiteKey = "REPLACE_WITH_GRADIOMETER_RECAPTCHA_V3_SITE_KEY";\n  const status = document.getElementById("status");\n  let app, auth, functions, appCheck;\n  function initializeFirebase() {\n    if (app) return;\n    if (Object.values(firebaseConfig).some(v => v.includes("REPLACE_WITH_")) || recaptchaSiteKey.includes("REPLACE_WITH_"))\n      throw new Error("يرجى إكمال إعداد Firebase Web App وreCAPTCHA في هذه الصفحة أولاً.");\n    app = initializeApp(firebaseConfig);\n    appCheck = initializeAppCheck(app, { provider: new ReCaptchaV3Provider(recaptchaSiteKey), isTokenAutoRefreshEnabled: true });\n    auth = getAuth(app);\n    functions = getFunctions(app);\n  }\n  document.getElementById("email-form").addEventListener("submit", async (event) => {\n    event.preventDefault();\n    const button = document.getElementById("email-button");\n    if (!confirm("سيتم حذف الحساب وبياناته نهائياً. هل تريد المتابعة؟")) return;\n    button.disabled = true;\n    try {\n      initializeFirebase();\n      await signInWithEmailAndPassword(auth, document.getElementById("email").value, document.getElementById("password").value);\n      await httpsCallable(functions, "deleteMyAccount")();\n      status.textContent = "اكتمل حذف حساب Gradiometer.";\n      document.getElementById("email-form").reset();\n    } catch (error) { status.textContent = "تعذر إكمال الحذف: " + (error?.message || "يرجى المحاولة لاحقاً."); }\n    finally { if (auth) await signOut(auth).catch(() => {}); button.disabled = false; }\n  });\n  document.getElementById("anonymous-form").addEventListener("submit", async (event) => {\n    event.preventDefault();\n    const button = document.getElementById("anonymous-button");\n    if (!confirm("سيتم حذف الحساب المجهول وبياناته نهائياً. هل تريد المتابعة؟")) return;\n    button.disabled = true;\n    try {\n      initializeFirebase();\n      const appCheckResult = await getToken(appCheck, false);\n      const captchaToken = appCheckResult.token;\n      await httpsCallable(functions, "deleteAnonymousAccountByUid")({\n        uid: document.getElementById("uid").value.trim(),\n        deletionToken: document.getElementById("deletion-token").value.trim(),\n        captchaToken\n      });\n      status.textContent = "اكتمل حذف الحساب المجهول وبياناته.";\n      document.getElementById("anonymous-form").reset();\n    } catch (error) { status.textContent = "تعذر إكمال الحذف: " + (error?.message || "تحقق من UID ورمز التفويض ثم حاول مجدداً."); }\n    finally { button.disabled = false; }\n  });\n</script>\n</body></html>\n', 'public/account-deletion.html': '<!doctype html>\n<html lang="ar" dir="rtl">\n<head>\n  <meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">\n  <title>حذف حساب Gradiometer</title>\n  <style>\n    body{font:16px/1.7 system-ui,sans-serif;max-width:760px;margin:32px auto;padding:0 18px;color:#18212f;background:#f7f9fc}\n    main{background:white;border:1px solid #d8dee8;border-radius:16px;padding:24px}h1,h2{line-height:1.3}\n    section{border-top:1px solid #e3e8ef;margin-top:22px;padding-top:16px}label,input,button{display:block;width:100%;box-sizing:border-box;margin:10px 0}\n    input{padding:12px;border:1px solid #aab4c3;border-radius:8px;font:inherit}button{padding:12px;border:0;border-radius:8px;font:inherit;cursor:pointer;background:#173b59;color:white}\n    button:disabled{opacity:.55;cursor:wait}.danger{background:#a21d24}.muted{color:#566273;font-size:.94rem}#status{white-space:pre-wrap;margin-top:14px}\n  </style>\n</head>\n<body><main>\n  <h1>حذف حساب Gradiometer</h1>\n  <p>تتيح هذه الصفحة طلب حذف حساب Gradiometer وملف المستخدم ومنشوراته وصوره المخزنة وبيانات المصادقة. الحذف نهائي ولا يمكن التراجع عنه.</p>\n  <section>\n    <h2>الحساب المرتبط ببريد إلكتروني وكلمة مرور</h2>\n    <form id="email-form">\n      <label for="email">البريد الإلكتروني</label><input id="email" type="email" autocomplete="username" required>\n      <label for="password">كلمة المرور</label><input id="password" type="password" autocomplete="current-password" required>\n      <button class="danger" id="email-button" type="submit">تسجيل الدخول وحذف الحساب نهائياً</button>\n    </form>\n  </section>\n  <section>\n    <h2>إذا كنت تستخدم حساباً مجهولاً، املأ النموذج التالي</h2>\n    <p class="muted">افتح التطبيق ثم «الإعدادات ← حذف الحساب». انسخ UID ورمز تفويض حذف الويب من هناك. رمز التفويض صالح لمدة 30 دقيقة ولمرة واحدة، ويثبت أنك تملك الحساب المسجل على جهازك.</p>\n    <form id="anonymous-form">\n      <label for="uid">UID</label><input id="uid" autocomplete="off" required maxlength="128">\n      <label for="deletion-token">رمز تفويض الحذف الصادر من التطبيق</label><input id="deletion-token" autocomplete="off" required>\n      <button class="danger" id="anonymous-button" type="submit">التحقق وحذف الحساب المجهول</button>\n    </form>\n  </section>\n  <p id="status" role="status" aria-live="polite"></p>\n  <p class="muted">إذا تعذر عليك الوصول إلى التطبيق أو إتمام الطلب، تواصل مع فريق الدعم عبر قنوات الدعم المنشورة في صفحة التطبيق. لا ترسل كلمة مرورك إلى أي شخص.</p>\n</main>\n<script type="module">\n  import { initializeApp } from "https://www.gstatic.com/firebasejs/11.0.2/firebase-app.js";\n  import { getAuth, signInWithEmailAndPassword, signOut } from "https://www.gstatic.com/firebasejs/11.0.2/firebase-auth.js";\n  import { getFunctions, httpsCallable } from "https://www.gstatic.com/firebasejs/11.0.2/firebase-functions.js";\n  import { initializeAppCheck, ReCaptchaV3Provider, getToken } from "https://www.gstatic.com/firebasejs/11.0.2/firebase-app-check.js";\n\n  // Replace all values with the Gradiometer Firebase Web App config, not Zevorix.\n  const firebaseConfig = {\n    apiKey: "REPLACE_WITH_GRADIOMETER_WEB_API_KEY",\n    authDomain: "REPLACE_WITH_GRADIOMETER_PROJECT_ID.firebaseapp.com",\n    projectId: "REPLACE_WITH_GRADIOMETER_PROJECT_ID",\n    appId: "REPLACE_WITH_GRADIOMETER_WEB_APP_ID"\n  };\n  const recaptchaSiteKey = "REPLACE_WITH_GRADIOMETER_RECAPTCHA_V3_SITE_KEY";\n  const status = document.getElementById("status");\n  let app, auth, functions, appCheck;\n  function initializeFirebase() {\n    if (app) return;\n    if (Object.values(firebaseConfig).some(v => v.includes("REPLACE_WITH_")) || recaptchaSiteKey.includes("REPLACE_WITH_"))\n      throw new Error("يرجى إكمال إعداد Firebase Web App وreCAPTCHA في هذه الصفحة أولاً.");\n    app = initializeApp(firebaseConfig);\n    appCheck = initializeAppCheck(app, { provider: new ReCaptchaV3Provider(recaptchaSiteKey), isTokenAutoRefreshEnabled: true });\n    auth = getAuth(app);\n    functions = getFunctions(app);\n  }\n  document.getElementById("email-form").addEventListener("submit", async (event) => {\n    event.preventDefault();\n    const button = document.getElementById("email-button");\n    if (!confirm("سيتم حذف الحساب وبياناته نهائياً. هل تريد المتابعة؟")) return;\n    button.disabled = true;\n    try {\n      initializeFirebase();\n      await signInWithEmailAndPassword(auth, document.getElementById("email").value, document.getElementById("password").value);\n      await httpsCallable(functions, "deleteMyAccount")();\n      status.textContent = "اكتمل حذف حساب Gradiometer.";\n      document.getElementById("email-form").reset();\n    } catch (error) { status.textContent = "تعذر إكمال الحذف: " + (error?.message || "يرجى المحاولة لاحقاً."); }\n    finally { if (auth) await signOut(auth).catch(() => {}); button.disabled = false; }\n  });\n  document.getElementById("anonymous-form").addEventListener("submit", async (event) => {\n    event.preventDefault();\n    const button = document.getElementById("anonymous-button");\n    if (!confirm("سيتم حذف الحساب المجهول وبياناته نهائياً. هل تريد المتابعة؟")) return;\n    button.disabled = true;\n    try {\n      initializeFirebase();\n      const appCheckResult = await getToken(appCheck, false);\n      const captchaToken = appCheckResult.token;\n      await httpsCallable(functions, "deleteAnonymousAccountByUid")({\n        uid: document.getElementById("uid").value.trim(),\n        deletionToken: document.getElementById("deletion-token").value.trim(),\n        captchaToken\n      });\n      status.textContent = "اكتمل حذف الحساب المجهول وبياناته.";\n      document.getElementById("anonymous-form").reset();\n    } catch (error) { status.textContent = "تعذر إكمال الحذف: " + (error?.message || "تحقق من UID ورمز التفويض ثم حاول مجدداً."); }\n    finally { button.disabled = false; }\n  });\n</script>\n</body></html>\n', 'app/src/main/res/values/strings.xml': '<?xml version=\'1.0\' encoding=\'utf-8\'?>\n<resources>\n    <string name="s0060cd948919">Larger text • Smaller map</string>\n    <string name="s011437d99661">The search has started — tap “Reset” on the main screen to change the dimensions.</string>\n    <string name="s014ab8f7d27a">Your name (optional)</string>\n    <string name="s01ca4e017ecc">Connection failed</string>\n    <string name="s01f20d5196be">Later</string>\n    <string name="s01f9be33f44b">Your account was deleted successfully.</string>\n    <string name="s02188541b0f8">← Back to map</string>\n    <string name="s04acaf8c43b0">صنع متفجرات</string>\n    <string name="s04eb0263a246">➕  Add your circuit</string>\n    <string name="s05494c1a737b">Sensor 1</string>\n    <string name="s05ac25688e00">Dark appearance across all app screens.</string>\n    <string name="s0722c7061c72">Gradiometer team</string>\n    <string name="s07ed109af5b6">Your profile, posts, photos, and authentication account will be deleted. This action cannot be undone.</string>\n    <string name="s08d29af0f911">I agree and continue</string>\n    <string name="s0b193e3696be">Auto (2%–98%)</string>\n    <string name="s0b5aa2d89f7b">Data source</string>\n    <string name="s0d2d0e438c17">The device sends the line in the format: S1,S2,Roll,Pitch (angles in degrees). </string>\n    <string name="s0ded3785b2ee">Anonymous</string>\n    <string name="s0dfa89a30a81">Model type, target isolation and view angle appear when 3D model is selected.</string>\n    <string name="s0e17978dad1a">Components (separate with a comma or a new line)</string>\n    <string name="s0fc0125295f7">We may remove violating content and suspend its owners without prior notice. Zero tolerance for abusive content.</string>\n    <string name="s1022aec48740">Saved scans</string>\n    <string name="s1072dc165d65">Delete your post?</string>\n    <string name="s115e5d9fda12">▶ New search</string>\n    <string name="s11fdef2dc5f8">All</string>\n    <string name="s127a35e92710">Device storage</string>\n    <string name="s139f12990999">Live signal</string>\n    <string name="s13e4880a8781">The device sends a text line per sample in the form S1,S2 ending with a newline, which the app reads directly. </string>\n    <string name="s14d948a0bc32">Analysis</string>\n    <string name="s1517f15e5fd5">Difference  S1 − S2</string>\n    <string name="s157003f4e2ed">Final inspection — Gradiometer (S1 − S2)</string>\n    <string name="s189a7331338b">Depth estimate</string>\n    <string name="s18b30b96d613">Difference S1−S2</string>\n    <string name="s18cf2ec4eeab">Coordinates</string>\n    <string name="s196bc7f726ab">Rough estimate (usually ±30%): assumes an isolated target and a well-subtracted background.</string>\n    <string name="s199588980867">Thermal</string>\n    <string name="s1a39dcff5b40">Value</string>\n    <string name="s1ac090bd1eba">Power switch</string>\n    <string name="s1acc85ef6cdb">Thank you. The report was sent to the moderator and the post was hidden from your list</string>\n    <string name="s1ad88159edab">Inventions &amp; circuits community</string>\n    <string name="s1adee0bac8a4">Disconnect</string>\n    <string name="s1b277f7abccc">Dangerous or illegal content (weapons, explosives, harm)</string>\n    <string name="s1b6ad27ea16c">CSV exported</string>\n    <string name="s1d8515e03279">Image upload timed out; check your connection and try again</string>\n    <string name="s1da8b776ad60">New cell every:</string>\n    <string name="s1dedafec8220">You must accept the community terms before posting</string>\n    <string name="s1e070ee3812d">Pitch follows the color of the recorded value (source chosen on the main screen): low at the start of the gradient and high at the end. Works only while recording.</string>\n    <string name="s1e9867eafeb6">Page dimensions</string>\n    <string name="s1ebe667240f0">Couldn\\\\\\\\\\\\\\\\\\\'t estimate depth</string>\n    <string name="s20228b21993f">No data from the device — check the connection (Settings).</string>\n    <string name="s20e73c7c9f14">Post</string>\n    <string name="s212a7bfed5b9">صناعة قنبلة</string>\n    <string name="s2285ed7e51b6">You won\\\\\\\\\\\\\\\\\\\'t see this user\\\\\\\\\\\\\\\\\\\'s posts anymore. You can unblock from “Safety &amp; blocked”.</string>\n    <string name="s234cbe68ff56">Paired devices</string>\n    <string name="s2430be9cad9a">Block</string>\n    <string name="s25700da434ba">a second press pauses it, and a third resumes from the same cell. The on-screen button does the same.</string>\n    <string name="s25a28e03dd4d">A simplified version for grid scanning with a single lower sensor, suitable for quick detection experiments, with a power switch and a rechargeable battery.</string>\n    <string name="s26ddedc86041">Recording</string>\n    <string name="s275fdbccf446">Both sensors share the same I2C address, so I used a TCA9548A multiplexer to read them from one ESP32.</string>\n    <string name="s278c85b87520">Save scan results</string>\n    <string name="s28626f9ab9e0">Sensor 1 (blue) and Sensor 2 (red)</string>\n    <string name="s28c479a741bf">Map &amp; colors</string>\n    <string name="s28c82f63f568">Delete scan?</string>\n    <string name="s28e82b929684">Price shown in Google Play</string>\n    <string name="s28f9777c67ff">Subtract offset</string>\n    <string name="s2a04c897ef95">Data &amp; analysis</string>\n    <string name="s2a17e1aec83b">🔊 Sound follows the color gradient</string>\n    <string name="s2ade2dd0d787">A scan session is in progress; opening the saved scan will replace it.</string>\n    <string name="s2b4aee573c99">سكس</string>\n    <string name="s2be755bffd63">Show hidden posts</string>\n    <string name="s2c82d20768b6">اقتل نفسك</string>\n    <string name="s2d2bbdc2d694">Delete</string>\n    <string name="s2d69bf6469ee">No saved scans yet.</string>\n    <string name="s2d6e1ba06b38">🛡 Safety &amp; blocked</string>\n    <string name="s2da8e676276b">Selected image</string>\n    <string name="s2e0880dc8784">Center</string>\n    <string name="s2e1a34c35c52">,</string>\n    <string name="s2e927c544b38">🚫 Block user</string>\n    <string name="s2eda8d25c51f">Bluetooth permission not granted yet.</string>\n    <string name="s309e0b8188ff">The text contains phrases not allowed by the community terms; please edit it</string>\n    <string name="s31007ad2399b">No complete data yet</string>\n    <string name="s31acd72287a1">Colors</string>\n    <string name="s32356bf51bec">Ready — tap “Start session”</string>\n    <string name="s328ddce5bbca">Back</string>\n    <string name="s32af81df1cb6">The purchase service is not ready yet. Please try again.</string>\n    <string name="s3318a3c350a9">Dark mode</string>\n    <string name="s33ff7bf5ccd5">Start recording a line</string>\n    <string name="s353933596101">Couldn\\\\\\\\\\\\\\\\\\\'t block the user</string>\n    <string name="s359c370e973c">Live</string>\n    <string name="s3673b9582dd0">The product unlock_connection was not found in Play Console.</string>\n    <string name="s369252008190">BLUETOOTH_CONNECT permission not granted</string>\n    <string name="s394b0320c3b3">3D bars</string>\n    <string name="s3987a12855d6">Export CSV</string>\n    <string name="s3aa3721d5e1e">Safety &amp; blocked</string>\n    <string name="s3af00e83bd55">Other reason</string>\n    <string name="s3b6e2a02b0c9">Scan name</string>\n    <string name="s3bcdd3f73ff6">Verifying purchase…</string>\n    <string name="s3e88cbc494cc">🗑 Delete my post</string>\n    <string name="s3e9e92aa8f47">Device connection</string>\n    <string name="s3e9f455b0b06">Volts assume raw ADS1115 values with a ±4.096V range.</string>\n    <string name="s3f08fb5cbeab">Could not delete the account. Check your connection and try again.</string>\n    <string name="s3fec7e7c9a4a">⚪ No tilt data — send S1,S2,Roll,Pitch</string>\n    <string name="s40668ed5b037">Reset to auto</string>\n    <string name="s4093b51f686a">Unnamed</string>\n    <string name="s444f2020c335">▶ Resume</string>\n    <string name="s448b8e982f1a">At least 10 characters</string>\n    <string name="s45a6bdff59cb">⏸ Pause</string>\n    <string name="s45dc57ec97d0">2D map</string>\n    <string name="s46e8c49bf169">Not connected</string>\n    <string name="s46f9b87bb6ff">🔓 Unlock permanent connection</string>\n    <string name="s47f22546d852">Position</string>\n    <string name="s49528d7859aa">Model type</string>\n    <string name="s49f247f18afd">Copyright infringement</string>\n    <string name="s4a46afc8fccb">None</string>\n    <string name="s4b02ebbb30b2">Couldn\\\\\\\\\\\\\\\\\\\'t delete the post</string>\n    <string name="s4b5fb3cd877f">Replace the current session?</string>\n    <string name="s4fca24dfa2f8">Two-sensor gradiometer on a PVC pole</string>\n    <string name="s50228e425fc8">🔔 Beep on tilt</string>\n    <string name="s504fc12eaa2e">Share your circuit and schematics (ESP32, magnetometer, gradiometer…) and see what others have built</string>\n    <string name="s52b5149ec877">Two QMC5883L sensors at a fixed distance above each other; the difference between their readings cancels the Earth\\\\\\\\\\\\\\\\\\\'s field and highlights buried objects. </string>\n    <string name="s54212ceeddb6">Range</string>\n    <string name="s548cfadc9533">Choose a language. The app text and layout direction will update immediately.</string>\n    <string name="s54955b9d90a7">Always from the left</string>\n    <string name="s55361251492e">Smaller text • Larger map</string>\n    <string name="s55b17b689fa7">along the line</string>\n    <string name="s56ee6e0d206b">Save</string>\n    <string name="s5707803de0d8">Magnetometer — Data collection (lower sensor only)</string>\n    <string name="s5840680776f8">📄 Read community terms</string>\n    <string name="s594d9c0ba1df">The session has started — tap “Reset” on the main screen to change the dimensions.</string>\n    <string name="s5ac946b09361">No blocked users.</string>\n    <string name="s5af7740e1dc1">PVC pole</string>\n    <string name="s5bf826c5e57c">Close</string>\n    <string name="s5d632686e85a">Restore purchases</string>\n    <string name="s5d8a3ab1ea40">Line direction</string>\n    <string name="s5e987aaa4f18">Back</string>\n    <string name="s5fefa0b591aa">View angle</string>\n    <string name="s61035724e07e">Bipolar</string>\n    <string name="s626bfb2e8dd7">Not recorded</string>\n    <string name="s62e6610b3a07">Unlocking the permanent Bluetooth connection to the ESP32 requires a one-time fee only.</string>\n    <string name="s63b5bd3207ca">The purchase will take place in Google Play. If you have already bought the product, use Restore purchases to verify ownership.</string>\n    <string name="s64759f1dacc0">Total area</string>\n    <string name="s64c45d9a8761">Standard deviation</string>\n    <string name="s669d1269fc7b">No data yet… connect to the device from below and make sure the ESP32 sends lines like: 1234,1198 or 1234,1198,Roll,Pitch</string>\n    <string name="s67f9557f3023">The device sends only one channel; Sensor 2 and the difference are unavailable.</string>\n    <string name="s6814648c33c0">Display mode</string>\n    <string name="s6a2183b8123a">Depth ≤ 0: check the sensor height, or the target is very close to the surface</string>\n    <string name="s6a2ef816d026">Error</string>\n    <string name="s6a3f340c4e48">Background subtraction</string>\n    <string name="s6c063443b060">Decay exponent N</string>\n    <string name="s6d339586f89f">Start a session to show the map</string>\n    <string name="s6e7fa958405b">The peak is at the grid edge; extend the survey around it for a better estimate</string>\n    <string name="s6fd1de593a38">By posting you agree to the community terms: abusive, dangerous or rights-infringing content is prohibited, and others can report it.</string>\n    <string name="s70b0fb6c0c8a">Delete account</string>\n    <string name="s71c4b932cb15">▶ Start search</string>\n    <string name="s7306e572e3aa">Additional details (optional)</string>\n    <string name="s7342584cc77d">Symmetric about background</string>\n    <string name="s738d85b9c5a7">✅ Stable and level</string>\n    <string name="s743234fb2ed3">Surface</string>\n    <string name="s76a8344e080b">Sexual or abusive content</string>\n    <string name="s770f8290d989">Portable single-sensor magnetometer</string>\n    <string name="s77325f2390fb">Estimated target</string>\n    <string name="s792eaa0c6dbe">Side</string>\n    <string name="s7b19c818f2f4">Hold the device steady before recording to avoid a false magnetic anomaly.</string>\n    <string name="s7b5645f0d221">across the lines</string>\n    <string name="s7c75fec5c0f8">Category</string>\n    <string name="s7d6ba93a7c05">Lower sensor (magnetometer source)</string>\n    <string name="s7dc36689fb1e">Delete my account</string>\n    <string name="s7ea03b129bc1">Approx. duration</string>\n    <string name="s7ff563369bd5">View type</string>\n    <string name="s808f461e608b">Export failed</string>\n    <string name="s813fd0a7ff04">Blocked users</string>\n    <string name="s824f077cc0ff">Peak</string>\n    <string name="s83b4b55adb2a">Other</string>\n    <string name="s847b1b4e4adb">إباحي</string>\n    <string name="s8581aec6d905">Hold the device steady — current readings may contain a false magnetic anomaly!</string>\n    <string name="s858cf219e3fd">Unblock</string>\n    <string name="s8cf82c3c4e79">Tilt monitoring (MPU6050)</string>\n    <string name="s8d7f308af2ff">Couldn\\\\\\\\\\\\\\\\\\\'t save your consent, try again</string>\n    <string name="s8eb2dcb08118">Couldn\\\\\\\\\\\\\\\\\\\'t send the report, try again</string>\n    <string name="s8ef03fca718a">Delete account on the web</string>\n    <string name="s90b6c869a171">Settings</string>\n    <string name="s91f33b1973f8">Live readings</string>\n    <string name="s91f62f72933d">Push button</string>\n    <string name="s91fa23bdc1fb">Medium</string>\n    <string name="s91fc3ddd3575">عبوة ناسفة</string>\n    <string name="s9310b24a15a0">Saved</string>\n    <string name="s941c58a33ab4">Color range (lo…hi)</string>\n    <string name="s9455505cc183">Demo preview — run a scan in “Gradiometer – Data collection” and your results will appear here.</string>\n    <string name="s94c13dc80a56">Drag to rotate • Pinch to zoom</string>\n    <string name="s952269e4e46e">Spam or advertising</string>\n    <string name="s9528f8f353d5">Map size vs. text &amp; buttons</string>\n    <string name="s95d9447a63cb">Scan area dimensions</string>\n    <string name="s9646d32ac5e4">At least 3 characters</string>\n    <string name="s967210b55ff8">Gradiometer</string>\n    <string name="s96add1f151e8">Estimated depth</string>\n    <string name="s98bd1e1ed4a2">Couldn\\\\\\\\\\\\\\\\\\\'t save</string>\n    <string name="s9930d1b1aa6d">Sign-in failed</string>\n    <string name="s9970632f55af">Arabic</string>\n    <string name="s999082a5d989">The grid is too small to estimate depth</string>\n    <string name="s999b8123a934">Enter the email and password for the linked account. Anonymous accounts can be deleted from inside the app.</string>\n    <string name="s9a151c25140f">Demo preview of the color gradient — real readings appear once connected to the device and sending two channels.</string>\n    <string name="s9a6e57604b4d">App language</string>\n    <string name="s9d24c27efada">Connection to Google Play was lost. Please try again.</string>\n    <string name="sa1ce0f65cc29">No posts in this category yet. Be the first to share!</string>\n    <string name="sa34f33b62d04">Harassment, hate or bullying</string>\n    <string name="sa4e435c6b318">The post and its image will be permanently deleted.</string>\n    <string name="sa52239551c32">Connecting…</string>\n    <string name="sa6c6c9a7945f">Discard current line</string>\n    <string name="sa79bbac9c2ff">Total cells</string>\n    <string name="sa8b316b36890">Community terms</string>\n    <string name="sa9efacf09baf">Couldn\\\\\\\\\\\\\\\\\\\'t unblock</string>\n    <string name="sab0a9481e1af">Couldn\\\\\\\\\\\\\\\\\\\'t register the like</string>\n    <string name="sac52f826e970">Line mean</string>\n    <string name="sacb6e215a8c5">Not signed in</string>\n    <string name="sadd3e6da0a25">Start session</string>\n    <string name="safaf81ee7d90">Point / spherical</string>\n    <string name="sb0e0da203ca6">← Back to scan</string>\n    <string name="sb12bc61fa7d5">Couldn\\\\\\\\\\\\\\\\\\\'t hide the post</string>\n    <string name="sb19837126601">18650 battery</string>\n    <string name="sb257b4e1692f">Remove</string>\n    <string name="sb262b69e3a5e">Analysis details</string>\n    <string name="sb3662a351414">Peak (x , y)</string>\n    <string name="sb40229c37085">Couldn\\\\\\\\\\\\\\\\\\\'t connect to the cloud. Check your internet and that anonymous sign-in is enabled in Firebase</string>\n    <string name="sb5b126bd23e6">Custom</string>\n    <string name="sb5ce96d4ea4d">Replace</string>\n    <string name="sb8337e0229de">• Any user can report any post and block any user from the ⋮ menu on the post. </string>\n    <string name="sb8816725f498">⚠ Tilt / hand shake warning</string>\n    <string name="sb8b582483b2c">SD memory card</string>\n    <string name="sb8bcb17d5fdc">Reset</string>\n    <string name="sb8cc2a0ff063">📷  Choose an image or circuit diagram</string>\n    <string name="sb996fc68b58a">مسح </string>\n    <string name="sba89cfd484c6">Reset</string>\n    <string name="sbaffa49c77ea">Title</string>\n    <string name="sbc3e19abf239">Top</string>\n    <string name="sbccc12bf8bc8">Mean</string>\n    <string name="sbd37fe581137">The text contains phrases not allowed by the community terms</string>\n    <string name="sbda2694b24f0">صنع قنبلة</string>\n    <string name="sbe2d0ab889dc">⚙️ Settings</string>\n    <string name="sbf0769d9d2ea">Posting…</string>\n    <string name="sc227c1d0e6f1">🚩 Report post</string>\n    <string name="sc2dbc490ccc0">🙈 Hide post</string>\n    <string name="sc309e4b8cbd9">Target shape (for depth)</string>\n    <string name="sc58a1e961813">Send report</string>\n    <string name="sc5eb88520618">Couldn\\\\\\\\\\\\\\\\\\\'t estimate depth (anomaly incomplete or too narrow)</string>\n    <string name="sc619ee36291e">Live search settings</string>\n    <string name="sc6dcc9324dfc">Linear / cylindrical</string>\n    <string name="sca8d6dc81c12">Check permissions &amp; scan for devices</string>\n    <string name="scb732d3850f3">Deleting account…</string>\n    <string name="scbab6505da78">3D signal (S1 − S2)</string>\n    <string name="scc1ff070242f">Confirm account deletion</string>\n    <string name="scdad012e3c82">Couldn\\\\\\\\\\\\\\\\\\\'t show the posts</string>\n    <string name="sce111ee99b5a">Depth below surface</string>\n    <string name="sce64ed5bd5de">The file is corrupted or unreadable</string>\n    <string name="scf550375c1ba">Session management</string>\n    <string name="sd23589de57e7">Device Scan button: when pressed, the ESP32 sends the line SCAN and the search starts, </string>\n    <string name="sd294de456aa7">Full range</string>\n    <string name="sd2fbd1e5fc41">Waiting for the first scan line to finish…</string>\n    <string name="sd351ec860c0b">Min / Max</string>\n    <string name="sd402e4cf8b82">Target shape</string>\n    <string name="sd4c6598d6ffa">OK</string>\n    <string name="sd61986163b2f">Save results</string>\n    <string name="sd6334daf1393">No paired devices. Pair with the ESP32 from your phone\\\\\\\\\\\\\\\\\\\'s Bluetooth settings first.</string>\n    <string name="sd68023ff08e4">Saved scan loaded</string>\n    <string name="sd6cc145a16df">Recorded</string>\n    <string name="sd7155e9c4790">Use the BluetoothSerial library and send SCAN when the scan button is pressed.</string>\n    <string name="sd76522a03537">Language</string>\n    <string name="sd79dbc5be981">Stop session with completed lines</string>\n    <string name="sd84ad8a7e6ab">Connect to selected device</string>\n    <string name="sd8c454bccd43">From the right ⬅</string>\n    <string name="sd8d9f47da3bf">Distance sensor ← target center</string>\n    <string name="sd97144ca792c">3D model</string>\n    <string name="sd973429d76c3">Peak</string>\n    <string name="sdb1825eda220">Magnetometer</string>\n    <string name="sdcfdeffd448c">Your post was deleted</string>\n    <string name="sde10d66e16d8">Color palette</string>\n    <string name="sdf9e5f543878">Bars</string>\n    <string name="sdfa02e2bde6e">Add your circuit or invention</string>\n    <string name="se02ea0db55d7">Report post</string>\n    <string name="se08d9297b8c9">Zigzag (back and forth)</string>\n    <string name="se093b7123876">Statistics</string>\n    <string name="se0a06011c2ab">Do you want to permanently delete your account?</string>\n    <string name="se487d3ed8ef9">10k resistor</string>\n    <string name="se73a4671ff34">Center (x , y)</string>\n    <string name="se776b0209b50">Cancel</string>\n    <string name="se83aaf45fd09">Magma</string>\n    <string name="se871c6acc783">Color range</string>\n    <string name="se91be69356d0">2D heatmap</string>\n    <string name="se93c060f86ae">اباحي</string>\n    <string name="se9f06a3b5258">From the left ➜</string>\n    <string name="sebd4b515baa3">Connected</string>\n    <string name="sebe163b6f839">Color smoothing (interpolation)</string>\n    <string name="sec28c04663be">Gradiometer — Data collection (Sensor 1 + Sensor 2)</string>\n    <string name="sec6a5ed9e74f">ESP32 sends readings over Bluetooth SPP</string>\n    <string name="see40e01ff641">Suggested</string>\n    <string name="see481e84864c">Purchase pending. Connection will unlock after Google Play confirms it.</string>\n    <string name="sef314668d225">Description (how it works, wiring, notes)</string>\n    <string name="sef81ec96a8bb">Estimated center (Centroid)</string>\n    <string name="sf12384b96e33">Change image</string>\n    <string name="sf1aa4a6e687a">Difference S1 − S2</string>\n    <string name="sf35a1d04b920">End line</string>\n    <string name="sf4570ef4f183">Large spread between methods; treat the result as very approximate</string>\n    <string name="sf486d2dfc576">💳 Buy connection unlock through Google Play</string>\n    <string name="sf6d6a37a3332">Bluetooth is off; you\\\\\\\\\\\\\\\\\\\'ll be asked to turn it on when scanning.</string>\n    <string name="sf8949a706a5c">👤 You</string>\n    <string name="sf8a9e7d05e78">Open</string>\n    <string name="sfa92f72b94b4">Final inspection settings</string>\n    <string name="sfb673bb9fe72">Global mean</string>\n    <string name="sfe68598ad245">Sensor 2</string>\n    <string name="sfe8a9b052575">Post hidden</string>\n    <string name="community_report_post">Report post</string>\n    <string name="community_block_user">Block user</string>\n    <string name="copy_uid">Copy UID</string>\n    <string name="create_web_deletion_token">Create web deletion token</string>\n    <string name="copy_deletion_token">Copy deletion token</string>\n    <string name="grid_line_point">Line %1$d • Point %2$d: </string>\n    <string name="grid_line_square">Line %1$d • Cell %2$d: </string>\n    <string name="grid_peak_position">Peak: Line %1$d • Point %2$d</string>\n    <string name="grid_lines_count">Number of lines: %1$d</string>\n    <string name="grid_points_per_line">Points per line: %1$d</string>\n    <string name="grid_line_length">Line length: %1$.1f m</string>\n    <string name="grid_line_spacing">Line spacing: %1$.1f m</string>\n    <string name="grid_samples_too_few">Too few samples (%1$d). Record the line again.</string>\n    <string name="live_samples_rate">%1$d samples/s • %2$d total</string>\n    <string name="final_depth_value">%1$.2f m</string>\n    <string name="network_dimensions">Grid: %1$d lines × %2$d points • coordinates in metres (x along line, y between lines)</string>\n    <string name="grid_total_area">Total area: %1$.1f m²</string>\n    <string name="grid_low_color">Lowest color (cool): %1$.2f %2$s</string>\n    <string name="grid_high_color">Highest color (hot): %1$.2f %2$s</string>\n    <string name="grid_sensor_height">Lower sensor height above ground: %1$.2f m</string>\n    <string name="grid_peak_coordinates">x=%1$.2f m, y=%2$.2f m</string>\n    <string name="grid_centroid_coordinates">x=%1$.2f m, y=%2$.2f m</string>\n    <string name="grid_position">Line %1$d • Point %2$d</string>\n    <string name="grid_depth_value">%1$.2f m</string>\n    <string name="grid_distance_value">%1$.2f m</string>\n    <string name="grid_depth_range">%1$.2f … %2$.2f m</string>\n    <string name="grid_warning_prefix">⚠ %1$s</string>\n    <string name="grid_ready_line_status">Ready for line %1$d of %2$d • %3$s</string>\n    <string name="grid_recording_status">Recording line %1$d • %2$d samples • %3$s</string>\n    <string name="grid_finished_status">Scan complete (%1$d lines)</string>\n    <string name="live_idle_status">Ready • %1$d cells (%2$d×%3$d) — start with the button or the device Scan button</string>\n    <string name="live_running_status">Recording • %1$d/%2$d cells • %3$s</string>\n    <string name="live_paused_status">Paused • %1$d/%2$d cells — press “Resume”</string>\n    <string name="live_finished_status">Scan complete • %1$d cells • %2$s</string>\n    <string name="final_isolation">Target isolation %1$d%%</string>\n    <string name="final_depth_range">%1$.1f … %2$.1f m</string>\n    <string name="final_peak_position">Line %1$d • Point %2$d</string>\n    <string name="live_rate">%1$d s</string>\n    <string name="grid_depth_summary">Depth ≈ %1$.2f m (%2$.1f–%3$.1f) • %4$s</string>\n    <string name="grid_sensor_selected">Selected lower sensor: %1$s</string>\n    <string name="grid_cell_both">%1$sS1=%2$.1f | S2=%3$.1f | Δ=%4$.1f</string>\n    <string name="grid_cell_one">%1$sS1=%2$.1f | S2=—</string>\n    <string name="grid_cell_unmeasured">%1$sNot measured</string>\n    <string name="grid_cell_single">%1$s%2$.2f %3$s</string>\n    <string name="grid_peak_value">%1$.2f %2$s</string>\n    <string name="grid_centroid_position">Line %1$.2f • Point %2$.2f</string>\n    <string name="grid_statistics_range">%1$.2f … %2$.2f %3$s</string>\n    <string name="live_cell_detail">S1=%1$s  S2=%2$s  Δ=%3$s</string>\n    <string name="live_peak_difference">Largest |S1−S2| in last %1$d samples: %2$.1f</string>\n    <string name="grid_depth_error">Depth estimate failed — %1$s</string>\n    <string name="live_grid_total">%1$d</string>\n    <string name="live_tilt_explanation">If Roll or Pitch exceeds %1$d°, a red card appears and a short repeating tone sounds only while recording.</string>\n    <string name="live_roll_pitch">Roll=%1$s   Pitch=%2$s   (limit %3$d°)</string>\n    <string name="final_sensor_height">Lower sensor height above ground: %1$.2f m</string>\n    <string name="final_warning_prefix">⚠ %1$s</string>\n    <string name="final_xy">x %1$.2f\ny %2$.2f</string>\n    <string name="final_centroid_position">Line %1$.1f • Point %2$.1f</string>\n    <string name="community_block_confirm_title">Block %1$s?</string>\n    <string name="community_safety_count">🛡 Safety &amp; blocked (%1$d)</string>\n    <string name="community_more_components">+%1$d</string>\n    <string name="community_author">👤 %1$s</string>\n    <string name="community_blocked_name">🚫 %1$s</string>\n    <string name="community_hidden_count">Hidden posts: %1$d</string>\n    <string name="community_publish_error">Could not publish: %1$s</string>\n    <string name="community_blocked_user">Blocked %1$s. You will no longer see their posts.</string>\n    <string name="connection_extra_detail"> • %1$s</string>\n    <string name="connection_sample_rate"> • %1$d samples/s</string>\n    <string name="connection_price_once">🔒 Connect to selected device (%1$s one-time)</string>\n    <string name="paywall_provider">One-time payment • No subscription • Cryptocurrency via %1$s</string>\n    <string name="billing_connect_error">Could not connect to Google Play: %1$s</string>\n    <string name="billing_product_error">Could not load product: %1$s</string>\n    <string name="billing_launch_error">Could not start purchase: %1$s</string>\n    <string name="billing_query_error">Could not verify purchases: %1$s</string>\n    <string name="billing_purchase_error">Purchase failed: %1$s</string>\n    <string name="billing_ack_error">Could not acknowledge purchase: %1$s</string>\n    <string name="archive_storage_location">Current save location: %1$s</string>\n    <string name="archive_saved">Saved (%1$s): %2$s</string>\n    <string name="archive_opened">Opened: %1$s</string>\n    <string name="archive_delete_confirm">“%1$s” will be permanently deleted from storage.</string>\n    <string name="archive_survey_summary">%1$s • %2$d lines × %3$d points</string>\n    <string name="archive_storage_place">Save location: %1$s</string>\n    <string name="archive_hidden_items">Current save location: %1$s • %2$d items</string>\n    <string name="account_uid">UID: %1$s</string>\n    <string name="depth_profile_along">along the line</string>\n    <string name="depth_profile_across">across lines</string>\n    <string name="depth_part_half_width">Half width (%1$s)</string>\n    <string name="depth_part_max_slope">Maximum slope (%1$s)</string>\n    <string name="depth_warning_too_small">Grid is too small to estimate depth</string>\n    <string name="depth_warning_incomplete">Depth estimate failed (anomaly is incomplete or too narrow)</string>\n    <string name="depth_warning_half_peak">Curve did not fall to half peak (%1$s)</string>\n    <string name="depth_warning_half_width_one_side">Half width (%1$s) is measured on one side only</string>\n    <string name="depth_warning_peak_narrow">Peak is narrower than sample spacing (%1$s): increase point/line density</string>\n    <string name="depth_warning_edge">Peak is at the grid edge; expand the scan around it for a more accurate estimate</string>\n    <string name="depth_warning_spread">Large spread between methods; treat the result as very approximate</string>\n    <string name="depth_warning_nonpositive">Depth ≤ 0: check sensor height, or the target may be very close to the surface</string>\n    <string name="bluetooth_disconnect_error">Connection lost: %1$s</string>\n    <string name="live_color_sensitivity">Color sensitivity ×%1$.1f (saturation at ±%2$.0f)</string>\n    <string name="nowpay_pay_now">💳 Pay now</string>\n    <string name="nowpay_pay_again">💳 Open payment page again</string>\n    <string name="nowpay_confirm">✅ I have completed the payment</string>\n    <string name="nowpay_verifying">Verifying payment…</string>\n    <string name="nowpay_hint_first">1) Tap “Pay now” to open the payment page in your browser.\\n2) After paying, come back here and tap “I have completed the payment”.</string>\n    <string name="nowpay_hint_opened">After paying (network confirmations may take a few minutes), return to the app and tap “I have completed the payment”.</string>\n</resources>', 'app/src/main/res/values-ar/strings.xml': '<?xml version=\'1.0\' encoding=\'utf-8\'?>\n<resources>\n    <string name="s0060cd948919">كتابة أكبر • خريطة أصغر</string>\n    <string name="s011437d99661">البحث بدأ — اضغط «إعادة» في الشاشة الرئيسية لتعديل الأبعاد.</string>\n    <string name="s014ab8f7d27a">اسمك (اختياري)</string>\n    <string name="s01ca4e017ecc">فشل الاتصال</string>\n    <string name="s01f20d5196be">لاحقاً</string>\n    <string name="s01f9be33f44b">تم حذف الحساب بنجاح.</string>\n    <string name="s02188541b0f8">← رجوع للخريطة</string>\n    <string name="s04acaf8c43b0">صنع متفجرات</string>\n    <string name="s04eb0263a246">➕  أضف دائرتك</string>\n    <string name="s05494c1a737b">الحساس 1</string>\n    <string name="s05ac25688e00">مظهر داكن لكل شاشات التطبيق.</string>\n    <string name="s0722c7061c72">فريق Gradiometer</string>\n    <string name="s07ed109af5b6">سيتم حذف ملفك الشخصي ومنشوراتك وصورك وبيانات المصادقة. لا يمكن التراجع عن هذه العملية.</string>\n    <string name="s08d29af0f911">أوافق وأتابع</string>\n    <string name="s0b193e3696be">تلقائي (2%–98%)</string>\n    <string name="s0b5aa2d89f7b">مصدر البيانات</string>\n    <string name="s0d2d0e438c17">يرسل الجهاز السطر بالصيغة: S1,S2,Roll,Pitch (الزوايا بالدرجات). </string>\n    <string name="s0ded3785b2ee">مجهول</string>\n    <string name="s0dfa89a30a81">نوع المجسّم وعزل الهدف وزاوية الرؤية تظهر عند اختيار مجسّم 3D.</string>\n    <string name="s0e17978dad1a">المكونات (افصل بينها بفاصلة أو سطر جديد)</string>\n    <string name="s0fc0125295f7">ويحق لنا حذف المحتوى المخالف وإيقاف أصحابه دون إشعار مسبق. لا تسامح مع المحتوى المسيء.</string>\n    <string name="s1022aec48740">المسوحات المحفوظة</string>\n    <string name="s1072dc165d65">حذف منشورك؟</string>\n    <string name="s115e5d9fda12">▶ بحث جديد</string>\n    <string name="s11fdef2dc5f8">الكل</string>\n    <string name="s127a35e92710">ذاكرة الجهاز</string>\n    <string name="s139f12990999">الإشارة الحيّة</string>\n    <string name="s13e4880a8781">يرسل الجهاز سطراً نصياً لكل عينة بالشكل S1,S2 وينتهي بسطر جديد، وهو ما يقرؤه التطبيق مباشرة. </string>\n    <string name="s14d948a0bc32">التحليل</string>\n    <string name="s1517f15e5fd5">الفرق  S1 − S2</string>\n    <string name="s157003f4e2ed">الفحص النهائي — جراديومتر (S1 − S2)</string>\n    <string name="s189a7331338b">تقدير العمق (Depth)</string>\n    <string name="s18b30b96d613">الفرق S1−S2</string>\n    <string name="s18cf2ec4eeab">الإحداثي</string>\n    <string name="s196bc7f726ab">تقدير تقريبي (عادة ±30%): يفترض هدفاً معزولاً وخلفية مطروحة جيداً.</string>\n    <string name="s199588980867">حراري</string>\n    <string name="s1a39dcff5b40">القيمة</string>\n    <string name="s1ac090bd1eba">مفتاح تشغيل</string>\n    <string name="s1acc85ef6cdb">شكراً لك. تم إرسال البلاغ إلى المشرف وإخفاء المنشور من قائمتك</string>\n    <string name="s1ad88159edab">مجتمع الاختراعات والدوائر</string>\n    <string name="s1adee0bac8a4">قطع الاتصال</string>\n    <string name="s1b277f7abccc">محتوى خطِر أو غير قانوني (أسلحة، متفجرات، إيذاء)</string>\n    <string name="s1b6ad27ea16c">تم تصدير CSV</string>\n    <string name="s1d8515e03279">انتهت مهلة رفع الصورة، تحقق من الاتصال وأعد المحاولة</string>\n    <string name="s1da8b776ad60">مربع جديد كل:</string>\n    <string name="s1dedafec8220">يجب الموافقة على شروط المجتمع قبل النشر</string>\n    <string name="s1e070ee3812d">حدة النغمة تتبع لون القيمة المسجّلة (المصدر المختار في الشاشة الرئيسية): غليظة عند أول التدرج وحادة عند آخره. تعمل أثناء التسجيل فقط.</string>\n    <string name="s1e9867eafeb6">أبعاد الصفحة</string>\n    <string name="s1ebe667240f0">تعذّر تقدير العمق</string>\n    <string name="s20228b21993f">لا تصل بيانات من الجهاز — تحقق من الاتصال (الإعدادات).</string>\n    <string name="s20e73c7c9f14">نشر</string>\n    <string name="s212a7bfed5b9">صناعة قنبلة</string>\n    <string name="s2285ed7e51b6">لن تظهر لك منشورات هذا المستخدم بعد الآن. يمكنك إلغاء الحظر من «الأمان والمحظورون».</string>\n    <string name="s234cbe68ff56">الأجهزة المقترنة</string>\n    <string name="s2430be9cad9a">حظر</string>\n    <string name="s25700da434ba">وضغطة ثانية تُوقفه مؤقتاً، وثالثة تتابع من نفس المربع. نفس الشيء يفعله زر الصفحة.</string>\n    <string name="s25a28e03dd4d">نسخة مبسطة للمسح الشبكي بحساس سفلي واحد مناسبة لتجارب الكشف السريعة، مع مفتاح تشغيل وبطارية قابلة للشحن.</string>\n    <string name="s26ddedc86041">التسجيل</string>\n    <string name="s275fdbccf446">للحساسين العنوان I2C نفسه لذا استعملت مضاعف TCA9548A لقراءتهما من ESP32 واحد.</string>\n    <string name="s278c85b87520">حفظ نتائج المسح</string>\n    <string name="s28626f9ab9e0">الحساس 1 (أزرق) والحساس 2 (أحمر)</string>\n    <string name="s28c479a741bf">الخريطة والألوان</string>\n    <string name="s28c82f63f568">حذف المسح؟</string>\n    <string name="s28e82b929684">السعر يظهر داخل Google Play</string>\n    <string name="s28f9777c67ff">طرح الإزاحة</string>\n    <string name="s2a04c897ef95">البيانات والتحليل</string>\n    <string name="s2a17e1aec83b">🔊 صوت يتبع تدرج الألوان</string>\n    <string name="s2ade2dd0d787">هناك جلسة مسح جارية، وفتح المسح المحفوظ سيستبدلها.</string>\n    <string name="s2b4aee573c99">سكس</string>\n    <string name="s2be755bffd63">إظهار المنشورات المخفية</string>\n    <string name="s2c82d20768b6">اقتل نفسك</string>\n    <string name="s2d2bbdc2d694">حذف</string>\n    <string name="s2d69bf6469ee">لا توجد مسوحات محفوظة بعد.</string>\n    <string name="s2d6e1ba06b38">🛡 الأمان والمحظورون</string>\n    <string name="s2da8e676276b">الصورة المختارة</string>\n    <string name="s2e0880dc8784">المركز</string>\n    <string name="s2e1a34c35c52">،</string>\n    <string name="s2e927c544b38">🚫 حظر المستخدم</string>\n    <string name="s2eda8d25c51f">إذن البلوتوث غير ممنوح بعد.</string>\n    <string name="s309e0b8188ff">النص يحتوي عبارات غير مسموحة بحسب شروط المجتمع، يرجى تعديله</string>\n    <string name="s31007ad2399b">لا توجد بيانات مكتملة بعد</string>\n    <string name="s31acd72287a1">الألوان</string>\n    <string name="s32356bf51bec">جاهز — اضغط «بدء الجلسة»</string>\n    <string name="s328ddce5bbca">رجوع</string>\n    <string name="s32af81df1cb6">خدمة الشراء لم تجهز بعد. أعد المحاولة.</string>\n    <string name="s3318a3c350a9">الوضع الداكن</string>\n    <string name="s33ff7bf5ccd5">بدء تسجيل خط</string>\n    <string name="s353933596101">تعذّر حظر المستخدم</string>\n    <string name="s359c370e973c">مباشر</string>\n    <string name="s3673b9582dd0">لم يتم العثور على المنتج unlock_connection في Play Console</string>\n    <string name="s369252008190">إذن BLUETOOTH_CONNECT غير ممنوح</string>\n    <string name="s394b0320c3b3">أعمدة 3D</string>\n    <string name="s3987a12855d6">تصدير CSV</string>\n    <string name="s3aa3721d5e1e">الأمان والمحظورون</string>\n    <string name="s3af00e83bd55">سبب آخر</string>\n    <string name="s3b6e2a02b0c9">اسم المسح</string>\n    <string name="s3bcdd3f73ff6">جارٍ التحقق من الشراء…</string>\n    <string name="s3e88cbc494cc">🗑 حذف منشوري</string>\n    <string name="s3e9e92aa8f47">الاتصال بالجهاز</string>\n    <string name="s3e9f455b0b06">الفولت يفترض قيماً خاماً من ADS1115 بمدى ±4.096V.</string>\n    <string name="s3f08fb5cbeab">تعذّر حذف الحساب. تحقق من الاتصال ثم حاول مجدداً.</string>\n    <string name="s3fec7e7c9a4a">⚪ لا توجد بيانات ميل — أرسل S1,S2,Roll,Pitch</string>\n    <string name="s40668ed5b037">إعادة إلى التلقائي</string>\n    <string name="s4093b51f686a">بدون اسم</string>\n    <string name="s444f2020c335">▶ متابعة</string>\n    <string name="s448b8e982f1a">10 أحرف على الأقل</string>\n    <string name="s45a6bdff59cb">⏸ إيقاف مؤقت</string>\n    <string name="s45dc57ec97d0">خريطة 2D</string>\n    <string name="s46e8c49bf169">غير متصل</string>\n    <string name="s46f9b87bb6ff">🔓 تفعيل الاتصال الدائم</string>\n    <string name="s47f22546d852">الموضع</string>\n    <string name="s49528d7859aa">نوع المجسّم</string>\n    <string name="s49f247f18afd">انتهاك حقوق ملكية</string>\n    <string name="s4a46afc8fccb">بدون</string>\n    <string name="s4b02ebbb30b2">تعذّر حذف المنشور</string>\n    <string name="s4b5fb3cd877f">استبدال الجلسة الحالية؟</string>\n    <string name="s4fca24dfa2f8">جراديومتر بحساسين على عمود PVC</string>\n    <string name="s50228e425fc8">🔔 تنبيه صوتي عند الميلان</string>\n    <string name="s504fc12eaa2e">شارك دائرتك ومخططاتك (ESP32، ماغنومتر، جراديومتر…) واطّلع على تجارب الآخرين</string>\n    <string name="s52b5149ec877">حساسان QMC5883L على مسافة ثابتة فوق بعضهما، والفرق بين قراءتيهما يلغي المجال الأرضي ويُبرز الأجسام المدفونة. </string>\n    <string name="s54212ceeddb6">المدى</string>\n    <string name="s548cfadc9533">اختر اللغة، وسيتغير التطبيق كله فوراً (النصوص واتجاه الواجهة).</string>\n    <string name="s54955b9d90a7">من اليسار دائماً</string>\n    <string name="s55361251492e">كتابة أصغر • خريطة أكبر</string>\n    <string name="s55b17b689fa7">على الخط</string>\n    <string name="s56ee6e0d206b">حفظ</string>\n    <string name="s5707803de0d8">الماغنومتر — تجميع البيانات (الحساس السفلي فقط)</string>\n    <string name="s5840680776f8">📄 قراءة شروط المجتمع</string>\n    <string name="s594d9c0ba1df">الجلسة بدأت — اضغط «إعادة الضبط» في الشاشة الرئيسية لتعديل الأبعاد.</string>\n    <string name="s5ac946b09361">لا يوجد مستخدمون محظورون.</string>\n    <string name="s5af7740e1dc1">عمود PVC</string>\n    <string name="s5bf826c5e57c">إغلاق</string>\n    <string name="s5d632686e85a">استعادة المشتريات</string>\n    <string name="s5d8a3ab1ea40">اتجاه الخطوط</string>\n    <string name="s5e987aaa4f18">العودة</string>\n    <string name="s5fefa0b591aa">زاوية الرؤية</string>\n    <string name="s61035724e07e">ثنائي</string>\n    <string name="s626bfb2e8dd7">لم يُسجَّل</string>\n    <string name="s62e6610b3a07">تفعيل الاتصال الدائم بجهاز ESP32 عبر البلوتوث يتطلب رسماً لمرة واحدة فقط.</string>\n    <string name="s63b5bd3207ca">ستتم عملية الشراء داخل Google Play. إذا كان المنتج قد اشتُري سابقاً، استخدم زر استعادة الشراء للتحقق من ملكيته.</string>\n    <string name="s64759f1dacc0">إجمالي المساحة</string>\n    <string name="s64c45d9a8761">الانحراف المعياري</string>\n    <string name="s669d1269fc7b">لا توجد بيانات بعد… اتصل بالجهاز من الأسفل وتأكد أن الـ ESP32 يرسل أسطراً مثل: 1234,1198 أو 1234,1198,Roll,Pitch</string>\n    <string name="s67f9557f3023">الجهاز يرسل قناة واحدة فقط؛ الحساس 2 والفرق غير متاحين.</string>\n    <string name="s6814648c33c0">نمط العرض</string>\n    <string name="s6a2183b8123a">العمق ≤ 0: راجع ارتفاع الحساس، أو الهدف قريب جداً من السطح</string>\n    <string name="s6a2ef816d026">خطأ</string>\n    <string name="s6a3f340c4e48">طرح الخلفية</string>\n    <string name="s6c063443b060">أُسّ التناقص N</string>\n    <string name="s6d339586f89f">ابدأ جلسة لعرض الخريطة</string>\n    <string name="s6e7fa958405b">الذروة عند حافة الشبكة؛ وسّع المسح حولها لتقدير أدق</string>\n    <string name="s6fd1de593a38">بالنشر توافق على شروط المجتمع: يُمنع المحتوى المسيء أو الخطِر أو المخالف للحقوق، ويمكن للآخرين الإبلاغ عنه.</string>\n    <string name="s70b0fb6c0c8a">حذف الحساب</string>\n    <string name="s71c4b932cb15">▶ ابدأ البحث</string>\n    <string name="s7306e572e3aa">تفاصيل إضافية (اختياري)</string>\n    <string name="s7342584cc77d">متماثل حول الخلفية</string>\n    <string name="s738d85b9c5a7">✅ ثبات واستقامة</string>\n    <string name="s743234fb2ed3">سطح</string>\n    <string name="s76a8344e080b">محتوى جنسي أو مسيء</string>\n    <string name="s770f8290d989">ماغنومتر محمول بحساس واحد</string>\n    <string name="s77325f2390fb">الهدف المقدَّر</string>\n    <string name="s792eaa0c6dbe">جانبي</string>\n    <string name="s7b19c818f2f4">ثبّت الجهاز قبل بدء التسجيل لتفادي شذوذ مغناطيسي وهمي.</string>\n    <string name="s7b5645f0d221">عبر الخطوط</string>\n    <string name="s7c75fec5c0f8">التصنيف</string>\n    <string name="s7d6ba93a7c05">الحساس السفلي (مصدر الماغنومتر)</string>\n    <string name="s7dc36689fb1e">حذف حسابي</string>\n    <string name="s7ea03b129bc1">المدة التقريبية</string>\n    <string name="s7ff563369bd5">نوع العرض</string>\n    <string name="s808f461e608b">تعذّر التصدير</string>\n    <string name="s813fd0a7ff04">المستخدمون المحظورون</string>\n    <string name="s824f077cc0ff">الذروة (Peak)</string>\n    <string name="s83b4b55adb2a">أخرى</string>\n    <string name="s847b1b4e4adb">إباحي</string>\n    <string name="s8581aec6d905">ثبّت الجهاز — القراءات الحالية قد تحمل شذوذاً مغناطيسياً وهمياً!</string>\n    <string name="s858cf219e3fd">إلغاء الحظر</string>\n    <string name="s8cf82c3c4e79">مراقبة الاستقامة (MPU6050)</string>\n    <string name="s8d7f308af2ff">تعذّر حفظ الموافقة، حاول مرة أخرى</string>\n    <string name="s8eb2dcb08118">تعذّر إرسال البلاغ، حاول مرة أخرى</string>\n    <string name="s8ef03fca718a">حذف الحساب عبر الويب</string>\n    <string name="s90b6c869a171">الإعدادات</string>\n    <string name="s91f33b1973f8">القراءات الحيّة</string>\n    <string name="s91f62f72933d">زر ضغط</string>\n    <string name="s91fa23bdc1fb">متوسط</string>\n    <string name="s91fc3ddd3575">عبوة ناسفة</string>\n    <string name="s9310b24a15a0">المحفوظات</string>\n    <string name="s941c58a33ab4">مدى الألوان (lo…hi)</string>\n    <string name="s9455505cc183">معاينة تجريبية — أنجز مسحاً في «الجراديومتر – تجميع البيانات» لتظهر نتائجك هنا.</string>\n    <string name="s94c13dc80a56">اسحب للتدوير • بإصبعين للتكبير</string>\n    <string name="s952269e4e46e">محتوى مزعج أو إعلانات</string>\n    <string name="s9528f8f353d5">حجم الخريطة مقابل الكتابة والأزرار</string>\n    <string name="s95d9447a63cb">أبعاد مساحة المسح</string>\n    <string name="s9646d32ac5e4">3 أحرف على الأقل</string>\n    <string name="s967210b55ff8">جراديومتر</string>\n    <string name="s96add1f151e8">العمق المقدَّر</string>\n    <string name="s98bd1e1ed4a2">تعذّر الحفظ</string>\n    <string name="s9930d1b1aa6d">فشل تسجيل الدخول</string>\n    <string name="s9970632f55af">العربية</string>\n    <string name="s999082a5d989">الشبكة صغيرة جداً لتقدير العمق</string>\n    <string name="s999b8123a934">أدخل بريدك وكلمة المرور للحساب المرتبط. الحسابات المجهولة يمكن حذفها من داخل التطبيق.</string>\n    <string name="s9a151c25140f">معاينة تجريبية للتدرج اللوني — تظهر القراءات الحقيقية عند الاتصال بالجهاز وإرسال قناتين.</string>\n    <string name="s9a6e57604b4d">لغة التطبيق</string>\n    <string name="s9d24c27efada">انقطع الاتصال بخدمة Google Play. أعد المحاولة.</string>\n    <string name="sa1ce0f65cc29">لا توجد مشاركات في هذا التصنيف بعد. كن أول من يشارك!</string>\n    <string name="sa34f33b62d04">تحرّش أو كراهية أو تنمّر</string>\n    <string name="sa4e435c6b318">سيُحذف المنشور وصورته نهائياً.</string>\n    <string name="sa52239551c32">جارٍ الاتصال…</string>\n    <string name="sa6c6c9a7945f">تجاهل الخط الحالي</string>\n    <string name="sa79bbac9c2ff">إجمالي المربعات</string>\n    <string name="sa8b316b36890">شروط المجتمع</string>\n    <string name="sa9efacf09baf">تعذّر إلغاء الحظر</string>\n    <string name="sab0a9481e1af">تعذّر تسجيل الإعجاب</string>\n    <string name="sac52f826e970">متوسط الخط</string>\n    <string name="sacb6e215a8c5">غير مسجّل الدخول</string>\n    <string name="sadd3e6da0a25">بدء الجلسة</string>\n    <string name="safaf81ee7d90">نقطي / كروي</string>\n    <string name="sb0e0da203ca6">← رجوع للمسح</string>\n    <string name="sb12bc61fa7d5">تعذّر إخفاء المنشور</string>\n    <string name="sb19837126601">بطارية 18650</string>\n    <string name="sb257b4e1692f">إزالة</string>\n    <string name="sb262b69e3a5e">تفاصيل التحليل</string>\n    <string name="sb3662a351414">الذروة (x , y)</string>\n    <string name="sb40229c37085">تعذّر الاتصال بالسحابة. تحقق من الإنترنت وتفعيل الدخول المجهول في Firebase</string>\n    <string name="sb5b126bd23e6">مخصص</string>\n    <string name="sb5ce96d4ea4d">استبدال</string>\n    <string name="sb8337e0229de">• يمكن لأي مستخدم الإبلاغ عن أي منشور وحظر أي مستخدم من قائمة ⋮ في المنشور. </string>\n    <string name="sb8816725f498">⚠ خطر ميلان / اهتزاز اليد</string>\n    <string name="sb8b582483b2c">بطاقة الذاكرة SD</string>\n    <string name="sb8bcb17d5fdc">إعادة الضبط</string>\n    <string name="sb8cc2a0ff063">📷  اختر صورة أو مخطط الدائرة</string>\n    <string name="sb996fc68b58a">مسح </string>\n    <string name="sba89cfd484c6">إعادة</string>\n    <string name="sbaffa49c77ea">العنوان</string>\n    <string name="sbc3e19abf239">علوي</string>\n    <string name="sbccc12bf8bc8">المتوسط</string>\n    <string name="sbd37fe581137">النص يحتوي عبارات غير مسموحة بحسب شروط المجتمع</string>\n    <string name="sbda2694b24f0">صنع قنبلة</string>\n    <string name="sbe2d0ab889dc">⚙️ الإعدادات</string>\n    <string name="sbf0769d9d2ea">جارٍ النشر…</string>\n    <string name="sc227c1d0e6f1">🚩 إبلاغ عن المنشور</string>\n    <string name="sc2dbc490ccc0">🙈 إخفاء المنشور</string>\n    <string name="sc309e4b8cbd9">شكل الهدف (للعمق)</string>\n    <string name="sc58a1e961813">إرسال البلاغ</string>\n    <string name="sc5eb88520618">تعذّر تقدير العمق (الشذوذ غير مكتمل أو ضيق جداً)</string>\n    <string name="sc619ee36291e">إعدادات البحث الحي</string>\n    <string name="sc6dcc9324dfc">خطي / أسطواني</string>\n    <string name="sca8d6dc81c12">فحص الأذونات والبحث عن الأجهزة</string>\n    <string name="scb732d3850f3">جارٍ حذف الحساب…</string>\n    <string name="scbab6505da78">الإشارة ثلاثية الأبعاد (S1 − S2)</string>\n    <string name="scc1ff070242f">تأكيد حذف الحساب</string>\n    <string name="scdad012e3c82">تعذّر إظهار المنشورات</string>\n    <string name="sce111ee99b5a">العمق تحت السطح</string>\n    <string name="sce64ed5bd5de">الملف تالف أو غير مقروء</string>\n    <string name="scf550375c1ba">إدارة الجلسة</string>\n    <string name="sd23589de57e7">زر Scan في الجهاز: عند الضغط يرسل الـ ESP32 السطر SCAN فيبدأ البحث، </string>\n    <string name="sd294de456aa7">كامل المدى</string>\n    <string name="sd2fbd1e5fc41">بانتظار اكتمال أول خط مسح…</string>\n    <string name="sd351ec860c0b">الأدنى / الأعلى</string>\n    <string name="sd402e4cf8b82">شكل الهدف</string>\n    <string name="sd4c6598d6ffa">حسناً</string>\n    <string name="sd61986163b2f">حفظ النتائج</string>\n    <string name="sd6334daf1393">لا توجد أجهزة مقترنة. اقترن بالـ ESP32 من إعدادات البلوتوث في الهاتف أولاً.</string>\n    <string name="sd68023ff08e4">تم تحميل مسح محفوظ</string>\n    <string name="sd6cc145a16df">مسجّل</string>\n    <string name="sd7155e9c4790">استعمل مكتبة BluetoothSerial وأرسل SCAN عند ضغط زر المسح.</string>\n    <string name="sd76522a03537">اللغة</string>\n    <string name="sd79dbc5be981">إيقاف الجلسة بالخطوط المكتملة</string>\n    <string name="sd84ad8a7e6ab">اتصال بالجهاز المختار</string>\n    <string name="sd8c454bccd43">من اليمين ⬅</string>\n    <string name="sd8d9f47da3bf">المسافة حساس ← مركز الهدف</string>\n    <string name="sd97144ca792c">مجسّم 3D</string>\n    <string name="sd973429d76c3">الذروة</string>\n    <string name="sdb1825eda220">ماغنومتر</string>\n    <string name="sdcfdeffd448c">تم حذف منشورك</string>\n    <string name="sde10d66e16d8">لوحة الألوان</string>\n    <string name="sdf9e5f543878">أعمدة</string>\n    <string name="sdfa02e2bde6e">أضف دائرتك أو اختراعك</string>\n    <string name="se02ea0db55d7">الإبلاغ عن المنشور</string>\n    <string name="se08d9297b8c9">متعرّج (ذهاب وإياب)</string>\n    <string name="se093b7123876">الإحصاءات</string>\n    <string name="se0a06011c2ab">هل تريد حذف حسابك نهائياً؟</string>\n    <string name="se487d3ed8ef9">مقاومة 10k</string>\n    <string name="se73a4671ff34">المركز (x , y)</string>\n    <string name="se776b0209b50">إلغاء</string>\n    <string name="se83aaf45fd09">ماجما</string>\n    <string name="se871c6acc783">نطاق الألوان</string>\n    <string name="se91be69356d0">خريطة حرارية 2D</string>\n    <string name="se93c060f86ae">اباحي</string>\n    <string name="se9f06a3b5258">من اليسار ➜</string>\n    <string name="sebd4b515baa3">متصل</string>\n    <string name="sebe163b6f839">تنعيم الألوان (استيفاء)</string>\n    <string name="sec28c04663be">الجراديومتر — تجميع البيانات (الحساس 1 + الحساس 2)</string>\n    <string name="sec6a5ed9e74f">ESP32 يرسل القراءات عبر Bluetooth SPP</string>\n    <string name="see40e01ff641">مقترح</string>\n    <string name="see481e84864c">عملية الشراء معلّقة. سيُفتح الاتصال بعد تأكيد Google Play.</string>\n    <string name="sef314668d225">الوصف (فكرة العمل، التوصيلات، الملاحظات)</string>\n    <string name="sef81ec96a8bb">المركز المقدَّر (Centroid)</string>\n    <string name="sf12384b96e33">تغيير الصورة</string>\n    <string name="sf1aa4a6e687a">الفرق S1 − S2</string>\n    <string name="sf35a1d04b920">إنهاء الخط</string>\n    <string name="sf4570ef4f183">تباين كبير بين الطرق؛ اعتبر النتيجة تقريبية جداً</string>\n    <string name="sf486d2dfc576">💳 شراء فتح الاتصال عبر Google Play</string>\n    <string name="sf6d6a37a3332">البلوتوث مُطفأ، سيُطلب تشغيله عند الفحص.</string>\n    <string name="sf8949a706a5c">👤 أنت</string>\n    <string name="sf8a9e7d05e78">فتح</string>\n    <string name="sfa92f72b94b4">إعدادات الفحص النهائي</string>\n    <string name="sfb673bb9fe72">متوسط عام</string>\n    <string name="sfe68598ad245">الحساس 2</string>\n    <string name="sfe8a9b052575">تم إخفاء المنشور</string>\n    <string name="community_report_post">إبلاغ عن المنشور</string>\n    <string name="community_block_user">حظر المستخدم</string>\n    <string name="copy_uid">نسخ UID</string>\n    <string name="create_web_deletion_token">إنشاء رمز حذف الحساب عبر الويب</string>\n    <string name="copy_deletion_token">نسخ رمز الحذف</string>\n    <string name="grid_line_point">الخط %1$d • النقطة %2$d: </string>\n    <string name="grid_line_square">الخط %1$d • المربع %2$d: </string>\n    <string name="grid_peak_position">الذروة: خط %1$d • نقطة %2$d</string>\n    <string name="grid_lines_count">عدد الخطوط: %1$d</string>\n    <string name="grid_points_per_line">النقاط لكل خط: %1$d</string>\n    <string name="grid_line_length">طول الخط: %1$.1f م</string>\n    <string name="grid_line_spacing">المسافة بين الخطوط: %1$.1f م</string>\n    <string name="grid_samples_too_few">عدد العينات قليل جداً (%1$d). أعد تسجيل الخط.</string>\n    <string name="live_samples_rate">%1$d عينة/ث • %2$d إجمالي</string>\n    <string name="final_depth_value">%1$.2f م</string>\n    <string name="network_dimensions">الشبكة: %1$d خط × %2$d نقطة • الإحداثيات بالمتر (x على الخط، y بين الخطوط)</string>\n    <string name="grid_total_area">إجمالي المساحة: %1$.1f م²</string>\n    <string name="grid_low_color">أدنى لون (بارد): %1$.2f %2$s</string>\n    <string name="grid_high_color">أعلى لون (ساخن): %1$.2f %2$s</string>\n    <string name="grid_sensor_height">ارتفاع الحساس السفلي عن الأرض: %1$.2f م</string>\n    <string name="grid_peak_coordinates">x=%1$.2f م ، y=%2$.2f م</string>\n    <string name="grid_centroid_coordinates">x=%1$.2f م ، y=%2$.2f م</string>\n    <string name="grid_position">خط %1$d • نقطة %2$d</string>\n    <string name="grid_depth_value">%1$.2f م</string>\n    <string name="grid_distance_value">%1$.2f م</string>\n    <string name="grid_depth_range">%1$.2f … %2$.2f م</string>\n    <string name="grid_warning_prefix">⚠ %1$s</string>\n    <string name="grid_ready_line_status">جاهز للخط %1$d من %2$d • %3$s</string>\n    <string name="grid_recording_status">يسجّل الخط %1$d • %2$d عينة • %3$s</string>\n    <string name="grid_finished_status">اكتمل المسح (%1$d خط)</string>\n    <string name="live_idle_status">جاهز • %1$d مربع (%2$d×%3$d) — ابدأ من الزر أو من زر Scan بالجهاز</string>\n    <string name="live_running_status">يسجّل • %1$d/%2$d مربع • %3$s</string>\n    <string name="live_paused_status">متوقف مؤقتاً • %1$d/%2$d مربع — اضغط «متابعة»</string>\n    <string name="live_finished_status">اكتمل المسح • %1$d مربع • %2$s</string>\n    <string name="final_isolation">عزل الهدف %1$d%%</string>\n    <string name="final_depth_range">%1$.1f … %2$.1f م</string>\n    <string name="final_peak_position">خط %1$d • نقطة %2$d</string>\n    <string name="live_rate">%1$d ث</string>\n    <string name="grid_depth_summary">العمق ≈ %1$.2f م (%2$.1f–%3$.1f) • %4$s</string>\n    <string name="grid_sensor_selected">الحساس السفلي المختار: %1$s</string>\n    <string name="grid_cell_both">%1$sS1=%2$.1f | S2=%3$.1f | Δ=%4$.1f</string>\n    <string name="grid_cell_one">%1$sS1=%2$.1f | S2=—</string>\n    <string name="grid_cell_unmeasured">%1$sلم تُقَس</string>\n    <string name="grid_cell_single">%1$s%2$.2f %3$s</string>\n    <string name="grid_peak_value">%1$.2f %2$s</string>\n    <string name="grid_centroid_position">خط %1$.2f • نقطة %2$.2f</string>\n    <string name="grid_statistics_range">%1$.2f … %2$.2f %3$s</string>\n    <string name="live_cell_detail">S1=%1$s  S2=%2$s  Δ=%3$s</string>\n    <string name="live_peak_difference">أكبر |S1−S2| في آخر %1$d عينة: %2$.1f</string>\n    <string name="grid_depth_error">تعذّر تقدير العمق — %1$s</string>\n    <string name="live_grid_total">%1$d</string>\n    <string name="live_tilt_explanation">إذا تجاوز Roll أو Pitch %1$d° تظهر بطاقة حمراء، وتصدر نغمة قصيرة متكررة أثناء التسجيل فقط.</string>\n    <string name="live_roll_pitch">Roll=%1$s   Pitch=%2$s   (الحد %3$d°)</string>\n    <string name="final_sensor_height">ارتفاع الحساس السفلي عن الأرض: %1$.2f م</string>\n    <string name="final_warning_prefix">⚠ %1$s</string>\n    <string name="final_xy">x %1$.2f\ny %2$.2f</string>\n    <string name="final_centroid_position">خط %1$.1f • نقطة %2$.1f</string>\n    <string name="community_block_confirm_title">حظر %1$s؟</string>\n    <string name="community_safety_count">🛡 الأمان والمحظورون (%1$d)</string>\n    <string name="community_more_components">+%1$d</string>\n    <string name="community_author">👤 %1$s</string>\n    <string name="community_blocked_name">🚫 %1$s</string>\n    <string name="community_hidden_count">المنشورات المخفية: %1$d</string>\n    <string name="community_publish_error">تعذّر النشر: %1$s</string>\n    <string name="community_blocked_user">تم حظر %1$s، ولن تظهر لك منشوراته</string>\n    <string name="connection_extra_detail"> • %1$s</string>\n    <string name="connection_sample_rate"> • %1$d عينة/ث</string>\n    <string name="connection_price_once">🔒 اتصال بالجهاز المختار (%1$s مرة واحدة)</string>\n    <string name="paywall_provider">دفعة واحدة • بلا اشتراك • بالعملات الرقمية عبر %1$s</string>\n    <string name="billing_connect_error">تعذر الاتصال بخدمة Google Play: %1$s</string>\n    <string name="billing_product_error">تعذر تحميل المنتج: %1$s</string>\n    <string name="billing_launch_error">تعذر بدء الشراء: %1$s</string>\n    <string name="billing_query_error">تعذر التحقق من المشتريات: %1$s</string>\n    <string name="billing_purchase_error">فشلت عملية الشراء: %1$s</string>\n    <string name="billing_ack_error">تعذر تأكيد الشراء: %1$s</string>\n    <string name="archive_storage_location">مكان الحفظ الحالي: %1$s</string>\n    <string name="archive_saved">تم الحفظ (%1$s): %2$s</string>\n    <string name="archive_opened">تم فتح: %1$s</string>\n    <string name="archive_delete_confirm">سيُحذف «%1$s» نهائياً من الذاكرة.</string>\n    <string name="archive_survey_summary">%1$s • %2$d خط × %3$d نقطة</string>\n    <string name="archive_storage_place">مكان الحفظ: %1$s</string>\n    <string name="archive_hidden_items">مكان الحفظ الحالي: %1$s • %2$d عنصر</string>\n    <string name="account_uid">UID: %1$s</string>\n    <string name="depth_profile_along">على الخط</string>\n    <string name="depth_profile_across">عبر الخطوط</string>\n    <string name="depth_part_half_width">نصف العرض (%1$s)</string>\n    <string name="depth_part_max_slope">الميل الأقصى (%1$s)</string>\n    <string name="depth_warning_too_small">الشبكة صغيرة جداً لتقدير العمق</string>\n    <string name="depth_warning_incomplete">تعذّر تقدير العمق (الشذوذ غير مكتمل أو ضيق جداً)</string>\n    <string name="depth_warning_half_peak">لم ينخفض المنحنى إلى نصف الذروة (%1$s)</string>\n    <string name="depth_warning_half_width_one_side">نصف العرض (%1$s) مقاس من جانب واحد فقط</string>\n    <string name="depth_warning_peak_narrow">القمة أضيق من تباعد العينات (%1$s): زِد كثافة النقاط/الخطوط</string>\n    <string name="depth_warning_edge">الذروة عند حافة الشبكة؛ وسّع المسح حولها لتقدير أدق</string>\n    <string name="depth_warning_spread">تباين كبير بين الطرق؛ اعتبر النتيجة تقريبية جداً</string>\n    <string name="depth_warning_nonpositive">العمق ≤ 0: راجع ارتفاع الحساس، أو الهدف قريب جداً من السطح</string>\n    <string name="bluetooth_disconnect_error">انقطع الاتصال: %1$s</string>\n    <string name="live_color_sensitivity">حساسية الألوان ×%1$.1f  (تشبّع عند ±%2$.0f)</string>\n    <string name="nowpay_pay_now">💳 الدفع الآن (Pay Now)</string>\n    <string name="nowpay_pay_again">💳 فتح صفحة الدفع مجدداً</string>\n    <string name="nowpay_confirm">✅ لقد أتممت الدفع</string>\n    <string name="nowpay_verifying">جارٍ التحقق من الدفع…</string>\n    <string name="nowpay_hint_first">1) اضغط «الدفع الآن» لفتح صفحة الدفع في المتصفح.\\n2) بعد إتمام الدفع عُد هنا واضغط «لقد أتممت الدفع».</string>\n    <string name="nowpay_hint_opened">بعد إتمام الدفع (قد تستغرق تأكيدات الشبكة بضع دقائق) عُد إلى التطبيق واضغط «لقد أتممت الدفع».</string>\n</resources>', 'app/src/main/java/io/mycompany/gradiometer/i18n/StringResourceMap.kt': 'package io.mycompany.gradiometer.i18n\n\nimport io.mycompany.gradiometer.R\n\n/** Generated lookup from source literals to Android string resources. */\ninternal object StringResourceMap {\n    val ids: Map<String, Int> = mapOf(\n        "كتابة أكبر • خريطة أصغر" to R.string.s0060cd948919,\n        "البحث بدأ — اضغط «إعادة» في الشاشة الرئيسية لتعديل الأبعاد." to R.string.s011437d99661,\n        "اسمك (اختياري)" to R.string.s014ab8f7d27a,\n        "فشل الاتصال" to R.string.s01ca4e017ecc,\n        "لاحقاً" to R.string.s01f20d5196be,\n        "تم حذف الحساب بنجاح." to R.string.s01f9be33f44b,\n        "← رجوع للخريطة" to R.string.s02188541b0f8,\n        "صنع متفجرات" to R.string.s04acaf8c43b0,\n        "➕  أضف دائرتك" to R.string.s04eb0263a246,\n        "الحساس 1" to R.string.s05494c1a737b,\n        "مظهر داكن لكل شاشات التطبيق." to R.string.s05ac25688e00,\n        "فريق Gradiometer" to R.string.s0722c7061c72,\n        "سيتم حذف ملفك الشخصي ومنشوراتك وصورك وبيانات المصادقة. لا يمكن التراجع عن هذه العملية." to R.string.s07ed109af5b6,\n        "أوافق وأتابع" to R.string.s08d29af0f911,\n        "تلقائي (2%–98%)" to R.string.s0b193e3696be,\n        "مصدر البيانات" to R.string.s0b5aa2d89f7b,\n        "يرسل الجهاز السطر بالصيغة: S1,S2,Roll,Pitch (الزوايا بالدرجات). " to R.string.s0d2d0e438c17,\n        "مجهول" to R.string.s0ded3785b2ee,\n        "نوع المجسّم وعزل الهدف وزاوية الرؤية تظهر عند اختيار مجسّم 3D." to R.string.s0dfa89a30a81,\n        "المكونات (افصل بينها بفاصلة أو سطر جديد)" to R.string.s0e17978dad1a,\n        "ويحق لنا حذف المحتوى المخالف وإيقاف أصحابه دون إشعار مسبق. لا تسامح مع المحتوى المسيء." to R.string.s0fc0125295f7,\n        "المسوحات المحفوظة" to R.string.s1022aec48740,\n        "حذف منشورك؟" to R.string.s1072dc165d65,\n        "▶ بحث جديد" to R.string.s115e5d9fda12,\n        "الكل" to R.string.s11fdef2dc5f8,\n        "ذاكرة الجهاز" to R.string.s127a35e92710,\n        "الإشارة الحيّة" to R.string.s139f12990999,\n        "يرسل الجهاز سطراً نصياً لكل عينة بالشكل S1,S2 وينتهي بسطر جديد، وهو ما يقرؤه التطبيق مباشرة. " to R.string.s13e4880a8781,\n        "التحليل" to R.string.s14d948a0bc32,\n        "الفرق  S1 − S2" to R.string.s1517f15e5fd5,\n        "الفحص النهائي — جراديومتر (S1 − S2)" to R.string.s157003f4e2ed,\n        "تقدير العمق (Depth)" to R.string.s189a7331338b,\n        "الفرق S1−S2" to R.string.s18b30b96d613,\n        "الإحداثي" to R.string.s18cf2ec4eeab,\n        "تقدير تقريبي (عادة ±30%): يفترض هدفاً معزولاً وخلفية مطروحة جيداً." to R.string.s196bc7f726ab,\n        "حراري" to R.string.s199588980867,\n        "القيمة" to R.string.s1a39dcff5b40,\n        "مفتاح تشغيل" to R.string.s1ac090bd1eba,\n        "شكراً لك. تم إرسال البلاغ إلى المشرف وإخفاء المنشور من قائمتك" to R.string.s1acc85ef6cdb,\n        "مجتمع الاختراعات والدوائر" to R.string.s1ad88159edab,\n        "قطع الاتصال" to R.string.s1adee0bac8a4,\n        "محتوى خطِر أو غير قانوني (أسلحة، متفجرات، إيذاء)" to R.string.s1b277f7abccc,\n        "تم تصدير CSV" to R.string.s1b6ad27ea16c,\n        "انتهت مهلة رفع الصورة، تحقق من الاتصال وأعد المحاولة" to R.string.s1d8515e03279,\n        "مربع جديد كل:" to R.string.s1da8b776ad60,\n        "يجب الموافقة على شروط المجتمع قبل النشر" to R.string.s1dedafec8220,\n        "حدة النغمة تتبع لون القيمة المسجّلة (المصدر المختار في الشاشة الرئيسية): غليظة عند أول التدرج وحادة عند آخره. تعمل أثناء التسجيل فقط." to R.string.s1e070ee3812d,\n        "أبعاد الصفحة" to R.string.s1e9867eafeb6,\n        "تعذّر تقدير العمق" to R.string.s1ebe667240f0,\n        "لا تصل بيانات من الجهاز — تحقق من الاتصال (الإعدادات)." to R.string.s20228b21993f,\n        "نشر" to R.string.s20e73c7c9f14,\n        "صناعة قنبلة" to R.string.s212a7bfed5b9,\n        "لن تظهر لك منشورات هذا المستخدم بعد الآن. يمكنك إلغاء الحظر من «الأمان والمحظورون»." to R.string.s2285ed7e51b6,\n        "الأجهزة المقترنة" to R.string.s234cbe68ff56,\n        "حظر" to R.string.s2430be9cad9a,\n        "وضغطة ثانية تُوقفه مؤقتاً، وثالثة تتابع من نفس المربع. نفس الشيء يفعله زر الصفحة." to R.string.s25700da434ba,\n        "نسخة مبسطة للمسح الشبكي بحساس سفلي واحد مناسبة لتجارب الكشف السريعة، مع مفتاح تشغيل وبطارية قابلة للشحن." to R.string.s25a28e03dd4d,\n        "التسجيل" to R.string.s26ddedc86041,\n        "للحساسين العنوان I2C نفسه لذا استعملت مضاعف TCA9548A لقراءتهما من ESP32 واحد." to R.string.s275fdbccf446,\n        "حفظ نتائج المسح" to R.string.s278c85b87520,\n        "الحساس 1 (أزرق) والحساس 2 (أحمر)" to R.string.s28626f9ab9e0,\n        "الخريطة والألوان" to R.string.s28c479a741bf,\n        "حذف المسح؟" to R.string.s28c82f63f568,\n        "السعر يظهر داخل Google Play" to R.string.s28e82b929684,\n        "طرح الإزاحة" to R.string.s28f9777c67ff,\n        "البيانات والتحليل" to R.string.s2a04c897ef95,\n        "🔊 صوت يتبع تدرج الألوان" to R.string.s2a17e1aec83b,\n        "هناك جلسة مسح جارية، وفتح المسح المحفوظ سيستبدلها." to R.string.s2ade2dd0d787,\n        "سكس" to R.string.s2b4aee573c99,\n        "إظهار المنشورات المخفية" to R.string.s2be755bffd63,\n        "اقتل نفسك" to R.string.s2c82d20768b6,\n        "حذف" to R.string.s2d2bbdc2d694,\n        "لا توجد مسوحات محفوظة بعد." to R.string.s2d69bf6469ee,\n        "🛡 الأمان والمحظورون" to R.string.s2d6e1ba06b38,\n        "الصورة المختارة" to R.string.s2da8e676276b,\n        "المركز" to R.string.s2e0880dc8784,\n        "،" to R.string.s2e1a34c35c52,\n        "🚫 حظر المستخدم" to R.string.s2e927c544b38,\n        "إذن البلوتوث غير ممنوح بعد." to R.string.s2eda8d25c51f,\n        "النص يحتوي عبارات غير مسموحة بحسب شروط المجتمع، يرجى تعديله" to R.string.s309e0b8188ff,\n        "لا توجد بيانات مكتملة بعد" to R.string.s31007ad2399b,\n        "الألوان" to R.string.s31acd72287a1,\n        "جاهز — اضغط «بدء الجلسة»" to R.string.s32356bf51bec,\n        "رجوع" to R.string.s328ddce5bbca,\n        "خدمة الشراء لم تجهز بعد. أعد المحاولة." to R.string.s32af81df1cb6,\n        "الوضع الداكن" to R.string.s3318a3c350a9,\n        "بدء تسجيل خط" to R.string.s33ff7bf5ccd5,\n        "تعذّر حظر المستخدم" to R.string.s353933596101,\n        "مباشر" to R.string.s359c370e973c,\n        "لم يتم العثور على المنتج unlock_connection في Play Console" to R.string.s3673b9582dd0,\n        "إذن BLUETOOTH_CONNECT غير ممنوح" to R.string.s369252008190,\n        "أعمدة 3D" to R.string.s394b0320c3b3,\n        "تصدير CSV" to R.string.s3987a12855d6,\n        "الأمان والمحظورون" to R.string.s3aa3721d5e1e,\n        "سبب آخر" to R.string.s3af00e83bd55,\n        "اسم المسح" to R.string.s3b6e2a02b0c9,\n        "جارٍ التحقق من الشراء…" to R.string.s3bcdd3f73ff6,\n        "🗑 حذف منشوري" to R.string.s3e88cbc494cc,\n        "الاتصال بالجهاز" to R.string.s3e9e92aa8f47,\n        "الفولت يفترض قيماً خاماً من ADS1115 بمدى ±4.096V." to R.string.s3e9f455b0b06,\n        "تعذّر حذف الحساب. تحقق من الاتصال ثم حاول مجدداً." to R.string.s3f08fb5cbeab,\n        "⚪ لا توجد بيانات ميل — أرسل S1,S2,Roll,Pitch" to R.string.s3fec7e7c9a4a,\n        "إعادة إلى التلقائي" to R.string.s40668ed5b037,\n        "بدون اسم" to R.string.s4093b51f686a,\n        "▶ متابعة" to R.string.s444f2020c335,\n        "10 أحرف على الأقل" to R.string.s448b8e982f1a,\n        "⏸ إيقاف مؤقت" to R.string.s45a6bdff59cb,\n        "خريطة 2D" to R.string.s45dc57ec97d0,\n        "غير متصل" to R.string.s46e8c49bf169,\n        "🔓 تفعيل الاتصال الدائم" to R.string.s46f9b87bb6ff,\n        "الموضع" to R.string.s47f22546d852,\n        "نوع المجسّم" to R.string.s49528d7859aa,\n        "انتهاك حقوق ملكية" to R.string.s49f247f18afd,\n        "بدون" to R.string.s4a46afc8fccb,\n        "تعذّر حذف المنشور" to R.string.s4b02ebbb30b2,\n        "استبدال الجلسة الحالية؟" to R.string.s4b5fb3cd877f,\n        "جراديومتر بحساسين على عمود PVC" to R.string.s4fca24dfa2f8,\n        "🔔 تنبيه صوتي عند الميلان" to R.string.s50228e425fc8,\n        "شارك دائرتك ومخططاتك (ESP32، ماغنومتر، جراديومتر…) واطّلع على تجارب الآخرين" to R.string.s504fc12eaa2e,\n        "حساسان QMC5883L على مسافة ثابتة فوق بعضهما، والفرق بين قراءتيهما يلغي المجال الأرضي ويُبرز الأجسام المدفونة. " to R.string.s52b5149ec877,\n        "المدى" to R.string.s54212ceeddb6,\n        "اختر اللغة، وسيتغير التطبيق كله فوراً (النصوص واتجاه الواجهة)." to R.string.s548cfadc9533,\n        "من اليسار دائماً" to R.string.s54955b9d90a7,\n        "كتابة أصغر • خريطة أكبر" to R.string.s55361251492e,\n        "على الخط" to R.string.s55b17b689fa7,\n        "حفظ" to R.string.s56ee6e0d206b,\n        "الماغنومتر — تجميع البيانات (الحساس السفلي فقط)" to R.string.s5707803de0d8,\n        "📄 قراءة شروط المجتمع" to R.string.s5840680776f8,\n        "الجلسة بدأت — اضغط «إعادة الضبط» في الشاشة الرئيسية لتعديل الأبعاد." to R.string.s594d9c0ba1df,\n        "لا يوجد مستخدمون محظورون." to R.string.s5ac946b09361,\n        "عمود PVC" to R.string.s5af7740e1dc1,\n        "إغلاق" to R.string.s5bf826c5e57c,\n        "استعادة المشتريات" to R.string.s5d632686e85a,\n        "اتجاه الخطوط" to R.string.s5d8a3ab1ea40,\n        "العودة" to R.string.s5e987aaa4f18,\n        "زاوية الرؤية" to R.string.s5fefa0b591aa,\n        "ثنائي" to R.string.s61035724e07e,\n        "لم يُسجَّل" to R.string.s626bfb2e8dd7,\n        "تفعيل الاتصال الدائم بجهاز ESP32 عبر البلوتوث يتطلب رسماً لمرة واحدة فقط." to R.string.s62e6610b3a07,\n        "ستتم عملية الشراء داخل Google Play. إذا كان المنتج قد اشتُري سابقاً، استخدم زر استعادة الشراء للتحقق من ملكيته." to R.string.s63b5bd3207ca,\n        "إجمالي المساحة" to R.string.s64759f1dacc0,\n        "الانحراف المعياري" to R.string.s64c45d9a8761,\n        "لا توجد بيانات بعد… اتصل بالجهاز من الأسفل وتأكد أن الـ ESP32 يرسل أسطراً مثل: 1234,1198 أو 1234,1198,Roll,Pitch" to R.string.s669d1269fc7b,\n        "الجهاز يرسل قناة واحدة فقط؛ الحساس 2 والفرق غير متاحين." to R.string.s67f9557f3023,\n        "نمط العرض" to R.string.s6814648c33c0,\n        "العمق ≤ 0: راجع ارتفاع الحساس، أو الهدف قريب جداً من السطح" to R.string.s6a2183b8123a,\n        "خطأ" to R.string.s6a2ef816d026,\n        "طرح الخلفية" to R.string.s6a3f340c4e48,\n        "أُسّ التناقص N" to R.string.s6c063443b060,\n        "ابدأ جلسة لعرض الخريطة" to R.string.s6d339586f89f,\n        "الذروة عند حافة الشبكة؛ وسّع المسح حولها لتقدير أدق" to R.string.s6e7fa958405b,\n        "بالنشر توافق على شروط المجتمع: يُمنع المحتوى المسيء أو الخطِر أو المخالف للحقوق، ويمكن للآخرين الإبلاغ عنه." to R.string.s6fd1de593a38,\n        "حذف الحساب" to R.string.s70b0fb6c0c8a,\n        "▶ ابدأ البحث" to R.string.s71c4b932cb15,\n        "تفاصيل إضافية (اختياري)" to R.string.s7306e572e3aa,\n        "متماثل حول الخلفية" to R.string.s7342584cc77d,\n        "✅ ثبات واستقامة" to R.string.s738d85b9c5a7,\n        "سطح" to R.string.s743234fb2ed3,\n        "محتوى جنسي أو مسيء" to R.string.s76a8344e080b,\n        "ماغنومتر محمول بحساس واحد" to R.string.s770f8290d989,\n        "الهدف المقدَّر" to R.string.s77325f2390fb,\n        "جانبي" to R.string.s792eaa0c6dbe,\n        "ثبّت الجهاز قبل بدء التسجيل لتفادي شذوذ مغناطيسي وهمي." to R.string.s7b19c818f2f4,\n        "عبر الخطوط" to R.string.s7b5645f0d221,\n        "التصنيف" to R.string.s7c75fec5c0f8,\n        "الحساس السفلي (مصدر الماغنومتر)" to R.string.s7d6ba93a7c05,\n        "حذف حسابي" to R.string.s7dc36689fb1e,\n        "المدة التقريبية" to R.string.s7ea03b129bc1,\n        "نوع العرض" to R.string.s7ff563369bd5,\n        "تعذّر التصدير" to R.string.s808f461e608b,\n        "المستخدمون المحظورون" to R.string.s813fd0a7ff04,\n        "الذروة (Peak)" to R.string.s824f077cc0ff,\n        "أخرى" to R.string.s83b4b55adb2a,\n        "إباحي" to R.string.s847b1b4e4adb,\n        "ثبّت الجهاز — القراءات الحالية قد تحمل شذوذاً مغناطيسياً وهمياً!" to R.string.s8581aec6d905,\n        "إلغاء الحظر" to R.string.s858cf219e3fd,\n        "مراقبة الاستقامة (MPU6050)" to R.string.s8cf82c3c4e79,\n        "تعذّر حفظ الموافقة، حاول مرة أخرى" to R.string.s8d7f308af2ff,\n        "تعذّر إرسال البلاغ، حاول مرة أخرى" to R.string.s8eb2dcb08118,\n        "حذف الحساب عبر الويب" to R.string.s8ef03fca718a,\n        "الإعدادات" to R.string.s90b6c869a171,\n        "القراءات الحيّة" to R.string.s91f33b1973f8,\n        "زر ضغط" to R.string.s91f62f72933d,\n        "متوسط" to R.string.s91fa23bdc1fb,\n        "عبوة ناسفة" to R.string.s91fc3ddd3575,\n        "المحفوظات" to R.string.s9310b24a15a0,\n        "مدى الألوان (lo…hi)" to R.string.s941c58a33ab4,\n        "معاينة تجريبية — أنجز مسحاً في «الجراديومتر – تجميع البيانات» لتظهر نتائجك هنا." to R.string.s9455505cc183,\n        "اسحب للتدوير • بإصبعين للتكبير" to R.string.s94c13dc80a56,\n        "محتوى مزعج أو إعلانات" to R.string.s952269e4e46e,\n        "حجم الخريطة مقابل الكتابة والأزرار" to R.string.s9528f8f353d5,\n        "أبعاد مساحة المسح" to R.string.s95d9447a63cb,\n        "3 أحرف على الأقل" to R.string.s9646d32ac5e4,\n        "جراديومتر" to R.string.s967210b55ff8,\n        "العمق المقدَّر" to R.string.s96add1f151e8,\n        "تعذّر الحفظ" to R.string.s98bd1e1ed4a2,\n        "فشل تسجيل الدخول" to R.string.s9930d1b1aa6d,\n        "العربية" to R.string.s9970632f55af,\n        "الشبكة صغيرة جداً لتقدير العمق" to R.string.s999082a5d989,\n        "أدخل بريدك وكلمة المرور للحساب المرتبط. الحسابات المجهولة يمكن حذفها من داخل التطبيق." to R.string.s999b8123a934,\n        "معاينة تجريبية للتدرج اللوني — تظهر القراءات الحقيقية عند الاتصال بالجهاز وإرسال قناتين." to R.string.s9a151c25140f,\n        "لغة التطبيق" to R.string.s9a6e57604b4d,\n        "انقطع الاتصال بخدمة Google Play. أعد المحاولة." to R.string.s9d24c27efada,\n        "لا توجد مشاركات في هذا التصنيف بعد. كن أول من يشارك!" to R.string.sa1ce0f65cc29,\n        "تحرّش أو كراهية أو تنمّر" to R.string.sa34f33b62d04,\n        "سيُحذف المنشور وصورته نهائياً." to R.string.sa4e435c6b318,\n        "جارٍ الاتصال…" to R.string.sa52239551c32,\n        "تجاهل الخط الحالي" to R.string.sa6c6c9a7945f,\n        "إجمالي المربعات" to R.string.sa79bbac9c2ff,\n        "شروط المجتمع" to R.string.sa8b316b36890,\n        "تعذّر إلغاء الحظر" to R.string.sa9efacf09baf,\n        "تعذّر تسجيل الإعجاب" to R.string.sab0a9481e1af,\n        "متوسط الخط" to R.string.sac52f826e970,\n        "غير مسجّل الدخول" to R.string.sacb6e215a8c5,\n        "بدء الجلسة" to R.string.sadd3e6da0a25,\n        "نقطي / كروي" to R.string.safaf81ee7d90,\n        "← رجوع للمسح" to R.string.sb0e0da203ca6,\n        "تعذّر إخفاء المنشور" to R.string.sb12bc61fa7d5,\n        "بطارية 18650" to R.string.sb19837126601,\n        "إزالة" to R.string.sb257b4e1692f,\n        "تفاصيل التحليل" to R.string.sb262b69e3a5e,\n        "الذروة (x , y)" to R.string.sb3662a351414,\n        "تعذّر الاتصال بالسحابة. تحقق من الإنترنت وتفعيل الدخول المجهول في Firebase" to R.string.sb40229c37085,\n        "مخصص" to R.string.sb5b126bd23e6,\n        "استبدال" to R.string.sb5ce96d4ea4d,\n        "• يمكن لأي مستخدم الإبلاغ عن أي منشور وحظر أي مستخدم من قائمة ⋮ في المنشور. " to R.string.sb8337e0229de,\n        "⚠ خطر ميلان / اهتزاز اليد" to R.string.sb8816725f498,\n        "بطاقة الذاكرة SD" to R.string.sb8b582483b2c,\n        "إعادة الضبط" to R.string.sb8bcb17d5fdc,\n        "📷  اختر صورة أو مخطط الدائرة" to R.string.sb8cc2a0ff063,\n        "مسح " to R.string.sb996fc68b58a,\n        "إعادة" to R.string.sba89cfd484c6,\n        "العنوان" to R.string.sbaffa49c77ea,\n        "علوي" to R.string.sbc3e19abf239,\n        "المتوسط" to R.string.sbccc12bf8bc8,\n        "النص يحتوي عبارات غير مسموحة بحسب شروط المجتمع" to R.string.sbd37fe581137,\n        "صنع قنبلة" to R.string.sbda2694b24f0,\n        "⚙️ الإعدادات" to R.string.sbe2d0ab889dc,\n        "جارٍ النشر…" to R.string.sbf0769d9d2ea,\n        "🚩 إبلاغ عن المنشور" to R.string.sc227c1d0e6f1,\n        "🙈 إخفاء المنشور" to R.string.sc2dbc490ccc0,\n        "شكل الهدف (للعمق)" to R.string.sc309e4b8cbd9,\n        "إرسال البلاغ" to R.string.sc58a1e961813,\n        "تعذّر تقدير العمق (الشذوذ غير مكتمل أو ضيق جداً)" to R.string.sc5eb88520618,\n        "إعدادات البحث الحي" to R.string.sc619ee36291e,\n        "خطي / أسطواني" to R.string.sc6dcc9324dfc,\n        "فحص الأذونات والبحث عن الأجهزة" to R.string.sca8d6dc81c12,\n        "جارٍ حذف الحساب…" to R.string.scb732d3850f3,\n        "الإشارة ثلاثية الأبعاد (S1 − S2)" to R.string.scbab6505da78,\n        "تأكيد حذف الحساب" to R.string.scc1ff070242f,\n        "تعذّر إظهار المنشورات" to R.string.scdad012e3c82,\n        "العمق تحت السطح" to R.string.sce111ee99b5a,\n        "الملف تالف أو غير مقروء" to R.string.sce64ed5bd5de,\n        "إدارة الجلسة" to R.string.scf550375c1ba,\n        "زر Scan في الجهاز: عند الضغط يرسل الـ ESP32 السطر SCAN فيبدأ البحث، " to R.string.sd23589de57e7,\n        "كامل المدى" to R.string.sd294de456aa7,\n        "بانتظار اكتمال أول خط مسح…" to R.string.sd2fbd1e5fc41,\n        "الأدنى / الأعلى" to R.string.sd351ec860c0b,\n        "شكل الهدف" to R.string.sd402e4cf8b82,\n        "حسناً" to R.string.sd4c6598d6ffa,\n        "حفظ النتائج" to R.string.sd61986163b2f,\n        "لا توجد أجهزة مقترنة. اقترن بالـ ESP32 من إعدادات البلوتوث في الهاتف أولاً." to R.string.sd6334daf1393,\n        "تم تحميل مسح محفوظ" to R.string.sd68023ff08e4,\n        "مسجّل" to R.string.sd6cc145a16df,\n        "استعمل مكتبة BluetoothSerial وأرسل SCAN عند ضغط زر المسح." to R.string.sd7155e9c4790,\n        "اللغة" to R.string.sd76522a03537,\n        "إيقاف الجلسة بالخطوط المكتملة" to R.string.sd79dbc5be981,\n        "اتصال بالجهاز المختار" to R.string.sd84ad8a7e6ab,\n        "من اليمين ⬅" to R.string.sd8c454bccd43,\n        "المسافة حساس ← مركز الهدف" to R.string.sd8d9f47da3bf,\n        "مجسّم 3D" to R.string.sd97144ca792c,\n        "الذروة" to R.string.sd973429d76c3,\n        "ماغنومتر" to R.string.sdb1825eda220,\n        "تم حذف منشورك" to R.string.sdcfdeffd448c,\n        "لوحة الألوان" to R.string.sde10d66e16d8,\n        "أعمدة" to R.string.sdf9e5f543878,\n        "أضف دائرتك أو اختراعك" to R.string.sdfa02e2bde6e,\n        "الإبلاغ عن المنشور" to R.string.se02ea0db55d7,\n        "متعرّج (ذهاب وإياب)" to R.string.se08d9297b8c9,\n        "الإحصاءات" to R.string.se093b7123876,\n        "هل تريد حذف حسابك نهائياً؟" to R.string.se0a06011c2ab,\n        "مقاومة 10k" to R.string.se487d3ed8ef9,\n        "المركز (x , y)" to R.string.se73a4671ff34,\n        "إلغاء" to R.string.se776b0209b50,\n        "ماجما" to R.string.se83aaf45fd09,\n        "نطاق الألوان" to R.string.se871c6acc783,\n        "خريطة حرارية 2D" to R.string.se91be69356d0,\n        "اباحي" to R.string.se93c060f86ae,\n        "من اليسار ➜" to R.string.se9f06a3b5258,\n        "متصل" to R.string.sebd4b515baa3,\n        "تنعيم الألوان (استيفاء)" to R.string.sebe163b6f839,\n        "الجراديومتر — تجميع البيانات (الحساس 1 + الحساس 2)" to R.string.sec28c04663be,\n        "ESP32 يرسل القراءات عبر Bluetooth SPP" to R.string.sec6a5ed9e74f,\n        "مقترح" to R.string.see40e01ff641,\n        "عملية الشراء معلّقة. سيُفتح الاتصال بعد تأكيد Google Play." to R.string.see481e84864c,\n        "الوصف (فكرة العمل، التوصيلات، الملاحظات)" to R.string.sef314668d225,\n        "المركز المقدَّر (Centroid)" to R.string.sef81ec96a8bb,\n        "تغيير الصورة" to R.string.sf12384b96e33,\n        "الفرق S1 − S2" to R.string.sf1aa4a6e687a,\n        "إنهاء الخط" to R.string.sf35a1d04b920,\n        "تباين كبير بين الطرق؛ اعتبر النتيجة تقريبية جداً" to R.string.sf4570ef4f183,\n        "💳 شراء فتح الاتصال عبر Google Play" to R.string.sf486d2dfc576,\n        "البلوتوث مُطفأ، سيُطلب تشغيله عند الفحص." to R.string.sf6d6a37a3332,\n        "👤 أنت" to R.string.sf8949a706a5c,\n        "فتح" to R.string.sf8a9e7d05e78,\n        "إعدادات الفحص النهائي" to R.string.sfa92f72b94b4,\n        "متوسط عام" to R.string.sfb673bb9fe72,\n        "الحساس 2" to R.string.sfe68598ad245,\n        "تم إخفاء المنشور" to R.string.sfe8a9b052575,\n        "🚩 إبلاغ عن المنشور" to R.string.community_report_post,\n        "🚫 حظر المستخدم" to R.string.community_block_user,\n        "نسخ UID" to R.string.copy_uid,\n        "إنشاء رمز حذف الحساب عبر الويب" to R.string.create_web_deletion_token,\n        "نسخ رمز الحذف" to R.string.copy_deletion_token,\n    )\n}\n', 'public/privacy-policy.html': '<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Gradiometer Privacy Policy</title><h1>Gradiometer Privacy Policy</h1><p>Effective date: 6 November 2026</p><p>Gradiometer uses Bluetooth to communicate with a user-selected nearby measurement device. It may process Bluetooth device name and address, sensor readings, user-submitted post text and photos, Firebase authentication UID, and app/device diagnostics needed to operate the service.</p><p>We do not request or use precise location as a feature. Bluetooth permissions are used for nearby-device connection, not location tracking.</p><p>Community posts and photos are stored in Firebase services configured by the app operator. Users can request account deletion in the app; deletion removes their Firebase account, profile document, posts and uploaded post images, subject to legally required retention.</p><p>Purchases are processed by Google Play. Gradiometer does not receive full payment-card details. Google Play purchase records are used to restore the one-time connection unlock.</p><p>Contact: replace-this-with-your-support-email@example.com</p></html>', 'scripts/validate_i18n.py': '#!/usr/bin/env python3\n"""Validate static StringResourceMap keys and matching Android locale resources."""\nfrom pathlib import Path\nimport re\nimport sys\nimport xml.etree.ElementTree as ET\n\nproject = Path(__file__).resolve().parents[1]\nmap_path = project / "app/src/main/java/io/mycompany/gradiometer/i18n/StringResourceMap.kt"\ntext = map_path.read_text(encoding="utf-8")\nviolations = []\nmap_ids = set()\nfor number, line in enumerate(text.splitlines(), 1):\n    if " to R.string." not in line:\n        continue\n    match = re.search(r\'^\\s*"((?:\\\\.|[^"\\\\])*)"\\s+to\\s+R\\.string\\.([A-Za-z0-9_]+)\', line)\n    if not match:\n        violations.append((number, "map entry is not a simple quoted literal"))\n        continue\n    key, resource_id = match.groups()\n    if "$" in key or "{" in key:\n        violations.append((number, f"dynamic key: {key}"))\n    map_ids.add(resource_id)\n\nlocale_files = [\n    project / "app/src/main/res/values/strings.xml",\n    project / "app/src/main/res/values-ar/strings.xml",\n]\nlocale_names = []\nfor path in locale_files:\n    root = ET.parse(path).getroot()\n    names = {element.attrib["name"] for element in root.findall("string")}\n    locale_names.append(names)\n    for element in root.findall("string"):\n        value = element.text or ""\n        if "${" in value or "\\\\$" in value:\n            violations.append((0, f"Kotlin interpolation leaked into {path.name}: {element.attrib[\'name\']}"))\n\nif locale_names[0] != locale_names[1]:\n    missing_ar = sorted(locale_names[0] - locale_names[1])\n    missing_en = sorted(locale_names[1] - locale_names[0])\n    violations.append((0, f"locale resource mismatch; missing in Arabic={missing_ar}, missing in English={missing_en}"))\nmissing_map_ids = sorted(map_ids - locale_names[0])\nif missing_map_ids:\n    violations.append((0, f"StringResourceMap references missing resources: {missing_map_ids}"))\n\nif violations:\n    print("i18n validation failed:")\n    for line, message in violations:\n        prefix = f"line {line}: " if line else "- "\n        print(f"  {prefix}{message}")\n    sys.exit(1)\nprint("i18n validation passed: map keys are static and English/Arabic resources match.")\n', 'app/src/main/res/values/themes.xml': '<?xml version="1.0" encoding="utf-8"?>\n<resources>\n    <!-- MainActivity extends AppCompatActivity, so the app theme MUST descend from Theme.AppCompat. -->\n    <style name="Theme.Gradiometer" parent="Theme.AppCompat.DayNight.NoActionBar" />\n</resources>\n'}

# ==============================================================================
# Zevorix link: زر «تحليل ذكي» يرسل بيانات المسح إلى تطبيق Zevorix AI (com.zevorix.assistant)
#   - ملف جديد ZevorixLink.kt (يبني التقرير ويرسله عبر Intent.ACTION_SEND إلى ShareReceiverActivity في Zevorix)
#   - زر في شاشة تجميع البيانات (جراديومتر وماغنومتر) يظهر عند وجود بيانات مقاسة وبعد انتهاء تسجيل الخط
#   - نصوص عربي/إنجليزي في ملفي strings.xml + <queries> في المانيفست
# كل تعديل آمن: إن لم يُعثر على النص المستهدف يُطبع تحذير ولا ينهار السكربت.
# ==============================================================================
_ZL_WARNINGS = []


def _zl_warn(msg):
    _ZL_WARNINGS.append(msg)
    print(">> [WARNING] Zevorix link: " + msg)


def _zl_patch(key, old, new, label):
    try:
        if key not in FILES:
            _zl_warn(label + ": الملف غير موجود " + key)
            return
        value = FILES[key]
        if new in value:
            return
        if value.count(old) != 1:
            _zl_warn(label + ": النص المستهدف وُجد " + str(value.count(old)) + " مرة (المطلوب مرة واحدة) في " + key)
            return
        FILES[key] = value.replace(old, new, 1)
    except Exception as _e:
        _zl_warn(label + ": " + repr(_e))


_ZL_PKG = "app/src/main/java/io/mycompany/gradiometer/"

FILES[_ZL_PKG + "ZevorixLink.kt"] = r'''package io.mycompany.gradiometer

import android.content.ActivityNotFoundException
import android.content.Context
import android.content.Intent
import android.widget.Toast
import io.mycompany.gradiometer.bluetooth.Background
import io.mycompany.gradiometer.bluetooth.FieldSource
import io.mycompany.gradiometer.bluetooth.GridConfig
import io.mycompany.gradiometer.bluetooth.analyze
import java.util.Locale

/**
 * Sends a finished scan to the Zevorix AI assistant (a separate app) so it can analyze and explain it.
 * Zevorix receives it through its share target (ShareReceiverActivity); the subject below marks it as a scan.
 */
object ZevorixLink {
    private const val ZEVORIX_PACKAGE = "com.zevorix.assistant"
    private const val ZEVORIX_RECEIVER = "com.zevorix.assistant.ShareReceiverActivity"
    private const val SUBJECT = "ZEVORIX_GRADIOMETER_SCAN"

    /** Zevorix reads at most 30,000 characters; 400 points stay well below that. */
    private const val MAX_POINTS = 400

    /** Plain-text report: grid settings, simple statistics, then x,y,values for the measured points. */
    fun buildReport(cfg: GridConfig, s1: List<FloatArray>, s2: List<FloatArray>, fixed: FieldSource?): String {
        val rows = s1.size
        val cols = if (rows > 0) s1[0].size else 0
        val useS2 = fixed == FieldSource.S2
        val primary = if (useS2) s2 else s1

        val cells = ArrayList<Pair<Int, Int>>()
        for (r in 0 until rows) for (c in 0 until cols) {
            if (primary.getOrNull(r)?.getOrNull(c)?.isFinite() == true) cells.add(r to c)
        }
        if (cells.isEmpty()) return ""

        fun f(v: Float, d: Int): String = if (v.isFinite()) String.format(Locale.US, "%." + d + "f", v) else ""
        fun xOf(c: Float): Float = c / (cols - 1).coerceAtLeast(1).toFloat() * cfg.lineLengthM
        fun yOf(r: Float): Float = r * cfg.lineSpacingM

        val step = (cells.size + MAX_POINTS - 1) / MAX_POINTS
        val sampled = cells.filterIndexed { i, _ -> i % step == 0 }

        val sb = StringBuilder()
        sb.append("Magnetic survey from the Gradiometer app\n")
        sb.append(
            if (fixed == null) "Mode: gradiometer (two sensors S1 and S2, diff = S1 - S2)\n"
            else "Mode: magnetometer (single sensor " + (if (useS2) "S2" else "S1") + ")\n"
        )
        sb.append("Values are raw device units (not calibrated to nT).\n")
        sb.append("Grid: lines=" + cfg.lines + ", points_per_line=" + cfg.pointsPerLine +
            ", line_length_m=" + f(cfg.lineLengthM, 1) + ", line_spacing_m=" + f(cfg.lineSpacingM, 1) +
            ", zigzag=" + cfg.zigzag + "\n")
        sb.append("Measured points: " + cells.size + " of " + rows * cols +
            (if (step > 1) " (every " + step + "th point shown below)" else "") + "\n")

        try {
            val a = analyze(s1, s2, fixed ?: FieldSource.Gradient, Background.None)
            if (a != null) {
                sb.append("Statistics: min=" + f(a.min, 2) + ", max=" + f(a.max, 2) + ", mean=" + f(a.mean, 2) +
                    ", std=" + f(a.std, 2) + "\n")
                sb.append("Strongest anomaly (app analysis): x_m=" + f(xOf(a.peakCol.toFloat()), 2) +
                    ", y_m=" + f(yOf(a.peakRow.toFloat()), 2) + ", value=" + f(a.peakValue, 2) + "\n")
            }
        } catch (e: Exception) {
            // The statistics are optional; the data below is enough.
        }

        sb.append(if (fixed == null) "x_m,y_m,s1,s2,diff_s1_minus_s2\n" else "x_m,y_m,value\n")
        for ((r, c) in sampled) {
            val x = f(xOf(c.toFloat()), 2)
            val y = f(yOf(r.toFloat()), 2)
            if (fixed == null) {
                val v1 = s1[r][c]
                val v2 = s2.getOrNull(r)?.getOrNull(c) ?: Float.NaN
                sb.append(x + "," + y + "," + f(v1, 1) + "," + f(v2, 1) + "," + f(v1 - v2, 1) + "\n")
            } else {
                sb.append(x + "," + y + "," + f(primary[r][c], 1) + "\n")
            }
        }
        return sb.toString()
    }

    fun sendScan(context: Context, cfg: GridConfig, s1: List<FloatArray>, s2: List<FloatArray>, fixed: FieldSource?) {
        val text = try {
            buildReport(cfg, s1, s2, fixed)
        } catch (e: Exception) {
            ""
        }
        if (text.isBlank()) {
            Toast.makeText(context, R.string.smart_analysis_no_data, Toast.LENGTH_LONG).show()
            return
        }
        val intent = Intent(Intent.ACTION_SEND).apply {
            type = "text/plain"
            setClassName(ZEVORIX_PACKAGE, ZEVORIX_RECEIVER)
            putExtra(Intent.EXTRA_SUBJECT, SUBJECT)
            putExtra(Intent.EXTRA_TEXT, text)
            addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
        }
        try {
            context.startActivity(intent)
        } catch (e: ActivityNotFoundException) {
            Toast.makeText(context, R.string.smart_analysis_not_installed, Toast.LENGTH_LONG).show()
        } catch (e: SecurityException) {
            Toast.makeText(context, R.string.smart_analysis_not_installed, Toast.LENGTH_LONG).show()
        }
    }
}
'''

# ---- الزر في شاشة تجميع البيانات ----
_zl_patch(
    _ZL_PKG + "bluetooth/GridScanScreen.kt",
    "            onReset = vm::resetSession,\n            dens = d\n        )\n",
    "            onReset = vm::resetSession,\n            dens = d\n        )\n"
    + r'''
        // ---- «تحليل ذكي»: sends the scan to the Zevorix AI assistant (a separate app) ----
        if (ui.phase != ScanPhase.Recording && ui.s1.any { row -> row.any { it.isFinite() } }) {
            val smartContext = androidx.compose.ui.platform.LocalContext.current
            FilledTonalButton(
                onClick = {
                    io.mycompany.gradiometer.ZevorixLink.sendScan(smartContext, ui.config, ui.s1, ui.s2, fixedSource)
                },
                modifier = Modifier.fillMaxWidth().height(d.btnH),
                contentPadding = CompactButtonPadding
            ) { Text(stringResource(R.string.smart_analysis), fontSize = d.font, maxLines = 1) }
        }
''',
    "الزر في GridScanScreen")

# ---- النصوص (يجب أن تتطابق أسماؤها في اللغتين: validate_i18n) ----
_zl_patch(
    "app/src/main/res/values/strings.xml",
    "</resources>",
    '    <string name="smart_analysis">🤖 Smart analysis</string>\n'
    '    <string name="smart_analysis_not_installed">Zevorix AI is not installed on this phone.</string>\n'
    '    <string name="smart_analysis_no_data">No measured data to analyze yet.</string>\n</resources>',
    "strings.xml (English)")
_zl_patch(
    "app/src/main/res/values-ar/strings.xml",
    "</resources>",
    '    <string name="smart_analysis">🤖 تحليل ذكي</string>\n'
    '    <string name="smart_analysis_not_installed">تطبيق Zevorix AI غير مثبت على هذا الهاتف.</string>\n'
    '    <string name="smart_analysis_no_data">لا توجد بيانات مقاسة للتحليل بعد.</string>\n</resources>',
    "strings.xml (Arabic)")

# ---- المانيفست: السماح برؤية تطبيق Zevorix ----
_zl_patch(
    "app/src/main/AndroidManifest.xml",
    '    <uses-feature android:name="android.hardware.bluetooth" android:required="false" />\n',
    '    <uses-feature android:name="android.hardware.bluetooth" android:required="false" />\n\n'
    '    <queries>\n        <package android:name="com.zevorix.assistant" />\n    </queries>\n',
    "AndroidManifest queries")

_zl_checks = (
    (_ZL_PKG + "bluetooth/GridScanScreen.kt", "ZevorixLink.sendScan("),
    ("app/src/main/res/values/strings.xml", "smart_analysis_no_data"),
    ("app/src/main/res/values-ar/strings.xml", "smart_analysis_no_data"),
    ("app/src/main/AndroidManifest.xml", "com.zevorix.assistant"),
)
for _k, _t in _zl_checks:
    if _k not in FILES or _t not in FILES[_k]:
        _zl_warn("لم يُطبَّق: " + _k)
print(">> ZEVORIX LINK: 'تحليل ذكي' button added." if not _ZL_WARNINGS else ">> ZEVORIX LINK: اكتمل مع تحذيرات؛ راجعها.")



# ==============================================================================
# إضافة: التحكم عن بُعد في تفعيل الدفع (Firebase Remote Config) لتطبيق Gradiometer
# ============================================================================== 

# 1. إضافة مكتبة Firebase Remote Config
_zl_patch(
    "app/build.gradle.kts",
    '    implementation("com.google.firebase:firebase-functions")\n',
    '    implementation("com.google.firebase:firebase-functions")\n'
    '    // Remote Config للتحكم في تفعيل الدفع عن بُعد\n'
    '    implementation("com.google.firebase:firebase-config-ktx:22.1.2")\n',
    "إضافة مكتبة Remote Config"
)

# 2. إنشاء ملف إدارة الإعدادات عن بُعد
FILES[_ZL_PKG + "billing/RemoteConfigManager.kt"] = r'''package io.mycompany.gradiometer.billing

import android.util.Log
import com.google.firebase.remoteconfig.FirebaseRemoteConfig
import com.google.firebase.remoteconfig.remoteConfigSettings
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow

object RemoteConfigManager {
    private val remoteConfig = FirebaseRemoteConfig.getInstance()

    private val _isPaymentEnabled = MutableStateFlow(true) // القيمة الافتراضية مدفوع
    val isPaymentEnabled: StateFlow<Boolean> = _isPaymentEnabled.asStateFlow()

    fun init() {
        try {
            val configSettings = remoteConfigSettings {
                minimumFetchIntervalInSeconds = 10
            }
            remoteConfig.setConfigSettingsAsync(configSettings)

            remoteConfig.setDefaultsAsync(mapOf(
                "is_payment_enabled" to true
            ))

            fetchConfig()
        } catch (e: Exception) {
            Log.e("RemoteConfig", "Failed to init", e)
        }
    }

    private fun fetchConfig() {
        remoteConfig.fetchAndActivate().addOnCompleteListener { task ->
            if (task.isSuccessful) {
                val enabled = remoteConfig.getBoolean("is_payment_enabled")
                _isPaymentEnabled.value = enabled
                Log.i("RemoteConfig", "Payment enabled = $enabled")
            }
        }
    }
}
'''

# 3. تفعيل الإعدادات في MainActivity
_zl_patch(
    "app/src/main/java/io/mycompany/gradiometer/MainActivity.kt",
    "        AppTheme.init(applicationContext)\n",
    "        AppTheme.init(applicationContext)\n"
    "        // التحكم عن بُعد في تفعيل الدفع\n"
    "        io.mycompany.gradiometer.billing.RemoteConfigManager.init()\n",
    "تفعيل RemoteConfig في MainActivity"
)

# 4. PurchaseStore يبقى بسيطاً (isUnlocked = prefs فقط) بلا أي اعتماد على RemoteConfigManager.
#    تفاعل حالة الدفع يتم داخل BluetoothControlViewModel عبر StateFlow (الخطوتان 5 و 6).

# 5. استيراد RemoteConfigManager في BluetoothControlViewModel
_zl_patch(
    _ZL_PKG + "bluetooth/BluetoothControlViewModel.kt",
    "import io.mycompany.gradiometer.billing.PurchaseStore\n",
    "import io.mycompany.gradiometer.billing.PurchaseStore\n"
    "import io.mycompany.gradiometer.billing.RemoteConfigManager\n",
    "استيراد RemoteConfigManager في ViewModel"
)

# 6. مراقبة isPaymentEnabled لحظياً وتحديث حالة الواجهة
_zl_patch(
    _ZL_PKG + "bluetooth/BluetoothControlViewModel.kt",
    "        viewModelScope.launch { bt.readings.collect(::onReading) }\n",
    "        viewModelScope.launch { bt.readings.collect(::onReading) }\n"
    "        viewModelScope.launch {\n"
    "            RemoteConfigManager.isPaymentEnabled.collect { paymentEnabled ->\n"
    "                val isUnlocked = !paymentEnabled || store.isUnlocked\n"
    "                _ui.update { it.copy(unlocked = isUnlocked) }\n"
    "            }\n"
    "        }\n",
    "مراقبة Remote Config في ViewModel"
)

print(">> Remote Config added to Gradiometer (Payment can be toggled from Firebase).")



# ==============================================================================
# Bluetooth multi-mode: Classic SPP + BLE GATT + dual-mode selection
# ==============================================================================

# Android 12+: BLE scan permission; Android 6-11: location permission is required
# by the platform for BLE discovery (the app does not use it for location tracking).
_mf_key = "app/src/main/AndroidManifest.xml"
_mf = FILES.get(_mf_key, "")
if 'android.permission.BLUETOOTH_SCAN' not in _mf:
    _mf = _mf.replace(
        '    <uses-permission android:name="android.permission.BLUETOOTH_CONNECT" />',
        '    <uses-permission android:name="android.permission.BLUETOOTH_CONNECT" />\n'
        '    <uses-permission android:name="android.permission.BLUETOOTH_SCAN" android:usesPermissionFlags="neverForLocation" />\n'
        '    <uses-permission android:name="android.permission.ACCESS_FINE_LOCATION" android:maxSdkVersion="30" />'
    )
    _mf = _mf.replace(
        '    <uses-feature android:name="android.hardware.bluetooth" android:required="false" />',
        '    <uses-feature android:name="android.hardware.bluetooth" android:required="false" />\n'
        '    <uses-feature android:name="android.hardware.bluetooth_le" android:required="false" />'
    )
    FILES[_mf_key] = _mf
    FILES[_mf_key] = _mf

# Keep the privacy disclosure accurate for legacy Android BLE scan permission.
for _privacy_key in ("privacy-policy.html", "public/privacy-policy.html"):
    if _privacy_key in FILES:
        FILES[_privacy_key] = FILES[_privacy_key].replace(
            "We do not request or use precise location as a feature. Bluetooth permissions are used for nearby-device connection, not location tracking.",
            "We do not collect or use location data. On Android 6–11, Android may require location permission for BLE discovery; this permission is used only to find nearby Bluetooth devices and is not used for location tracking."
        )

# BLE GATT transport. The UUIDs are supplied by the user because BLE peripherals
# do not share one universal serial service/characteristic UUID.
FILES[_ZL_PKG + "bluetooth/BleGattTransport.kt"] = r'''package io.mycompany.gradiometer.bluetooth

import android.annotation.SuppressLint
import android.bluetooth.BluetoothAdapter
import android.bluetooth.BluetoothDevice
import android.bluetooth.BluetoothGatt
import android.bluetooth.BluetoothGattCallback
import android.bluetooth.BluetoothGattCharacteristic
import android.bluetooth.BluetoothGattDescriptor
import android.bluetooth.BluetoothProfile
import android.bluetooth.le.ScanCallback
import android.bluetooth.le.ScanResult
import android.content.Context
import android.os.Build
import android.os.ParcelUuid
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.suspendCancellableCoroutine
import kotlinx.coroutines.withContext
import java.util.UUID
import kotlin.coroutines.resume

/** BLE GATT transport with configurable service/characteristic UUIDs. */
@SuppressLint("MissingPermission")
class BleGattTransport(
    private val context: Context,
    private val onLine: (String) -> Unit
) {
    private val adapter: BluetoothAdapter? =
        (context.getSystemService(Context.BLUETOOTH_SERVICE) as? android.bluetooth.BluetoothManager)?.adapter
    private var gatt: BluetoothGatt? = null
    private var characteristic: BluetoothGattCharacteristic? = null
    private var scanCallback: ScanCallback? = null
    private val pending = StringBuilder()

    fun startScan(onDevice: (BluetoothDevice) -> Unit) {
        stopScan()
        val scanner = adapter?.bluetoothLeScanner ?: return
        val callback = object : ScanCallback() {
            override fun onScanResult(callbackType: Int, result: ScanResult) {
                onDevice(result.device)
            }
            override fun onBatchScanResults(results: MutableList<ScanResult>) {
                results.forEach { onDevice(it.device) }
            }
        }
        scanCallback = callback
        scanner.startScan(callback)
    }

    fun stopScan() {
        val callback = scanCallback ?: return
        try { adapter?.bluetoothLeScanner?.stopScan(callback) } catch (_: Exception) {}
        scanCallback = null
    }

    suspend fun connect(
        address: String,
        serviceUuidText: String,
        readCharacteristicUuidText: String,
        writeCharacteristicUuidText: String
    ): Result<Unit> = withContext(Dispatchers.Main) {
        val serviceUuid = runCatching { UUID.fromString(serviceUuidText.trim()) }.getOrElse {
            return@withContext Result.failure(IllegalArgumentException("Service UUID غير صالح"))
        }
        val readCharacteristicUuid = runCatching { UUID.fromString(readCharacteristicUuidText.trim()) }.getOrElse {
            return@withContext Result.failure(IllegalArgumentException("Read Characteristic UUID غير صالح"))
        }
        val writeCharacteristicUuid = runCatching { UUID.fromString(writeCharacteristicUuidText.trim()) }.getOrElse {
            return@withContext Result.failure(IllegalArgumentException("Write Characteristic UUID غير صالح"))
        }
        val device = runCatching { adapter?.getRemoteDevice(address) }.getOrNull()
            ?: return@withContext Result.failure(IllegalArgumentException("عنوان Bluetooth غير صالح"))
        close()
        suspendCancellableCoroutine { continuation ->
            val callback = object : BluetoothGattCallback() {
                override fun onConnectionStateChange(g: BluetoothGatt, status: Int, newState: Int) {
                    if (status != BluetoothGatt.GATT_SUCCESS) {
                        if (continuation.isActive) continuation.resume(Result.failure(IllegalStateException("BLE connection status=$status")))
                        g.close(); return
                    }
                    if (newState == BluetoothProfile.STATE_CONNECTED) {
                        g.discoverServices()
                    } else if (newState == BluetoothProfile.STATE_DISCONNECTED) {
                        if (continuation.isActive) continuation.resume(Result.failure(IllegalStateException("BLE disconnected")))
                    }
                }

                override fun onServicesDiscovered(g: BluetoothGatt, status: Int) {
                    if (status != BluetoothGatt.GATT_SUCCESS) {
                        if (continuation.isActive) continuation.resume(Result.failure(IllegalStateException("تعذر قراءة خدمات BLE")))
                        return
                    }
                    val service = g.getService(serviceUuid)
                    val readCh = service?.getCharacteristic(readCharacteristicUuid)
                    val writeCh = service?.getCharacteristic(writeCharacteristicUuid)
                    if (readCh == null || writeCh == null) {
                        if (continuation.isActive) continuation.resume(Result.failure(IllegalArgumentException("لم يتم العثور على Service أو Read/Write Characteristic UUID")))
                        return
                    }
                    characteristic = writeCh
                    val canNotify = (readCh.properties and (BluetoothGattCharacteristic.PROPERTY_NOTIFY or BluetoothGattCharacteristic.PROPERTY_INDICATE)) != 0
                    if ((readCh.properties and BluetoothGattCharacteristic.PROPERTY_READ) != 0) {
                        g.readCharacteristic(readCh)
                    }
                    if (canNotify) {
                        g.setCharacteristicNotification(readCh, true)
                        val descriptor = readCh.getDescriptor(UUID.fromString("00002902-0000-1000-8000-00805F9B34FB"))
                        if (descriptor != null) {
                            descriptor.value = if ((readCh.properties and BluetoothGattCharacteristic.PROPERTY_INDICATE) != 0)
                                BluetoothGattDescriptor.ENABLE_INDICATION_VALUE else BluetoothGattDescriptor.ENABLE_NOTIFICATION_VALUE
                            g.writeDescriptor(descriptor)
                        }
                    }
                    if (continuation.isActive) continuation.resume(Result.success(Unit))
                }

                @Deprecated("Deprecated by Android")
                override fun onCharacteristicRead(g: BluetoothGatt, ch: BluetoothGattCharacteristic, status: Int) {
                    if (status == BluetoothGatt.GATT_SUCCESS) ch.value?.let { consume(it) }
                }

                override fun onCharacteristicRead(g: BluetoothGatt, ch: BluetoothGattCharacteristic, value: ByteArray, status: Int) {
                    if (status == BluetoothGatt.GATT_SUCCESS) consume(value)
                }

                @Deprecated("Deprecated by Android")
                override fun onCharacteristicChanged(g: BluetoothGatt, ch: BluetoothGattCharacteristic) {
                    ch.value?.let { consume(it) }
                }

                override fun onCharacteristicChanged(g: BluetoothGatt, ch: BluetoothGattCharacteristic, value: ByteArray) {
                    consume(value)
                }
            }
            try {
                gatt = if (Build.VERSION.SDK_INT >= 23)
                    device.connectGatt(context, false, callback, BluetoothDevice.TRANSPORT_LE)
                else device.connectGatt(context, false, callback)
                continuation.invokeOnCancellation { close() }
            } catch (e: Exception) {
                if (continuation.isActive) continuation.resume(Result.failure(e))
            }
        }
    }

    @Synchronized private fun consume(bytes: ByteArray) {
        bytes.toString(Charsets.UTF_8).forEach { c ->
            if (c == '\n') {
                val line = pending.toString().trim()
                pending.clear()
                if (line.isNotEmpty()) onLine(line)
            } else if (c != '\r' && pending.length < 4096) pending.append(c)
        }
    }

    @Suppress("DEPRECATION")
    fun send(text: String): Boolean {
        val g = gatt ?: return false
        val ch = characteristic ?: return false
        val bytes = text.toByteArray(Charsets.UTF_8)
        val canWrite = (ch.properties and (BluetoothGattCharacteristic.PROPERTY_WRITE or BluetoothGattCharacteristic.PROPERTY_WRITE_NO_RESPONSE)) != 0
        if (!canWrite) return false
        return try {
            ch.writeType = if ((ch.properties and BluetoothGattCharacteristic.PROPERTY_WRITE) != 0)
                BluetoothGattCharacteristic.WRITE_TYPE_DEFAULT else BluetoothGattCharacteristic.WRITE_TYPE_NO_RESPONSE
            ch.value = bytes
            g.writeCharacteristic(ch)
        } catch (_: Exception) { false }
    }

    fun close() {
        stopScan()
        try { gatt?.disconnect() } catch (_: Exception) {}
        try { gatt?.close() } catch (_: Exception) {}
        gatt = null
        characteristic = null
        synchronized(this) { pending.clear() }
    }
}
'''

# Extend BluetoothService while retaining its existing Classic SPP path.
_bs_key = _ZL_PKG + "bluetooth/BluetoothService.kt"
_bs = FILES[_bs_key]
_bs = bs_old = _bs
if 'private var bleTransport: BleGattTransport?' not in _bs:
    _bs = _bs.replace('    private var output: OutputStream? = null\n',
                      '    private var output: OutputStream? = null\n    private var bleTransport: BleGattTransport? = null\n')
    _bs = _bs.replace('    val isBluetoothOn: Boolean get() = adapter?.isEnabled == true\n',
'''    val isBluetoothOn: Boolean get() = adapter?.isEnabled == true

    fun hasScanPermission(): Boolean = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) {
        ContextCompat.checkSelfPermission(appContext, Manifest.permission.BLUETOOTH_SCAN) == PackageManager.PERMISSION_GRANTED
    } else if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.M) {
        ContextCompat.checkSelfPermission(appContext, Manifest.permission.ACCESS_FINE_LOCATION) == PackageManager.PERMISSION_GRANTED
    } else true

    @SuppressLint("MissingPermission")
    fun scanBle(onDevice: (BluetoothDevice) -> Unit) {
        if (!hasPermission() || !hasScanPermission() || !isBluetoothOn) return
        if (bleTransport == null) bleTransport = BleGattTransport(appContext) { line -> emitIncomingLine(line) }
        bleTransport?.startScan(onDevice)
        bleScanJob?.cancel()
        bleScanJob = scope.launch {
            kotlinx.coroutines.delay(12_000)
            bleTransport?.stopScan()
        }
    }

    fun stopBleScan() {
        bleScanJob?.cancel()
        bleScanJob = null
        bleTransport?.stopScan()
    }

    suspend fun connectBle(address: String, serviceUuid: String, readCharacteristicUuid: String, writeCharacteristicUuid: String): Result<Unit> {
        if (!hasPermission() || !hasScanPermission()) {
            val error = SecurityException("Bluetooth permissions are missing")
            _state.value = BtState.Error("أذونات Bluetooth غير مكتملة")
            return Result.failure(error)
        }
        disconnect()
        _state.value = BtState.Connecting
        val transport = BleGattTransport(appContext) { line -> emitIncomingLine(line) }
        bleTransport = transport
        val result = transport.connect(address, serviceUuid, readCharacteristicUuid, writeCharacteristicUuid)
        result.onSuccess { _state.value = BtState.Connected("BLE: $address") }
            .onFailure { transport.close(); bleTransport = null; _state.value = BtState.Error(it.message ?: "فشل اتصال BLE") }
        return result
    }

    private fun emitIncomingLine(line: String) {
        val event = parseEvent(line)
        if (event != null) { _events.tryEmit(event); return }
        val values = parseLine(line) ?: return
        _readings.tryEmit(GradiometerReading(System.currentTimeMillis(), values))
    }
''')
    _bs = _bs.replace('''        try {
            output?.apply { write(command.toByteArray()); flush() }
                ?: return@withContext Result.failure(IOException("غير متصل"))
            Result.success(Unit)
''','''        try {
            if (bleTransport != null) {
                if (bleTransport?.send(command) == true) Result.success(Unit)
                else Result.failure(IOException("تعذرت الكتابة إلى BLE characteristic"))
            } else {
                output?.apply { write(command.toByteArray()); flush() }
                    ?: return@withContext Result.failure(IOException("غير متصل"))
                Result.success(Unit)
            }
''')
    _bs = _bs.replace('''        closeQuietly()
        if (_state.value !is BtState.Error) _state.value = BtState.Disconnected
''','''        closeQuietly()
        bleTransport?.close()
        bleTransport = null
        if (_state.value !is BtState.Error) _state.value = BtState.Disconnected
''')
    FILES[_bs_key] = _bs

# Add mode + custom GATT UUID controls to the existing connection ViewModel.
_vm_key = _ZL_PKG + "bluetooth/BluetoothControlViewModel.kt"
_vm = FILES[_vm_key]
if 'val connectionMode: String' not in _vm:
    _vm = _vm.replace('''    val selectedAddress: String? = null,
    val connection: BtState = BtState.Disconnected,
''','''    val selectedAddress: String? = null,
    val connectionMode: String = "CLASSIC",
    val serviceUuid: String = "0000FFE0-0000-1000-8000-00805F9B34FB",
    val readCharacteristicUuid: String = "0000FFE1-0000-1000-8000-00805F9B34FB",
    val writeCharacteristicUuid: String = "0000FFE1-0000-1000-8000-00805F9B34FB",
    val scanPermission: Boolean = false,
    val connection: BtState = BtState.Disconnected,
''')
    _vm = _vm.replace('''        _ui.update { it.copy(hasPermission = bt.hasPermission(), bluetoothOn = bt.isBluetoothOn) }
''','''        _ui.update { it.copy(hasPermission = bt.hasPermission(), scanPermission = bt.hasScanPermission(), bluetoothOn = bt.isBluetoothOn) }
''')
    _vm = _vm.replace('''        _ui.update { s ->
            val keep = s.selectedAddress?.takeIf { sel -> list.any { it.address == sel } }
            s.copy(
                scanned = true,
                devices = list,
                selectedAddress = keep ?: list.firstOrNull { it.isLikelyTarget }?.address
            )
        }
''','''        _ui.update { s ->
            val keep = s.selectedAddress?.takeIf { sel -> list.any { it.address == sel } }
            s.copy(scanned = true, devices = (list + s.devices).distinctBy { it.address },
                selectedAddress = keep ?: list.firstOrNull { it.isLikelyTarget }?.address ?: s.selectedAddress)
        }
        bt.scanBle { device ->
            val item = PairedDevice(device.name ?: "BLE device", device.address)
            _ui.update { state -> state.copy(scanned = true,
                devices = (state.devices.filterNot { it.address == item.address } + item),
                selectedAddress = state.selectedAddress ?: item.address) }
        }
''')
    _vm = _vm.replace('''    fun selectDevice(address: String) {
        _ui.update { it.copy(selectedAddress = address) }
    }
''','''    fun selectDevice(address: String) { _ui.update { it.copy(selectedAddress = address) } }
    fun setConnectionMode(mode: String) { _ui.update { it.copy(connectionMode = mode) } }
    fun setServiceUuid(value: String) { _ui.update { it.copy(serviceUuid = value) } }
    fun setReadCharacteristicUuid(value: String) { _ui.update { it.copy(readCharacteristicUuid = value) } }
    fun setWriteCharacteristicUuid(value: String) { _ui.update { it.copy(writeCharacteristicUuid = value) } }
''')
    _vm = _vm.replace('''        val device = bt.getPairedDevices().firstOrNull { it.address == address } ?: return

        resetStats()
        viewModelScope.launch { bt.connect(device) } // الحالة تصل عبر bt.state
''','''        val device = bt.getPairedDevices().firstOrNull { it.address == address }
        resetStats()
        viewModelScope.launch {
            when (s.connectionMode) {
                "BLE" -> bt.connectBle(address, s.serviceUuid, s.readCharacteristicUuid, s.writeCharacteristicUuid)
                "AUTO" -> {
                    val ble = bt.connectBle(address, s.serviceUuid, s.readCharacteristicUuid, s.writeCharacteristicUuid)
                    if (ble.isFailure && device != null) bt.connect(device)
                }
                else -> if (device != null) bt.connect(device)
            }
        } // الحالة تصل عبر bt.state
''')
    FILES[_vm_key] = _vm

# Expose Classic / BLE choice and UUID inputs in the existing Compose panel.
_sc_key = _ZL_PKG + "bluetooth/BluetoothControlScreen.kt"
_sc = FILES[_sc_key]
if 'OutlinedTextField' not in _sc:
    _sc = _sc.replace('import androidx.compose.material3.OutlinedButton\n',
                      'import androidx.compose.material3.OutlinedButton\nimport androidx.compose.material3.OutlinedTextField\n')
    _sc = _sc.replace('''        onDisconnect = vm::disconnect
    )
''','''        onDisconnect = vm::disconnect,
        onMode = vm::setConnectionMode,
        onServiceUuid = vm::setServiceUuid,
        onReadCharacteristicUuid = vm::setReadCharacteristicUuid,
        onWriteCharacteristicUuid = vm::setWriteCharacteristicUuid
    )
''')
    _sc = _sc.replace('''    onConnect: () -> Unit,
    onDisconnect: () -> Unit
) {
''','''    onConnect: () -> Unit,
    onDisconnect: () -> Unit,
    onMode: (String) -> Unit,
    onServiceUuid: (String) -> Unit,
    onReadCharacteristicUuid: (String) -> Unit,
    onWriteCharacteristicUuid: (String) -> Unit
) {
''')
    _sc = _sc.replace('''            Text("الأجهزة المقترنة", style = MaterialTheme.typography.titleMedium)

            Button(onClick = onScan, enabled = !connecting && !connected, modifier = Modifier.fillMaxWidth()) {
''','''            Text("أجهزة Bluetooth", style = MaterialTheme.typography.titleMedium)
            Column(verticalArrangement = Arrangement.spacedBy(2.dp)) {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    RadioButton(selected = ui.connectionMode == "CLASSIC", onClick = { onMode("CLASSIC") }, enabled = !connected && !connecting)
                    Text("Bluetooth Classic (SPP)")
                }
                Row(verticalAlignment = Alignment.CenterVertically) {
                    RadioButton(selected = ui.connectionMode == "BLE", onClick = { onMode("BLE") }, enabled = !connected && !connecting)
                    Text("Bluetooth Low Energy (BLE GATT)")
                }
                Row(verticalAlignment = Alignment.CenterVertically) {
                    RadioButton(selected = ui.connectionMode == "AUTO", onClick = { onMode("AUTO") }, enabled = !connected && !connecting)
                    Text("تلقائي: BLE ثم Classic")
                }
            }
            if (ui.connectionMode == "BLE") {
                OutlinedTextField(value = ui.serviceUuid, onValueChange = onServiceUuid,
                    label = { Text("Service UUID") }, modifier = Modifier.fillMaxWidth(), singleLine = true)
                OutlinedTextField(value = ui.readCharacteristicUuid, onValueChange = onReadCharacteristicUuid,
                    label = { Text("Read / Notify Characteristic UUID") }, modifier = Modifier.fillMaxWidth(), singleLine = true)
                OutlinedTextField(value = ui.writeCharacteristicUuid, onValueChange = onWriteCharacteristicUuid,
                    label = { Text("Write Characteristic UUID") }, modifier = Modifier.fillMaxWidth(), singleLine = true)
                Hint("أدخل UUID للخدمة وخصائص القراءة/الإشعار والكتابة كما يحددها مصنع جهاز BLE.")
            }

            Button(onClick = onScan, enabled = !connecting && !connected, modifier = Modifier.fillMaxWidth()) {
''')
    _sc = _sc.replace('''                Hint("لا توجد أجهزة مقترنة. اقترن بالـ ESP32 من إعدادات البلوتوث في الهاتف أولاً.")
''','''                Hint("لم يتم العثور على أجهزة. أجهزة Classic يجب إقرانها أولاً؛ أما BLE فتظهر عند بدء المسح.")
''')
    FILES[_sc_key] = _sc

# Request BLE scan permission in addition to connect permission on Android 12+.
_sc = FILES[_sc_key]
_sc = _sc.replace('''    val permissionLauncher = rememberLauncherForActivityResult(
        ActivityResultContracts.RequestPermission()
    ) { granted ->
        vm.refreshStatus()
        if (granted) proceed()
    }
''', '')
_sc = _sc.replace('''    fun onScanClick() {
        vm.refreshStatus()
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S && !vm.ui.value.hasPermission) {
            permissionLauncher.launch(Manifest.permission.BLUETOOTH_CONNECT)
        } else {
            proceed()
        }
    }
''','''    val scanPermissionLauncher = rememberLauncherForActivityResult(
        ActivityResultContracts.RequestPermission()
    ) { granted ->
        vm.refreshStatus()
        if (granted) proceed()
    }

    val permissionLauncher = rememberLauncherForActivityResult(
        ActivityResultContracts.RequestPermission()
    ) { granted ->
        vm.refreshStatus()
        if (granted) {
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S && !vm.ui.value.scanPermission)
                scanPermissionLauncher.launch(Manifest.permission.BLUETOOTH_SCAN)
            else if (Build.VERSION.SDK_INT in Build.VERSION_CODES.M..Build.VERSION_CODES.R && !vm.ui.value.scanPermission)
                scanPermissionLauncher.launch(Manifest.permission.ACCESS_FINE_LOCATION)
            else proceed()
        }
    }

    fun onScanClick() {
        vm.refreshStatus()
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S && !vm.ui.value.hasPermission) {
            permissionLauncher.launch(Manifest.permission.BLUETOOTH_CONNECT)
        } else if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S && !vm.ui.value.scanPermission) {
            scanPermissionLauncher.launch(Manifest.permission.BLUETOOTH_SCAN)
        } else if (Build.VERSION.SDK_INT in Build.VERSION_CODES.M..Build.VERSION_CODES.R && !vm.ui.value.scanPermission) {
            scanPermissionLauncher.launch(Manifest.permission.ACCESS_FINE_LOCATION)
        } else {
            proceed()
        }
    }
''')
FILES[_sc_key] = _sc

print(">> Bluetooth multi-mode added: Classic SPP + BLE GATT + custom UUIDs + BLE discovery.")


# إصلاح خطأ المتغير المفقود bleScanJob
_zl_patch(
    "app/src/main/java/io/mycompany/gradiometer/bluetooth/BluetoothService.kt",
    "class BluetoothService(context: Context) {\n",
    "class BluetoothService(context: Context) {\n    private var bleScanJob: kotlinx.coroutines.Job? = null\n",
    "إضافة تعريف bleScanJob المفقود"
)


ICON_SIZES = {"mdpi":48,"hdpi":72,"xhdpi":96,"xxhdpi":144,"xxxhdpi":192}
LAUNCHER_NAMES = ("ic_launcher", "ic_launcher_round")

def main():
    root = Path(sys.argv[1] if len(sys.argv) > 1 else "Gradiometer")
    for rel, content in FILES.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8", newline="\n")
        print("created:", path)

    # Keep Firebase Hosting copies identical to the root templates on every generation.
    public = root / "public"
    public.mkdir(parents=True, exist_ok=True)
    for name in ("account-deletion.html", "privacy-policy.html"):
        source = root / name
        if source.exists():
            (public / name).write_text(source.read_text(encoding="utf-8"), encoding="utf-8", newline="\n")

    # Validate static-only localization keys during generation.
    validator = root / "scripts" / "validate_i18n.py"
    if validator.exists():
        subprocess.run([sys.executable, str(validator)], check=True)

    try:
        from PIL import Image, ImageDraw
        im = Image.new("RGB", (512, 512), (15, 28, 48))
        draw = ImageDraw.Draw(im)
        draw.rounded_rectangle((55,55,457,457), radius=90, outline=(60,210,190), width=18)
        draw.line((125,340,205,170,280,300,375,125), fill=(245,190,75), width=25)
        for density, px in ICON_SIZES.items():
            folder = root / "app" / "src" / "main" / "res" / ("mipmap-" + density)
            folder.mkdir(parents=True, exist_ok=True)
            resized = im.resize((px,px), Image.Resampling.LANCZOS)
            for name in LAUNCHER_NAMES:
                resized.save(folder / (name + ".png"))
    except ImportError:
        print("ERROR: Pillow required to generate temporary launcher icon. Run pip install Pillow.")
        sys.exit(1)

    print("\nProject generated. Add Gradiometer google-services.json and release signing secrets before release build.")

# ==============================================================================
# FIX: LanguageScreen.kt يستخدم R.string.account_uid دون استيراد R
#      => "Unresolved reference 'R'". الإصلاح آمن ويمكن تشغيله أكثر من مرة (لا يكرر الاستيراد).
# ==============================================================================
def _fix_language_screen_r_import():
    key = "app/src/main/java/io/mycompany/gradiometer/i18n/LanguageScreen.kt"
    imp = "import io.mycompany.gradiometer.R"
    if key not in FILES:
        print(">> [WARNING] R import fix: الملف غير موجود " + key)
        return
    text = FILES[key]
    if any(line.strip() == imp for line in text.splitlines()):
        return  # الاستيراد موجود مسبقاً: لا تكرار
    anchor = "import androidx.compose.ui.res.stringResource\n"
    if text.count(anchor) == 1:
        FILES[key] = text.replace(anchor, anchor + imp + "\n", 1)
        return
    # احتياطي: إن لم يوجد السطر المرجعي نضيف الاستيراد بعد سطر package
    pkg = "package io.mycompany.gradiometer.i18n\n"
    if text.count(pkg) == 1:
        FILES[key] = text.replace(pkg, pkg + "\n" + imp + "\n", 1)
        return
    print(">> [WARNING] R import fix: لم يُعثر على موضع مناسب للاستيراد")


_fix_language_screen_r_import()

# ==============================================================================
# FIX: Remote Config payment toggle — correct defaults, dynamic PurchaseStore,
#      auto-dismiss paywall, refresh on resume.
# كل التعديلات idempotent (آمنة للتشغيل المتكرر).
# ==============================================================================

# 1) القيمة الافتراضية: false = مجاني حتى يستجيب Firebase
#    (لا يعتمد على الإنترنت ولا يفرض الدفع على أول تشغيل)
_zl_patch(
    _ZL_PKG + "billing/RemoteConfigManager.kt",
    "    private val _isPaymentEnabled = MutableStateFlow(true) // القيمة الافتراضية مدفوع\n",
    "    private val _isPaymentEnabled = MutableStateFlow(false) // افتراضي: مجاني حتى يستجيب Firebase\n",
    "RC StateFlow default → false"
)

_zl_patch(
    _ZL_PKG + "billing/RemoteConfigManager.kt",
    '                "is_payment_enabled" to true\n',
    '                "is_payment_enabled" to false\n',
    "RC setDefaultsAsync → false"
)

# 2) PurchaseStore.isUnlocked تصبح ديناميكية بالكامل: تقرأ RemoteConfig عند
#    كل وصول (نفس الحزمة، لا حاجة لأي import)
_zl_patch(
    _ZL_PKG + "billing/PurchaseStore.kt",
    "    val isUnlocked: Boolean\n        get() = prefs.getBoolean(KEY_UNLOCKED, false)\n",
    "    val isUnlocked: Boolean\n"
    "        get() = !RemoteConfigManager.isPaymentEnabled.value || prefs.getBoolean(KEY_UNLOCKED, false)\n",
    "PurchaseStore dynamic isUnlocked"
)

# 3) الـ ViewModel: يغلق الـ Paywall تلقائياً عند تحوّل المفتاح إلى false
_zl_patch(
    _ZL_PKG + "bluetooth/BluetoothControlViewModel.kt",
    '''            RemoteConfigManager.isPaymentEnabled.collect { paymentEnabled ->
                val isUnlocked = !paymentEnabled || store.isUnlocked
                _ui.update { it.copy(unlocked = isUnlocked) }
            }
''',
    '''            RemoteConfigManager.isPaymentEnabled.collect {
                _ui.update { state ->
                    val isUnlocked = store.isUnlocked
                    // إذا تحوّل المفتاح إلى false والـ Paywall مفتوح، يُغلق تلقائياً
                    val showPaywall = if (isUnlocked) false else state.showPaywall
                    state.copy(unlocked = isUnlocked, showPaywall = showPaywall)
                }
            }
''',
    "ViewModel auto-dismiss paywall"
)

# 4) إتاحة refresh يدوي (يحترم throttle الـ 10 ثوانٍ)
_zl_patch(
    _ZL_PKG + "billing/RemoteConfigManager.kt",
    "    private fun fetchConfig() {\n",
    '''    /** refresh عام — يمكن استدعاؤه من Activity.onResume دون قيود. */
    fun refresh() = fetchConfig()

    private fun fetchConfig() {
''',
    "RC public refresh()"
)

# 5) استدعاء refresh عند onResume حتى يرى المستخدم تغييرات Firebase
#    دون الحاجة لإغلاق التطبيق
_zl_patch(
    "app/src/main/java/io/mycompany/gradiometer/MainActivity.kt",
    "class MainActivity : AppCompatActivity() {\n",
    '''class MainActivity : AppCompatActivity() {
    override fun onResume() {
        super.onResume()
        io.mycompany.gradiometer.billing.RemoteConfigManager.refresh()
    }
''',
    "MainActivity onResume → refresh"
)

print(">> Remote Config payment toggle fixed: default free, dynamic isUnlocked, auto-dismiss, refresh on resume.")




# ==============================================================================
# USER GUIDE: دليل المستخدم (عربي + English) يُولَّد مع المشروع داخل docs/
# ==============================================================================
FILES["docs/USER_GUIDE.ar.md"] = '# دليل مستخدم تطبيق Gradiometer\n\nتطبيق أندرويد لقراءة بيانات حساسات المجال المغناطيسي (جراديومتر / ماغنومتر) من جهاز **ESP32** عبر البلوتوث، ورسم خرائط المسح ثنائية وثلاثية الأبعاد، وتقدير موضع الأهداف المدفونة وعمقها، ومشاركة الدوائر مع المجتمع.\n\n---\n\n## 1. نظرة عامة على الشاشات\n\nيحتوي الشريط العلوي على ستة تبويبات:\n\n| # | التبويب | الغرض |\n|---|---------|-------|\n| 1 | الجراديومتر – بحث حي | مراقبة الإشارة لحظياً وتسجيل مسح مربعاً بمربع |\n| 2 | الجراديومتر – تجميع البيانات | مسح شبكي بالخطوط، خريطة، تحليل، حفظ وتصدير |\n| 3 | الماغنومتر – تجميع البيانات | نفس المسح الشبكي بالحساس السفلي فقط |\n| 4 | فحص نهائي – جراديومتر | عرض كامل الشاشة للنتائج (2D / 3D) |\n| 5 | المجتمع – دوائر DIY | مشاركة الدوائر والمخططات |\n| 6 | اللغة | اللغة، الوضع الداكن، حذف الحساب |\n\nأسفل الشريط (في التبويبات 1–3 وكذلك 4 حين لا يكون بملء الشاشة) يظهر **شريط الاتصال** وفيه حالة الاتصال وعدد العينات في الثانية. الاتصال **مشترك** بين التبويبات، فتتصل مرة واحدة فقط.\n\n---\n\n## 2. المتطلبات\n\n- هاتف أندرويد يدعم البلوتوث.\n- جهاز **ESP32** يُرسل القراءات (انظر القسم 3).\n- اتصال بالإنترنت لميزات المجتمع وللشراء/التحقق من الشراء فقط. المسح والخرائط لا تحتاج إنترنت.\n\n### الأذونات\n- **BLUETOOTH_CONNECT** (وكذلك **BLUETOOTH_SCAN** لأجهزة BLE): للاتصال بالجهاز والبحث عنه.\n- على أندرويد 6–11 قد يطلب النظام إذن الموقع لاكتشاف أجهزة BLE فقط؛ التطبيق لا يستخدمه لتتبع موقعك.\n- الإشعارات والإنترنت: لخدمات التطبيق.\n\n---\n\n## 3. تجهيز جهاز ESP32\n\nيقرأ التطبيق **سطراً نصياً لكل عينة** ينتهي بسطر جديد، والقيم مفصولة بفاصلة:\n\n```\n1234,1198\n1234,1198,1.2,-0.8\n```\n\n- `S1,S2`: قيمة الحساس 1 والحساس 2.\n- `S1,S2,Roll,Pitch`: مع زاويتي الميل (بالدرجات) من حساس MPU6050 لمراقبة الاستقامة.\n- إن أرسل الجهاز قناة واحدة فقط فلن يتوفر الحساس 2 ولا الفرق (S1 − S2).\n- لتشغيل البحث من زر الجهاز: عند ضغط زر Scan يرسل الـ ESP32 السطر `SCAN`.\n- خيار الفولت يفترض قيماً خاماً من ADS1115 بمدى ±4.096V.\n\n---\n\n## 4. الاتصال بالجهاز\n\n1. **Bluetooth Classic:** اقترن بالـ ESP32 أولاً من إعدادات بلوتوث الهاتف.\n2. في التطبيق افتح قسم **الاتصال بالجهاز** (داخل ⚙️ الإعدادات في الشاشة الرئيسية).\n3. اختر نمط الاتصال:\n   - **Bluetooth Classic (SPP)**\n   - **Bluetooth Low Energy (BLE GATT)**: أدخل UUID الخدمة وخاصية القراءة/الإشعار وخاصية الكتابة كما يحددها مصنّع جهازك. أجهزة BLE تظهر عند بدء الفحص ولا تحتاج إقراناً مسبقاً.\n   - **تلقائي:** يجرّب BLE ثم Classic.\n4. اضغط **فحص الأذونات والبحث عن الأجهزة** وامنح الأذونات، ثم اختر الجهاز من **الأجهزة المقترنة** (الجهاز المقترح يظهر بعلامة «مقترح»).\n5. اضغط **اتصال بالجهاز المختار**. تتغير الحالة بين: غير متصل ← جارٍ الاتصال… ← متصل.\n6. لإنهاء الجلسة اضغط **قطع الاتصال**.\n\n### التفعيل (الاتصال الدائم)\nقد تظهر نافذة **«تفعيل الاتصال الدائم»** عند أول محاولة اتصال. التفعيل عملية شراء **لمرة واحدة** عبر Google Play (السعر يظهر داخل Google Play).\n- إن اشتريته سابقاً (أو بدّلت الهاتف) اضغط **استعادة المشتريات**.\n- **لاحقاً** يغلق النافذة دون شراء.\n- قد يتغير شرط التفعيل عن بُعد؛ إن كان الاتصال مجانياً فلن تظهر النافذة.\n\n---\n\n## 5. البحث الحي (التبويب 1)\n\nمخصص لإجراء مسح سريع يسجّل قيمة جديدة كل «مربع».\n\n**الإعدادات (⚙️):**\n- **أبعاد الصفحة** و**إجمالي المربعات** و**المدة التقريبية**.\n- **مربع جديد كل:** معدل التسجيل.\n- **اتجاه الخطوط:** *متعرّج (ذهاب وإياب)* أو *من اليسار دائماً*.\n- **اللوحة والنطاق اللوني.**\n- **🔊 صوت يتبع تدرج الألوان:** تتغير حدة النغمة مع لون القيمة المسجّلة (غليظة في بداية التدرج، حادة في نهايته). تعمل أثناء التسجيل فقط.\n- **مراقبة الاستقامة (MPU6050):** **🔔 تنبيه صوتي عند الميلان**.\n\n**الأزرار:** ▶ ابدأ البحث ← ⏸ إيقاف مؤقت ← ▶ متابعة ← ▶ بحث جديد، و**إعادة** لتعديل الأبعاد.\nزر **Scan** في الجهاز يعمل مثلها: ضغطة أولى تبدأ، ثانية توقف مؤقتاً، ثالثة تتابع من نفس المربع.\n\n**مؤشر الثبات:** ✅ ثبات واستقامة، أو ⚠ خطر ميلان / اهتزاز اليد. **ثبّت الجهاز قبل بدء التسجيل** وإلا قد تظهر شذوذات مغناطيسية وهمية.\n\n**القراءات الحيّة:** الحساس 1 (أزرق)، الحساس 2 (أحمر)، والفرق S1 − S2. إن لم تصل بيانات فتحقق من الاتصال.\n\n---\n\n## 6. المسح الشبكي: الجراديومتر والماغنومتر (التبويبان 2 و3)\n\n### خطوات العمل\n1. اضغط **⚙️ الإعدادات** ← **أبعاد مساحة المسح**: أدخل **عدد الخطوط** و**طول الخط** بالمتر (يظهر **إجمالي المساحة** و**إجمالي المربعات**). لا تُعدَّل الأبعاد بعد بدء الجلسة إلا بـ **إعادة الضبط**.\n2. اضغط **بدء الجلسة**.\n3. قف عند بداية الخط واضغط **بدء تسجيل خط**، ثم امشِ بثبات على الخط. اضغط **إنهاء الخط** عند نهايته.\n4. كرّر لبقية الخطوط. اتجاه السير: **من اليسار ➜** أو **من اليمين ⬅**.\n5. إن أخطأت اضغط **تجاهل الخط الحالي**. لإنهاء الجلسة قبل اكتمال كل الخطوط اضغط **إيقاف الجلسة بالخطوط المكتملة**.\n\nالماغنومتر يستخدم **الحساس السفلي فقط**.\n\n### البيانات والتحليل\n- **مصدر البيانات:** الحساس 1 / الحساس 2 / الفرق S1−S2 / الحساس السفلي (مصدر الماغنومتر).\n- **طرح الخلفية:** بدون، **متوسط عام**، أو **متوسط الخط** (يُزيل المجال الأرضي والانجراف).\n\n### الخريطة والألوان\n- **نمط العرض:** خريطة حرارية 2D أو أعمدة 3D، مع **تنعيم الألوان (استيفاء)**.\n- **لوحة الألوان:** حراري، ثنائي، ماجما.\n- **نطاق الألوان:** تلقائي (2%–98%)، كامل المدى، متماثل حول الخلفية، أو مخصص (lo…hi). **إعادة إلى التلقائي** للرجوع.\n- **حجم الخريطة مقابل الكتابة والأزرار:** مؤشر يوازن بين حجم الخريطة وحجم النص.\n\n### تفاصيل التحليل\nتعرض: **الهدف المقدَّر**، **الذروة (x , y)**، **المركز (x , y)**، **العمق المقدَّر** والمدى، والإحصاءات (الأدنى/الأعلى، المتوسط، الانحراف المعياري).\n\nلتقدير العمق اضبط:\n- **شكل الهدف:** نقطي/كروي (أُسّ N = 3 للحقل و4 للتدرّج) أو خطي/أسطواني (2 و3).\n- **ارتفاع الحساس السفلي عن الأرض**؛ يُحسب العمق تحت السطح = المسافة حساس ← مركز الهدف − ارتفاع الحساس.\n\n> **تنبيه:** العمق تقدير تقريبي (عادة ±30%)، ويفترض هدفاً معزولاً وخلفية مطروحة جيداً. من الرسائل الشائعة: «الشبكة صغيرة جداً لتقدير العمق»، «الذروة عند حافة الشبكة؛ وسّع المسح حولها»، «العمق ≤ 0: راجع ارتفاع الحساس».\n\n### الحفظ والتصدير\n- **حفظ النتائج** ← أدخل **اسم المسح** ← **حفظ**.\n- **المحفوظات / المسوحات المحفوظة:** **فتح** (يستبدل الجلسة الجارية بعد التأكيد)، **تصدير CSV**، **حذف**.\n- **🤖 تحليل ذكي:** يرسل المسح إلى تطبيق **Zevorix AI** إن كان مثبتاً على الهاتف، وإلا تظهر رسالة «غير مثبت».\n\n---\n\n## 7. الفحص النهائي (التبويب 4)\n\nشاشة كاملة لمراجعة نتائج آخر مسح جراديومتر. قبل اكتمال أول خط تظهر **معاينة تجريبية**.\n\n- **نوع العرض:** خريطة 2D أو مجسّم 3D.\n- في 3D: **نوع المجسّم** (سطح / أعمدة)، و**عزل الهدف** (نسبة مئوية)، و**زاوية الرؤية** (علوي / جانبي)، **إعادة**.\n- اسحب بإصبع للتدوير وبإصبعين للتكبير.\n- نفس خيارات **الألوان** و**التحليل** (طرح الخلفية، شكل الهدف) و**العمق المقدَّر** و**الذروة** و**المركز**.\n- **رجوع** يعيدك إلى تبويب تجميع البيانات.\n\n---\n\n## 8. المجتمع (التبويب 5)\n\nلا يحتاج بلوتوث؛ يحتاج إنترنت.\n\n- **التصفية:** الكل، ESP32، ماغنومتر، جراديومتر، أخرى. والإعجاب بالمنشورات.\n- **➕ أضف دائرتك:**\n  - العنوان (3 أحرف على الأقل)، والتصنيف، والوصف (10 أحرف على الأقل)، والمكونات (افصل بفاصلة أو سطر)، واسمك (اختياري)، وصورة الدائرة أو مخططها (**📷**).\n  - توافق على **شروط المجتمع** عند أول نشر.\n- **قائمة ⋮ على المنشور:** 🚩 إبلاغ، 🙈 إخفاء، 🚫 حظر المستخدم، 🗑 حذف منشوري (لمنشوراتك).\n- **🛡 الأمان والمحظورون:** إلغاء الحظر، وإظهار المنشورات المخفية، وقراءة الشروط.\n\n**شروط المجتمع باختصار:** يُمنع المحتوى الجنسي والكراهية والتحرش والعنف، وتعليمات صنع الأسلحة أو المتفجرات، والدوائر المصممة للإيذاء أو التجسس، والمحتوى المزعج أو المنتحل، وانتهاك الملكية الفكرية، ونشر المعلومات الشخصية. يحق للتطبيق حذف المخالف وإيقاف صاحبه. تُخفى المنشورات تلقائياً بعد ثلاثة بلاغات من مستخدمين مختلفين.\n\n---\n\n## 9. اللغة والمظهر والحساب (التبويب 6)\n\n- **لغة التطبيق:** العربية / English. يتغير كل شيء فوراً بما فيه اتجاه الواجهة (RTL/LTR).\n- **الوضع الداكن** لكل الشاشات.\n- **حذف الحساب:**\n  - **حذف حسابي** يحذف ملفك الشخصي ومنشوراتك وصورك وبيانات المصادقة، ولا يمكن التراجع.\n  - **نسخ UID**، و**إنشاء رمز حذف الحساب عبر الويب** (صالح 30 دقيقة ولمرة واحدة) لاستخدامه في صفحة حذف الحساب على الويب.\n\n---\n\n## 10. نصائح للحصول على نتائج جيدة\n\n1. أزل الأجسام المعدنية والهاتف والمفاتيح من محيط الحساس أثناء المسح.\n2. ثبّت ارتفاع الحساس واتجاهه ومشِ بسرعة منتظمة.\n3. وسّع المسح حول الشذوذ بحيث لا تكون الذروة عند حافة الشبكة.\n4. استخدم **طرح الخلفية** (متوسط الخط) لتقليل الانجراف.\n5. افحص النتيجة في **الفحص النهائي** قبل الحفظ.\n\n---\n\n## 11. استكشاف الأخطاء\n\n| المشكلة | الحل |\n|---------|------|\n| «إذن البلوتوث غير ممنوح» | امنح أذونات البلوتوث من الإعدادات ثم أعد الفحص |\n| «لا توجد أجهزة مقترنة» | اقرن الـ ESP32 من إعدادات بلوتوث الهاتف (Classic)، أو اضغط فحص (BLE) |\n| «فشل الاتصال» | تأكد من تشغيل الجهاز وقربه، وصحة UUID في BLE |\n| «لا تصل بيانات من الجهاز» | تأكد أن الجهاز يرسل `S1,S2` أو `S1,S2,Roll,Pitch` منتهية بسطر جديد |\n| «تعذّر الاتصال بالسحابة» | تحقق من الإنترنت (للمجتمع) |\n| فشل الشراء / لم يُفعَّل | استخدم **استعادة المشتريات**، وانتظر قليلاً إن كانت العملية معلّقة |\n| «تعذّر تقدير العمق» | وسّع المسح، واضبط شكل الهدف وارتفاع الحساس |\n\n---\n\n## 12. الخصوصية\n\nتُحفظ المسوحات على هاتفك. تُرسل بيانات المجتمع (المنشورات والصور) إلى Firebase فقط عند نشرك. راجع سياسة الخصوصية للتفاصيل.\n'
FILES["docs/USER_GUIDE.en.md"] = '# Gradiometer App – User Guide\n\nAn Android app that reads magnetic sensor data (gradiometer / magnetometer) from an **ESP32** over Bluetooth, draws 2D/3D survey maps, estimates the position and depth of buried targets, and lets you share circuits with a community.\n\n---\n\n## 1. Screens at a glance\n\n| # | Tab | Purpose |\n|---|-----|---------|\n| 1 | Gradiometer – Live search | Watch the signal live and record square by square |\n| 2 | Gradiometer – Data collection | Line-by-line grid survey, map, analysis, save/export |\n| 3 | Magnetometer – Data collection | Same grid survey using the lower sensor only |\n| 4 | Final inspection | Full-screen results (2D / 3D) |\n| 5 | Community – DIY circuits | Share circuits and schematics |\n| 6 | Language | Language, dark mode, account deletion |\n\nA **connection strip** (state + samples per second) is shown under the tabs. The connection is shared by all tabs, so you connect only once.\n\n---\n\n## 2. Requirements\n\n- An Android phone with Bluetooth.\n- An **ESP32** sending readings (see section 3).\n- Internet only for the Community, purchase and account features. Surveying and maps work offline.\n\n**Permissions:** BLUETOOTH_CONNECT (and BLUETOOTH_SCAN for BLE). On Android 6–11 the system may ask for location permission just to discover BLE devices; the app does not use it to track you.\n\n---\n\n## 3. Preparing the ESP32\n\nSend **one text line per sample**, comma-separated, ending with a newline:\n\n```\n1234,1198\n1234,1198,1.2,-0.8\n```\n\n- `S1,S2` – sensor 1 and sensor 2.\n- `S1,S2,Roll,Pitch` – adds tilt angles (degrees) from an MPU6050 for steadiness monitoring.\n- With a single channel, sensor 2 and the S1 − S2 difference are unavailable.\n- The device\'s Scan button should send the line `SCAN`.\n- The volts option assumes raw ADS1115 values with a ±4.096 V range.\n\n---\n\n## 4. Connecting\n\n1. **Classic:** pair the ESP32 in your phone\'s Bluetooth settings first.\n2. Open **Connection** (inside ⚙️ Settings on the main screen).\n3. Choose the mode: **Bluetooth Classic (SPP)**, **Bluetooth Low Energy (BLE GATT)** (enter the service UUID and the read/notify and write characteristic UUIDs given by your device maker; BLE devices appear when scanning and need no prior pairing), or **Auto** (BLE first, then Classic).\n4. Tap **Check permissions & search for devices**, grant permissions, pick a device from **Paired devices** (the suggested one is marked).\n5. Tap **Connect to selected device**. State goes Disconnected → Connecting… → Connected. Tap **Disconnect** to end.\n\n**Unlock (permanent connection):** a one-time purchase through Google Play may be requested on your first connection attempt (the price is shown in Google Play). Use **Restore purchases** if you already bought it. **Later** dismisses the dialog. The requirement can be switched off remotely, in which case no dialog appears.\n\n---\n\n## 5. Live search (Tab 1)\n\n**Settings (⚙️):** page dimensions, total squares and approximate duration; **new square every…** (recording rate); **line direction** (zigzag or always from the left); palette and color range; **🔊 sound that follows the color gradient** (pitch follows the recorded value\'s color; only while recording); **steadiness monitoring (MPU6050)** with **🔔 tilt alert**.\n\n**Buttons:** ▶ Start search → ⏸ Pause → ▶ Resume → ▶ New search; **Reset** to change dimensions. The device Scan button does the same: first press starts, second pauses, third resumes from the same square.\n\n**Steadiness:** ✅ steady and upright, or ⚠ tilt / hand-shake danger. **Hold the device steady before recording**, or you may record false magnetic anomalies.\n\n**Live readings:** Sensor 1 (blue), Sensor 2 (red) and the difference S1 − S2.\n\n---\n\n## 6. Grid survey (Tabs 2 and 3)\n\n1. **⚙️ Settings → Survey area:** set the **number of lines** and **line length** (m); total area and squares are shown. Dimensions can only be changed with **Reset** once a session has started.\n2. Tap **Start session**.\n3. At the start of a line tap **Start line recording**, walk steadily, then tap **End line**. Walking direction: **from left ➜** or **from right ⬅**.\n4. Mistake? **Ignore current line**. To finish early use **Stop session with completed lines**.\n\nThe magnetometer tab uses the **lower sensor only**.\n\n**Data & analysis:** *Data source* – Sensor 1 / Sensor 2 / Difference S1−S2 / Lower sensor. *Background subtraction* – None, Global mean, or Line mean.\n\n**Map & colors:** 2D heatmap or 3D columns; color smoothing (interpolation); palettes Thermal, Binary, Magma; color range Auto (2%–98%), Full range, Symmetric around background, or Custom (lo…hi); a slider balances map size vs. text and buttons.\n\n**Analysis details:** estimated target, peak (x, y), centroid (x, y), estimated depth with range, and statistics (min/max, mean, standard deviation). For depth set the **target shape** (point/spherical, N = 3 field / 4 gradient; or linear/cylindrical, N = 2 / 3) and the **lower sensor height above ground**; depth below surface = sensor-to-target distance − sensor height.\n\n> Depth is a rough estimate (typically ±30%) and assumes an isolated target and a well-subtracted background. If you see "grid too small", "peak at grid edge" or "depth ≤ 0", widen the survey or check the sensor height.\n\n**Save & export:** **Save results** → survey name → **Save**. In **Saved surveys**: **Open** (replaces the running session after confirmation), **Export CSV**, **Delete**. **🤖 Smart analysis** sends the survey to the **Zevorix AI** app if it is installed.\n\n---\n\n## 7. Final inspection (Tab 4)\n\nFull-screen review of the latest gradiometer survey (a demo preview is shown until the first line is complete). Choose **2D map** or **3D model** (surface / columns, target isolation %, top/side view, Reset). Drag to rotate, pinch to zoom. Same color and analysis options as above. **Back** returns to data collection.\n\n---\n\n## 8. Community (Tab 5)\n\nNeeds internet, not Bluetooth.\n\n- Filter: All, ESP32, Magnetometer, Gradiometer, Other. Like posts.\n- **➕ Add your circuit:** title (min 3 chars), category, description (min 10 chars), components (comma or new line), optional name, and a photo/schematic (**📷**). You accept the community terms on first post.\n- **⋮ menu:** 🚩 report, 🙈 hide, 🚫 block user, 🗑 delete my post.\n- **🛡 Safety & blocked users:** unblock, show hidden posts, read the terms.\n\n**Terms in short:** no sexual content, hate, harassment, violence, weapon/explosive instructions, circuits designed to harm or spy, spam or impersonation, IP infringement, or personal information. Violating content can be removed and its author suspended. Posts are hidden automatically after three reports from different users.\n\n---\n\n## 9. Language, theme and account (Tab 6)\n\n- **App language:** Arabic / English, applied instantly including layout direction (RTL/LTR).\n- **Dark mode** for all screens.\n- **Delete account:** removes your profile, posts, images and authentication data; it cannot be undone. You can also **copy your UID** and **create a web deletion token** (valid 30 minutes, single use) for the web deletion page.\n\n---\n\n## 10. Tips\n\n1. Keep metal objects, phones and keys away from the sensor.\n2. Keep sensor height and orientation constant; walk at an even pace.\n3. Extend the survey beyond the anomaly so the peak is not on the grid edge.\n4. Use **Line mean** background subtraction to reduce drift.\n5. Review in **Final inspection** before saving.\n\n---\n\n## 11. Troubleshooting\n\n| Problem | Fix |\n|---------|-----|\n| "Bluetooth permission not granted" | Grant Bluetooth permissions in system settings, then rescan |\n| "No paired devices" | Pair the ESP32 in phone Bluetooth settings (Classic), or scan (BLE) |\n| "Connection failed" | Check the device is on and close, and the BLE UUIDs are right |\n| "No data from device" | Make sure it sends `S1,S2` or `S1,S2,Roll,Pitch` with a newline |\n| "Cannot reach the cloud" | Check your internet (Community) |\n| Purchase not unlocking | Use **Restore purchases**; wait a few minutes if pending |\n| "Could not estimate depth" | Widen the survey; set target shape and sensor height |\n\n---\n\n## 12. Privacy\n\nSurveys are stored on your phone. Community content (posts, images) goes to Firebase only when you publish. See the privacy policy for details.\n'
_readme = FILES.get("README.md", "")
if "docs/USER_GUIDE.ar.md" not in _readme:
    FILES["README.md"] = _readme.rstrip() + (
        "\n\n## User guide\n"
        "- Arabic: `docs/USER_GUIDE.ar.md`\n"
        "- English: `docs/USER_GUIDE.en.md`\n"
    )
print(">> User guide added: docs/USER_GUIDE.ar.md and docs/USER_GUIDE.en.md")


# ==============================================================================
# Live search -> Gradiometer grid transfer (kept inside FILES before generation)
# ==============================================================================
_live_key = "app/src/main/java/io/mycompany/gradiometer/bluetooth/LiveSearchScreen.kt"
_live = FILES[_live_key]
_old_sig = """    gridVm: LiveGridViewModel = viewModel<LiveGridViewModel>(key = "livegrid")
) {"""
_new_sig = """    gridVm: LiveGridViewModel = viewModel<LiveGridViewModel>(key = "livegrid"),
    onTransferToGridScan: ((GridConfig, List<FloatArray>, List<FloatArray>) -> Unit)? = null
) {"""
if _old_sig in _live:
    _live = _live.replace(_old_sig, _new_sig, 1)
elif _new_sig not in _live:
    raise RuntimeError("LiveSearchScreen signature not found; refusing unsafe patch")

_old_effect = """    LaunchedEffect(vm) { gridVm.bind(vm.readings, vm.deviceEvents) }

    var showSettings"""
_new_effect = """    LaunchedEffect(vm) { gridVm.bind(vm.readings, vm.deviceEvents) }

    // نقل واحد فقط لكل بحث مكتمل؛ NaN تبقى كما هي لتمثيل الخلايا غير المقاسة.
    var transferred by rememberSaveable { mutableStateOf(false) }
    LaunchedEffect(g.phase) {
        if (g.phase == LivePhase.Finished && !transferred && onTransferToGridScan != null) {
            transferred = true
            val rows = g.rows
            val cols = g.cols
            val toRows = { flat: FloatArray ->
                List(rows) { r ->
                    FloatArray(cols) { c -> flat.getOrElse(r * cols + c) { Float.NaN } }
                }
            }
            val cfg = GridConfig(
                lines = rows,
                pointsPerLine = cols,
                lineLengthM = 1f,
                lineSpacingM = 1f,
                zigzag = g.zigzag
            )
            onTransferToGridScan(cfg, toRows(g.s1), toRows(g.s2))
            gridVm.reset()
        }
        if (g.phase != LivePhase.Finished) transferred = false
    }

    var showSettings"""
if _old_effect in _live:
    _live = _live.replace(_old_effect, _new_effect, 1)
elif _new_effect not in _live:
    raise RuntimeError("LiveSearchScreen insertion point not found; refusing unsafe patch")
FILES[_live_key] = _live

_main_key = "app/src/main/java/io/mycompany/gradiometer/MainActivity.kt"
_main = FILES[_main_key]
if "import android.widget.Toast\n" not in _main:
    _main = _main.replace("import android.os.Bundle\n", "import android.os.Bundle\nimport android.widget.Toast\n", 1)
if "import io.mycompany.gradiometer.bluetooth.GridScanViewModel\n" not in _main:
    _main = _main.replace(
        "import io.mycompany.gradiometer.bluetooth.GradiometerDataScreen\n",
        "import io.mycompany.gradiometer.bluetooth.GradiometerDataScreen\n"
        "import io.mycompany.gradiometer.bluetooth.GridScanViewModel\n", 1
    )
_old_tab = """                            0 -> LiveSearchScreen(modifier = Modifier.weight(1f), vm = btVm)
                            1 -> GradiometerDataScreen("""
_new_tab = """                            0 -> {
                                val gradiometerVm: GridScanViewModel =
                                    viewModel<GridScanViewModel>(key = "gradiometer")
                                LiveSearchScreen(
                                    modifier = Modifier.weight(1f),
                                    vm = btVm,
                                    onTransferToGridScan = { cfg, s1, s2 ->
                                        gradiometerVm.loadSaved(cfg, s1, s2)
                                        Toast.makeText(
                                            applicationContext,
                                            getString(R.string.live_transferred_to_gradiometer),
                                            Toast.LENGTH_SHORT
                                        ).show()
                                        tab = 1
                                    }
                                )
                            }
                            1 -> GradiometerDataScreen("""
if _old_tab in _main:
    _main = _main.replace(_old_tab, _new_tab, 1)
elif _new_tab not in _main:
    raise RuntimeError("MainActivity tab insertion point not found; refusing unsafe patch")
FILES[_main_key] = _main

for _key, _value in (
    ("app/src/main/res/values/strings.xml",
     '    <string name="live_transferred_to_gradiometer">Live search results transferred to the Gradiometer page</string>\n'
     '    <string name="live_transfer_to_gradiometer">Show results in Gradiometer page</string>\n'),
    ("app/src/main/res/values-ar/strings.xml",
     '    <string name="live_transferred_to_gradiometer">تم نقل نتائج البحث الحي إلى صفحة الجراديومتر</string>\n'
     '    <string name="live_transfer_to_gradiometer">عرض النتائج في صفحة الجراديومتر</string>\n')
):
    _xml = FILES[_key]
    if 'name="live_transferred_to_gradiometer"' not in _xml:
        _xml = _xml.replace("</resources>", _value + "</resources>", 1)
    elif 'name="live_transfer_to_gradiometer"' not in _xml:
        _xml = _xml.replace("</resources>", _value.splitlines(True)[1] + "</resources>", 1)
    FILES[_key] = _xml

_readme = FILES["README.md"]
_live_guide_line = "- When a live search finishes, results are automatically transferred to the Gradiometer data-collection tab (physical dimensions default to 1 m × 1 m; adjust in Settings before starting the live search if needed)."
if _live_guide_line not in _readme:
    if "## User guide\n" in _readme:
        _readme = _readme.replace("## User guide\n", "## User guide\n" + _live_guide_line + "\n", 1)
    else:
        _readme = _readme.rstrip() + "\n\n## User guide\n" + _live_guide_line + "\n"
FILES["README.md"] = _readme
print(">> Live search results now transfer automatically to Gradiometer data collection.")

# ==============================================================================
# Live search tilt recalibration: capture current level as the green reference
# ==============================================================================
_cal_key = "app/src/main/java/io/mycompany/gradiometer/bluetooth/LiveSearchScreen.kt"
_cal = FILES[_cal_key]
_old_tilt = '''    val roll: Double? = btUi.lastReading?.values?.getOrNull(2)?.takeIf { it.isFinite() }
    val pitch: Double? = btUi.lastReading?.values?.getOrNull(3)?.takeIf { it.isFinite() }
    // أكبر انحراف بين الزاويتين؛ null = لا توجد بيانات ميل
    val tiltDeg: Double? = if (connected && roll != null && pitch != null) maxOf(abs(roll), abs(pitch)) else null
'''
_new_tilt = '''    val rawRoll: Double? = btUi.lastReading?.values?.getOrNull(2)?.takeIf { it.isFinite() }
    val rawPitch: Double? = btUi.lastReading?.values?.getOrNull(3)?.takeIf { it.isFinite() }
    // نقطة المعايرة: الوضع الحالي للجهاز يصبح مرجع الاستقامة (الأخضر).
    var rollZero by rememberSaveable { mutableStateOf(0.0) }
    var pitchZero by rememberSaveable { mutableStateOf(0.0) }
    val roll: Double? = rawRoll?.minus(rollZero)
    val pitch: Double? = rawPitch?.minus(pitchZero)
    // أكبر انحراف عن وضع المعايرة؛ null = لا توجد بيانات ميل
    val tiltDeg: Double? = if (connected && roll != null && pitch != null) maxOf(abs(roll), abs(pitch)) else null
    val canRecalibrate = connected && rawRoll != null && rawPitch != null && g.phase != LivePhase.Running
'''
if _old_tilt in _cal:
    _cal = _cal.replace(_old_tilt, _new_tilt, 1)
elif _new_tilt not in _cal:
    raise RuntimeError("Tilt calculation insertion point not found; refusing unsafe patch")
_old_card = '''            TiltStatusCard(
                roll = roll, pitch = pitch, tiltDeg = tiltDeg,
                recording = g.phase == LivePhase.Running
            )'''
_new_card = '''            TiltStatusCard(
                roll = roll, pitch = pitch, tiltDeg = tiltDeg,
                recording = g.phase == LivePhase.Running,
                canRecalibrate = canRecalibrate,
                onRecalibrate = {
                    if (rawRoll != null && rawPitch != null && g.phase != LivePhase.Running) {
                        rollZero = rawRoll
                        pitchZero = rawPitch
                    }
                }
            )'''
if _old_card in _cal:
    _cal = _cal.replace(_old_card, _new_card, 1)
elif _new_card not in _cal:
    raise RuntimeError("TiltStatusCard call not found; refusing unsafe patch")
_old_fn = '''private fun TiltStatusCard(roll: Double?, pitch: Double?, tiltDeg: Double?, recording: Boolean) {'''
_new_fn = '''private fun TiltStatusCard(
    roll: Double?, pitch: Double?, tiltDeg: Double?, recording: Boolean,
    canRecalibrate: Boolean, onRecalibrate: () -> Unit
) {'''
if _old_fn in _cal:
    _cal = _cal.replace(_old_fn, _new_fn, 1)
elif _new_fn not in _cal:
    raise RuntimeError("TiltStatusCard signature not found; refusing unsafe patch")
_old_tail = '''            if (bad) {
                Text(
                    if (recording) "ثبّت الجهاز — القراءات الحالية قد تحمل شذوذاً مغناطيسياً وهمياً!"
                    else "ثبّت الجهاز قبل بدء التسجيل لتفادي شذوذ مغناطيسي وهمي.",
                    color = fg,
                    style = MaterialTheme.typography.bodySmall
                )
            }
'''
_new_tail = '''            if (bad) {
                Text(
                    if (recording) "ثبّت الجهاز — القراءات الحالية قد تحمل شذوذاً مغناطيسياً وهمياً!"
                    else "ثبّت الجهاز قبل بدء التسجيل لتفادي شذوذ مغناطيسي وهمي.",
                    color = fg,
                    style = MaterialTheme.typography.bodySmall
                )
            }
            OutlinedButton(onClick = onRecalibrate, enabled = canRecalibrate) {
                Text(stringResource(R.string.live_recalibrate_green))
            }
            if (!canRecalibrate && recording) {
                Text(
                    stringResource(R.string.live_recalibrate_pause_hint),
                    color = fg,
                    style = MaterialTheme.typography.bodySmall
                )
            }
'''
if _old_tail in _cal:
    _cal = _cal.replace(_old_tail, _new_tail, 1)
elif _new_tail not in _cal:
    raise RuntimeError("Tilt card button insertion point not found; refusing unsafe patch")
FILES[_cal_key] = _cal

for _key, _value in (
    ("app/src/main/res/values/strings.xml",
     '    <string name="live_recalibrate_green">Recalibrate to current level (green)</string>\n'
     '    <string name="live_recalibrate_pause_hint">Pause the search to recalibrate.</string>\n'),
    ("app/src/main/res/values-ar/strings.xml",
     '    <string name="live_recalibrate_green">إعادة المعايرة على الوضع الحالي (الأخضر)</string>\n'
     '    <string name="live_recalibrate_pause_hint">أوقف البحث مؤقتاً لإعادة المعايرة.</string>\n')
):
    _xml = FILES[_key]
    if 'name="live_recalibrate_green"' not in _xml:
        _xml = _xml.replace("</resources>", _value + "</resources>", 1)
    elif 'name="live_recalibrate_pause_hint"' not in _xml:
        _xml = _xml.replace("</resources>", _value.splitlines(True)[1] + "</resources>", 1)
    FILES[_key] = _xml

_guide = FILES.get("docs/USER_GUIDE.ar.md", "")
_cal_guide = "- **إعادة المعايرة على الأخضر:** أوقف البحث مؤقتاً، وضع الجهاز في الوضع الذي تريد اعتباره مستقيماً، ثم اضغط الزر. تصبح هذه الوضعية مرجع الصفر؛ وتُقاس بعدها زاويتا Roll وPitch نسبةً إليها."
if _cal_guide not in _guide and _guide:
    _guide = _guide.replace("**مؤشر الثبات:**", _cal_guide + "\n\n**مؤشر الثبات:**", 1)
    FILES["docs/USER_GUIDE.ar.md"] = _guide
print(">> Live search tilt recalibration button added: current Roll/Pitch become the green reference.")

# ==============================================================================
# Live search UX + physical dimensions + automatic survey backup (idempotent)
# ==============================================================================
_lgv_key = "app/src/main/java/io/mycompany/gradiometer/bluetooth/LiveGridViewModel.kt"
_lgv = FILES[_lgv_key]
_old_state_tail = '''    val noSignal: Boolean = false       // لم تصل عينات خلال آخر فترة
) {'''
_new_state_tail = '''    val noSignal: Boolean = false,      // لم تصل عينات خلال آخر فترة
    val lineLengthM: Float = 1f,        // طول الخط بالمتر
    val lineSpacingM: Float = 1f        // التباعد بين الخطوط بالمتر
) {'''
if _old_state_tail in _lgv:
    _lgv = _lgv.replace(_old_state_tail, _new_state_tail, 1)
elif _new_state_tail not in _lgv:
    raise RuntimeError("LiveGridState insertion point not found; refusing unsafe patch")
_old_setters = '''    fun setZigzag(v: Boolean) = editIdle { copy(zigzag = v) }
    fun setInterval(sec: Int) = editIdle { copy(intervalSec = sec.coerceIn(1, 30)) }
'''
_new_setters = '''    fun setZigzag(v: Boolean) = editIdle { copy(zigzag = v) }
    fun setInterval(sec: Int) = editIdle { copy(intervalSec = sec.coerceIn(1, 30)) }
    fun setLineLength(v: Float) = editIdle { copy(lineLengthM = v.coerceIn(0.1f, 100f)) }
    fun setLineSpacing(v: Float) = editIdle { copy(lineSpacingM = v.coerceIn(0.1f, 50f)) }
'''
if _old_setters in _lgv:
    _lgv = _lgv.replace(_old_setters, _new_setters, 1)
elif _new_setters not in _lgv:
    raise RuntimeError("LiveGridViewModel settings insertion point not found")
FILES[_lgv_key] = _lgv

_lsx_key = "app/src/main/java/io/mycompany/gradiometer/bluetooth/LiveSearchScreen.kt"
_lsx = FILES[_lsx_key]
for _imp, _anchor in (
    ("import android.widget.Toast\n", "import android.media.ToneGenerator\n"),
    ("import androidx.compose.ui.platform.LocalContext\n", "import androidx.compose.ui.res.stringResource\n"),
    ("import kotlinx.coroutines.Dispatchers\n", "import kotlinx.coroutines.delay\n"),
    ("import kotlinx.coroutines.withContext\n", "import kotlinx.coroutines.delay\n"),
    ("import java.util.Date\n", "import java.util.Locale\n"),
):
    if _imp not in _lsx:
        if _anchor not in _lsx:
            raise RuntimeError("Import anchor missing in LiveSearchScreen.kt: " + _anchor.strip())
        _lsx = _lsx.replace(_anchor, _anchor + _imp, 1)

_old_btui = '''    val btUi by vm.ui.collectAsStateWithLifecycle()
'''
_new_btui = '''    val context = LocalContext.current
    val btUi by vm.ui.collectAsStateWithLifecycle()
'''
if _old_btui in _lsx:
    _lsx = _lsx.replace(_old_btui, _new_btui, 1)
elif _new_btui not in _lsx:
    raise RuntimeError("LiveSearchScreen context insertion point not found")

_old_toolbar_button = '''            FilledTonalButton(onClick = { showSettings = true }) { Text("⚙️ الإعدادات") }
'''
_new_toolbar_button = '''            FilledTonalButton(onClick = { showSettings = true }) { Text("⚙️ الإعدادات") }
            FilledTonalButton(
                onClick = {
                    when {
                        g.phase == LivePhase.Running -> Toast.makeText(
                            context, context.getString(R.string.live_recalibrate_pause_hint), Toast.LENGTH_SHORT
                        ).show()
                        connected && rawRoll != null && rawPitch != null -> {
                            rollZero = rawRoll
                            pitchZero = rawPitch
                            Toast.makeText(
                                context, context.getString(R.string.live_recalibrated_toast), Toast.LENGTH_SHORT
                            ).show()
                        }
                        else -> Toast.makeText(
                            context, context.getString(R.string.live_recalibrate_no_data), Toast.LENGTH_SHORT
                        ).show()
                    }
                },
                modifier = Modifier.height(40.dp)
            ) { Text("🎯", fontSize = 18.sp, maxLines = 1) }
'''
if _old_toolbar_button in _lsx:
    _lsx = _lsx.replace(_old_toolbar_button, _new_toolbar_button, 1)
elif _new_toolbar_button not in _lsx:
    raise RuntimeError("Settings toolbar button insertion point not found")

_old_cfg_dims = '''                lineLengthM = 1f,
                lineSpacingM = 1f,
'''
_new_cfg_dims = '''                lineLengthM = g.lineLengthM,
                lineSpacingM = g.lineSpacingM,
'''
if _old_cfg_dims in _lsx:
    _lsx = _lsx.replace(_old_cfg_dims, _new_cfg_dims, 1)
elif _new_cfg_dims not in _lsx:
    raise RuntimeError("GridConfig dimensions not found in transfer effect")

_old_transfer_call = '''            onTransferToGridScan(cfg, toRows(g.s1), toRows(g.s2))
            gridVm.reset()
'''
_new_transfer_call = '''            val s1Rows = toRows(g.s1)
            val s2Rows = toRows(g.s2)
            val savedFile = withContext(Dispatchers.IO) {
                try {
                    val autoName = "مسح حي " + SimpleDateFormat("yyyy-MM-dd HH:mm", Locale.US).format(Date())
                    SurveyStore.save(context, "gradiometer", autoName, cfg, s1Rows, s2Rows)
                } catch (_: Exception) {
                    null // لا نمنع النقل إذا تعذّر الحفظ التلقائي
                }
            }
            if (savedFile != null) {
                Toast.makeText(context, "تم حفظ نسخة تلقائية: ${savedFile.absolutePath}", Toast.LENGTH_LONG).show()
            } else {
                Toast.makeText(context, "تعذّر حفظ النسخة التلقائية؛ سيتم نقل النتائج على أي حال.", Toast.LENGTH_LONG).show()
            }
            onTransferToGridScan(cfg, s1Rows, s2Rows)
            gridVm.reset()
'''
if _old_transfer_call in _lsx:
    _lsx = _lsx.replace(_old_transfer_call, _new_transfer_call, 1)
elif _new_transfer_call not in _lsx:
    raise RuntimeError("Automatic transfer call insertion point not found")

_old_cols_slider = '''                    Slider(
                        value = g.cols.toFloat(),
                        onValueChange = { gridVm.setCols(it.roundToInt()) },
                        valueRange = 1f..60f, steps = 58, enabled = !locked
                    )
                    HorizontalDivider()
'''
_new_cols_slider = '''                    Slider(
                        value = g.cols.toFloat(),
                        onValueChange = { gridVm.setCols(it.roundToInt()) },
                        valueRange = 1f..60f, steps = 58, enabled = !locked
                    )
                    HorizontalDivider()
                    Text(stringResource(R.string.grid_line_length, g.lineLengthM), style = MaterialTheme.typography.bodyMedium)
                    Slider(
                        value = g.lineLengthM,
                        onValueChange = { gridVm.setLineLength((it * 10f).roundToInt() / 10f) },
                        valueRange = 0.1f..50f,
                        enabled = !locked
                    )
                    Text(stringResource(R.string.grid_line_spacing, g.lineSpacingM), style = MaterialTheme.typography.bodyMedium)
                    Slider(
                        value = g.lineSpacingM,
                        onValueChange = { gridVm.setLineSpacing((it * 10f).roundToInt() / 10f) },
                        valueRange = 0.1f..20f,
                        enabled = !locked
                    )
                    Hint("هذه الأبعاد تُستخدم في صفحة الجراديومتر بعد نقل نتائج البحث الحي، لحساب تقدير العمق بدقة.")
                    HorizontalDivider()
'''
if _old_cols_slider in _lsx:
    _lsx = _lsx.replace(_old_cols_slider, _new_cols_slider, 1)
elif _new_cols_slider not in _lsx:
    raise RuntimeError("LiveSettingsPage columns slider insertion point not found")
FILES[_lsx_key] = _lsx

for _res_key, _line in (
    ("app/src/main/res/values/strings.xml", '    <string name="live_recalibrated_toast">Orientation reference updated (green = level)</string>\n'),
    ("app/src/main/res/values-ar/strings.xml", '    <string name="live_recalibrated_toast">تم تحديث مرجع الاستقامة (الأخضر = مستقيم)</string>\n'),
    ("app/src/main/res/values/strings.xml", '    <string name="live_recalibrate_no_data">No tilt data — connect the device and send S1,S2,Roll,Pitch</string>\n'),
    ("app/src/main/res/values-ar/strings.xml", '    <string name="live_recalibrate_no_data">لا توجد بيانات ميل — اتصل بالجهاز وأرسل S1,S2,Roll,Pitch</string>\n'),
):
    _res = FILES[_res_key]
    _name = _line.split('name="', 1)[1].split('"', 1)[0]
    if f'name="{_name}"' not in _res:
        _res = _res.replace("</resources>", _line + "</resources>", 1)
    FILES[_res_key] = _res

print(">> Live search: header recalibration, physical scan dimensions, and automatic pre-transfer backup added.")


# ==============================================================================
# Small LiveSearchScreen refinements (safe, idempotent, exact-match patches)
# ==============================================================================
_zl_live_key = "app/src/main/java/io/mycompany/gradiometer/bluetooth/LiveSearchScreen.kt"
_zl_live_text = FILES.get(_zl_live_key)
if _zl_live_text is None:
    print(">> [WARNING] LiveSearchScreen refinements: file missing; skipped all three changes.")
else:
    def _zl_review_patch(text, old, new, label):
        if new in text:
            print(f">> [OK] {label}: already applied.")
            return text
        count = text.count(old)
        if count != 1:
            print(f">> [WARNING] {label}: expected original text exactly once, found {count}; skipped.")
            return text
        print(f">> [OK] {label}: applied.")
        return text.replace(old, new, 1)

    # 1) Show only the saved filename in the confirmation Toast.
    _zl_live_text = _zl_review_patch(
        _zl_live_text,
        '${savedFile.absolutePath}',
        '${savedFile.name}',
        "Toast: filename instead of absolute path"
    )

    # 2) Guard the transfer/reset from a cancelled LaunchedEffect.
    _zl_import_anchor = "import kotlinx.coroutines.delay\n"
    for _zl_import in (
        "import kotlinx.coroutines.currentCoroutineContext\n",
        "import kotlinx.coroutines.isActive\n",
    ):
        if _zl_import not in _zl_live_text:
            _zl_count = _zl_live_text.count(_zl_import_anchor)
            if _zl_count == 1:
                _zl_live_text = _zl_live_text.replace(_zl_import_anchor, _zl_import_anchor + _zl_import, 1)
            else:
                print(f">> [WARNING] Cancellation imports: unique import anchor expected once, found {_zl_count}; skipped {_zl_import.strip()}.")

    _zl_old_cancel_block = '''            if (savedFile != null) {
                Toast.makeText(context, "تم حفظ نسخة تلقائية: ${savedFile.name}", Toast.LENGTH_LONG).show()
            } else {
                Toast.makeText(context, "تعذّر حفظ النسخة التلقائية؛ سيتم نقل النتائج على أي حال.", Toast.LENGTH_LONG).show()
            }
            onTransferToGridScan(cfg, s1Rows, s2Rows)
            gridVm.reset()
'''
    _zl_old_cancel_block_abs = '''            if (savedFile != null) {
                Toast.makeText(context, "تم حفظ نسخة تلقائية: ${savedFile.absolutePath}", Toast.LENGTH_LONG).show()
            } else {
                Toast.makeText(context, "تعذّر حفظ النسخة التلقائية؛ سيتم نقل النتائج على أي حال.", Toast.LENGTH_LONG).show()
            }
            onTransferToGridScan(cfg, s1Rows, s2Rows)
            gridVm.reset()
'''
    _zl_new_cancel_block = '''            if (!currentCoroutineContext().isActive) return@LaunchedEffect
            if (savedFile != null) {
                Toast.makeText(context, "تم حفظ نسخة تلقائية: ${savedFile.name}", Toast.LENGTH_LONG).show()
            } else {
                Toast.makeText(context, "تعذّر حفظ النسخة التلقائية؛ سيتم نقل النتائج على أي حال.", Toast.LENGTH_LONG).show()
            }
            onTransferToGridScan(cfg, s1Rows, s2Rows)
            gridVm.reset()
'''
    if _zl_new_cancel_block in _zl_live_text:
        print(">> [OK] Cancellation guard after SurveyStore IO save: already applied.")
    elif _zl_live_text.count(_zl_old_cancel_block) == 1:
        _zl_live_text = _zl_live_text.replace(_zl_old_cancel_block, _zl_new_cancel_block, 1)
        print(">> [OK] Cancellation guard after SurveyStore IO save: applied.")
    elif _zl_live_text.count(_zl_old_cancel_block_abs) == 1:
        _zl_new_cancel_block_abs = _zl_new_cancel_block.replace('${savedFile.name}', '${savedFile.absolutePath}')
        _zl_live_text = _zl_live_text.replace(_zl_old_cancel_block_abs, _zl_new_cancel_block_abs, 1)
        print(">> [OK] Cancellation guard after SurveyStore IO save: applied (Toast text unchanged).")
    else:
        print(">> [WARNING] Cancellation guard after SurveyStore IO save: original block was not found exactly once; skipped.")

    # 3) Compact, visually matched icon-only settings and recalibration buttons.
    _zl_old_toolbar_row = '''        Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
            Box(Modifier.size(10.dp).clip(CircleShape).background(connColor))
            Spacer(Modifier.width(8.dp))
            Text(
                statusText,
                style = MaterialTheme.typography.bodyMedium,
                fontWeight = FontWeight.SemiBold,
                modifier = Modifier.weight(1f)
            )
            Spacer(Modifier.width(8.dp))
            FilledTonalButton(onClick = { showSettings = true }) { Text("⚙️ الإعدادات") }
            FilledTonalButton(
                onClick = {
                    when {
                        g.phase == LivePhase.Running -> Toast.makeText(
                            context, context.getString(R.string.live_recalibrate_pause_hint), Toast.LENGTH_SHORT
                        ).show()
                        connected && rawRoll != null && rawPitch != null -> {
                            rollZero = rawRoll
                            pitchZero = rawPitch
                            Toast.makeText(
                                context, context.getString(R.string.live_recalibrated_toast), Toast.LENGTH_SHORT
                            ).show()
                        }
                        else -> Toast.makeText(
                            context, context.getString(R.string.live_recalibrate_no_data), Toast.LENGTH_SHORT
                        ).show()
                    }
                },
                modifier = Modifier.height(40.dp)
            ) { Text("🎯", fontSize = 18.sp, maxLines = 1) }
        }
'''
    _zl_new_toolbar_row = '''        Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
            Box(Modifier.size(10.dp).clip(CircleShape).background(connColor))
            Spacer(Modifier.width(8.dp))
            Text(
                statusText,
                style = MaterialTheme.typography.bodyMedium,
                fontWeight = FontWeight.SemiBold,
                modifier = Modifier.weight(1f)
            )
            Spacer(Modifier.width(8.dp))
            FilledTonalButton(
                onClick = { showSettings = true },
                modifier = Modifier.height(40.dp),
                contentPadding = androidx.compose.foundation.layout.PaddingValues(horizontal = 10.dp)
            ) { Text("⚙️", fontSize = 18.sp, maxLines = 1) }
            Spacer(Modifier.width(6.dp))
            FilledTonalButton(
                onClick = {
                    when {
                        g.phase == LivePhase.Running -> Toast.makeText(
                            context, context.getString(R.string.live_recalibrate_pause_hint), Toast.LENGTH_SHORT
                        ).show()
                        connected && rawRoll != null && rawPitch != null -> {
                            rollZero = rawRoll
                            pitchZero = rawPitch
                            Toast.makeText(
                                context, context.getString(R.string.live_recalibrated_toast), Toast.LENGTH_SHORT
                            ).show()
                        }
                        else -> Toast.makeText(
                            context, context.getString(R.string.live_recalibrate_no_data), Toast.LENGTH_SHORT
                        ).show()
                    }
                },
                modifier = Modifier.height(40.dp),
                contentPadding = androidx.compose.foundation.layout.PaddingValues(horizontal = 10.dp)
            ) { Text("🎯", fontSize = 18.sp, maxLines = 1) }
        }
'''
    _zl_live_text = _zl_review_patch(
        _zl_live_text,
        _zl_old_toolbar_row,
        _zl_new_toolbar_row,
        "Compact icon-only top toolbar buttons"
    )

    FILES[_zl_live_key] = _zl_live_text


# ==============================================================================
# Unified live modes and dual final inspection (idempotent exact-match patches)
# ==============================================================================

def _zl_feature_patch(file_key, old_text, new_text, label):
    # Apply one exact patch once; warn and continue if its source is ambiguous.
    current = FILES.get(file_key)
    if current is None:
        print(f">> [WARNING] {label} [{file_key}]: file missing; skipped.")
        return
    if new_text in current:
        print(f">> [OK] {label}: already applied.")
        return
    count = current.count(old_text)
    if count != 1:
        print(f">> [WARNING] {label} [{file_key}]: expected original exactly once, found {count}; skipped.")
        return
    FILES[file_key] = current.replace(old_text, new_text, 1)
    print(f">> [OK] {label}: applied.")


def _zl_feature_import(file_key, import_line, anchor_line, label):
    current = FILES.get(file_key)
    if current is None:
        print(f">> [WARNING] {label} [{file_key}]: file missing; skipped.")
        return
    if import_line in current:
        return
    count = current.count(anchor_line)
    if count != 1:
        print(f">> [WARNING] {label} [{file_key}]: import anchor expected once, found {count}; skipped.")
        return
    FILES[file_key] = current.replace(anchor_line, anchor_line + import_line, 1)


_zl_live_vm_key = "app/src/main/java/io/mycompany/gradiometer/bluetooth/LiveGridViewModel.kt"
_zl_live_key = "app/src/main/java/io/mycompany/gradiometer/bluetooth/LiveSearchScreen.kt"
_zl_main_key = "app/src/main/java/io/mycompany/gradiometer/MainActivity.kt"
_zl_final_key = "app/src/main/java/io/mycompany/gradiometer/bluetooth/FinalInspectionScreen.kt"
_zl_en_key = "app/src/main/res/values/strings.xml"
_zl_ar_key = "app/src/main/res/values-ar/strings.xml"

# 1) Explicit live/inspection modes.
_zl_feature_patch(
    _zl_live_vm_key,
    "enum class LivePhase { Idle, Running, Paused, Finished }",
    "enum class LivePhase { Idle, Running, Paused, Finished }\nenum class LiveMode { GRADIOMETER, MAGNETOMETER }\nenum class InspectionMode { GRADIOMETER, MAGNETOMETER }",
    "LiveMode and InspectionMode declarations"
)

# 2) LiveSearchScreen API: mode and the active mode-specific live ViewModel.
_zl_feature_patch(
    _zl_live_key,
    '''fun LiveSearchScreen(
    modifier: Modifier = Modifier,
    vm: BluetoothControlViewModel = viewModel(),
    gridVm: LiveGridViewModel = viewModel<LiveGridViewModel>(key = "livegrid"),
    onTransferToGridScan: ((GridConfig, List<FloatArray>, List<FloatArray>) -> Unit)? = null
) {''',
    '''fun LiveSearchScreen(
    modifier: Modifier = Modifier,
    vm: BluetoothControlViewModel = viewModel(),
    mode: LiveMode = LiveMode.GRADIOMETER,
    onModeChange: (LiveMode) -> Unit = {},
    gridVm: LiveGridViewModel,
    onTransfer: ((GridConfig, List<FloatArray>, List<FloatArray>) -> Unit)? = null
) {''',
    "LiveSearchScreen mode-aware signature"
)
_zl_feature_patch(
    _zl_live_key,
    '    LaunchedEffect(vm) { gridVm.bind(vm.readings, vm.deviceEvents) }',
    '    LaunchedEffect(vm, gridVm) { gridVm.bind(vm.readings, vm.deviceEvents) }',
    "Bind live ViewModel when mode changes"
)

# Transfer effect: preserve the automatic archive and cancellation guard, but
# choose the archive kind and destination callback from the active mode.
_zl_old_transfer_effect = '''    LaunchedEffect(g.phase) {
        if (g.phase == LivePhase.Finished && !transferred && onTransferToGridScan != null) {
            transferred = true
            val rows = g.rows
            val cols = g.cols
            val toRows = { flat: FloatArray ->
                List(rows) { r ->
                    FloatArray(cols) { c -> flat.getOrElse(r * cols + c) { Float.NaN } }
                }
            }
            val cfg = GridConfig(
                lines = rows,
                pointsPerLine = cols,
                lineLengthM = g.lineLengthM,
                lineSpacingM = g.lineSpacingM,
                zigzag = g.zigzag
            )
            val s1Rows = toRows(g.s1)
            val s2Rows = toRows(g.s2)
            val savedFile = withContext(Dispatchers.IO) {
                try {
                    val autoName = "مسح حي " + SimpleDateFormat("yyyy-MM-dd HH:mm", Locale.US).format(Date())
                    SurveyStore.save(context, "gradiometer", autoName, cfg, s1Rows, s2Rows)
                } catch (_: Exception) {
                    null // لا نمنع النقل إذا تعذّر الحفظ التلقائي
                }
            }
            if (!currentCoroutineContext().isActive) return@LaunchedEffect
            if (savedFile != null) {
                Toast.makeText(context, "تم حفظ نسخة تلقائية: ${savedFile.name}", Toast.LENGTH_LONG).show()
            } else {
                Toast.makeText(context, "تعذّر حفظ النسخة التلقائية؛ سيتم نقل النتائج على أي حال.", Toast.LENGTH_LONG).show()
            }
            onTransferToGridScan(cfg, s1Rows, s2Rows)
            gridVm.reset()
        }
        if (g.phase != LivePhase.Finished) transferred = false
    }
'''
_zl_new_transfer_effect = '''    LaunchedEffect(g.phase) {
        if (g.phase == LivePhase.Finished && !transferred && onTransfer != null) {
            transferred = true
            val rows = g.rows
            val cols = g.cols
            val toRows = { flat: FloatArray ->
                List(rows) { r ->
                    FloatArray(cols) { c -> flat.getOrElse(r * cols + c) { Float.NaN } }
                }
            }
            val cfg = GridConfig(
                lines = rows,
                pointsPerLine = cols,
                lineLengthM = g.lineLengthM,
                lineSpacingM = g.lineSpacingM,
                zigzag = g.zigzag
            )
            val s1Rows = toRows(g.s1)
            val s2Rows = toRows(g.s2)
            val savedFile = withContext(Dispatchers.IO) {
                try {
                    val kind = if (mode == LiveMode.GRADIOMETER) "gradiometer" else "magnetometer"
                    val autoName = "مسح حي " + SimpleDateFormat("yyyy-MM-dd HH:mm", Locale.US).format(Date())
                    SurveyStore.save(context, kind, autoName, cfg, s1Rows, s2Rows)
                } catch (_: Exception) {
                    null // لا نمنع النقل إذا تعذّر الحفظ التلقائي
                }
            }
            if (!currentCoroutineContext().isActive) return@LaunchedEffect
            if (savedFile != null) {
                Toast.makeText(context, "تم حفظ نسخة تلقائية: ${savedFile.name}", Toast.LENGTH_LONG).show()
            } else {
                Toast.makeText(context, "تعذّر حفظ النسخة التلقائية؛ سيتم نقل النتائج على أي حال.", Toast.LENGTH_LONG).show()
            }
            onTransfer(cfg, s1Rows, s2Rows)
            gridVm.reset()
        }
        if (g.phase != LivePhase.Finished) transferred = false
    }
'''
_zl_feature_patch(_zl_live_key, _zl_old_transfer_effect, _zl_new_transfer_effect, "Mode-aware automatic save and transfer")

# Mode selector appears before the existing status/toolbar row. Reset the active
# grid before changing the mode so a finished scan cannot transfer twice.
_zl_live_toolbar_anchor = '''        // ---- الشريط العلوي: الحالة + زر الإعدادات ----
        Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
'''
_zl_live_mode_toolbar = '''        Row(
            Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.spacedBy(8.dp),
            verticalAlignment = Alignment.CenterVertically
        ) {
            FilterChip(
                selected = mode == LiveMode.GRADIOMETER,
                onClick = {
                    if (mode != LiveMode.GRADIOMETER) {
                        gridVm.reset()
                        onModeChange(LiveMode.GRADIOMETER)
                    }
                },
                label = { Text("📊 جراديومتر") }
            )
            FilterChip(
                selected = mode == LiveMode.MAGNETOMETER,
                onClick = {
                    if (mode != LiveMode.MAGNETOMETER) {
                        gridVm.reset()
                        onModeChange(LiveMode.MAGNETOMETER)
                    }
                },
                label = { Text("🧭 ماغنومتر") }
            )
        }
        // ---- الشريط العلوي: الحالة + زر الإعدادات ----
        Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
'''
_zl_feature_patch(_zl_live_key, _zl_live_toolbar_anchor, _zl_live_mode_toolbar, "Live search Gradiometer/Magnetometer selector")

# 3) MainActivity: imports and persistent mode-specific ViewModels.
_zl_feature_import(_zl_main_key, "import androidx.compose.runtime.LaunchedEffect\n", "import androidx.compose.runtime.CompositionLocalProvider\n", "MainActivity LaunchedEffect import")
_zl_feature_import(_zl_main_key, "import androidx.compose.runtime.mutableStateOf\n", "import androidx.compose.runtime.mutableIntStateOf\n", "MainActivity mutableStateOf import")
_zl_feature_import(_zl_main_key, "import io.mycompany.gradiometer.bluetooth.LiveGridViewModel\n", "import io.mycompany.gradiometer.bluetooth.GridScanViewModel\n", "MainActivity LiveGridViewModel import")
_zl_feature_import(_zl_main_key, "import io.mycompany.gradiometer.bluetooth.LiveMode\n", "import io.mycompany.gradiometer.bluetooth.LiveGridViewModel\n", "MainActivity LiveMode import")

_zl_main_state_old = '''                    val ui by btVm.ui.collectAsStateWithLifecycle()
                    var tab by rememberSaveable { mutableIntStateOf(0) }
'''
_zl_main_state_new = '''                    val ui by btVm.ui.collectAsStateWithLifecycle()
                    var tab by rememberSaveable { mutableIntStateOf(0) }
                    var liveMode by rememberSaveable { mutableStateOf(LiveMode.GRADIOMETER) }

                    val gradiometerVm: GridScanViewModel = viewModel(key = "gradiometer")
                    val magnetometerVm: GridScanViewModel = viewModel(key = "magnetometer")
                    val liveGradVm: LiveGridViewModel = viewModel(key = "livegrid_gradiometer")
                    val liveMagVm: LiveGridViewModel = viewModel(key = "livegrid_magnetometer")

                    LaunchedEffect(btVm, liveGradVm) { liveGradVm.bind(btVm.readings, btVm.deviceEvents) }
                    LaunchedEffect(btVm, liveMagVm) { liveMagVm.bind(btVm.readings, btVm.deviceEvents) }
'''
_zl_feature_patch(_zl_main_key, _zl_main_state_old, _zl_main_state_new, "MainActivity mode state and four persistent ViewModels")

_zl_main_live_old = '''                            0 -> {
                                val gradiometerVm: GridScanViewModel =
                                    viewModel<GridScanViewModel>(key = "gradiometer")
                                LiveSearchScreen(
                                    modifier = Modifier.weight(1f),
                                    vm = btVm,
                                    onTransferToGridScan = { cfg, s1, s2 ->
                                        gradiometerVm.loadSaved(cfg, s1, s2)
                                        Toast.makeText(
                                            applicationContext,
                                            getString(R.string.live_transferred_to_gradiometer),
                                            Toast.LENGTH_SHORT
                                        ).show()
                                        tab = 1
                                    }
                                )
                            }
'''
_zl_main_live_new = '''                            0 -> {
                                val activeLiveVm = if (liveMode == LiveMode.GRADIOMETER) liveGradVm else liveMagVm
                                LiveSearchScreen(
                                    modifier = Modifier.weight(1f),
                                    vm = btVm,
                                    mode = liveMode,
                                    onModeChange = { liveMode = it },
                                    gridVm = activeLiveVm,
                                    onTransfer = { cfg, s1, s2 ->
                                        if (liveMode == LiveMode.GRADIOMETER) {
                                            gradiometerVm.loadSaved(cfg, s1, s2)
                                            Toast.makeText(
                                                applicationContext,
                                                getString(R.string.live_transferred_to_gradiometer),
                                                Toast.LENGTH_SHORT
                                            ).show()
                                            tab = 1
                                        } else {
                                            magnetometerVm.loadSaved(cfg, s1, s2)
                                            Toast.makeText(
                                                applicationContext,
                                                getString(R.string.live_transferred_to_magnetometer),
                                                Toast.LENGTH_SHORT
                                            ).show()
                                            tab = 2
                                        }
                                    }
                                )
                            }
'''
_zl_feature_patch(_zl_main_key, _zl_main_live_old, _zl_main_live_new, "MainActivity mode-specific live transfer routing")

_zl_main_final_old = '''                            3 -> FinalInspectionScreen(
                                onClose = { tab = 1 },
                                modifier = Modifier.weight(1f)
                            )
'''
_zl_main_final_new = '''                            3 -> FinalInspectionScreen(
                                onClose = { tab = 1 },
                                modifier = Modifier.weight(1f),
                                gradiometerVm = gradiometerVm,
                                magnetometerVm = magnetometerVm
                            )
'''
_zl_feature_patch(_zl_main_key, _zl_main_final_old, _zl_main_final_new, "Pass both scan ViewModels to final inspection")
_zl_feature_patch(
    _zl_main_key,
    '    "الجراديومتر\\nبحث حي",',
    '    "البحث الحي\\nجراديومتر / ماغنومتر",',
    "Unified live search tab title"
)

# 4) FinalInspectionScreen: dual data sources and source-aware analysis/depth.
_zl_final_sig_old = '''fun FinalInspectionScreen(
    onClose: () -> Unit,
    modifier: Modifier = Modifier,
    vm: GridScanViewModel = viewModel<GridScanViewModel>(key = "gradiometer")
) {
    var showSettings by rememberSaveable { mutableStateOf(false) }

    val ui by vm.ui.collectAsStateWithLifecycle()
'''
_zl_final_sig_new = '''fun FinalInspectionScreen(
    onClose: () -> Unit,
    modifier: Modifier = Modifier,
    gradiometerVm: GridScanViewModel = viewModel<GridScanViewModel>(key = "gradiometer"),
    magnetometerVm: GridScanViewModel = viewModel<GridScanViewModel>(key = "magnetometer")
) {
    var showSettings by rememberSaveable { mutableStateOf(false) }
    var inspectMode by rememberSaveable { mutableStateOf(InspectionMode.GRADIOMETER) }

    val gradUi by gradiometerVm.ui.collectAsStateWithLifecycle()
    val magUi by magnetometerVm.ui.collectAsStateWithLifecycle()
    val activeUi = if (inspectMode == InspectionMode.GRADIOMETER) gradUi else magUi
    val activeSource = if (inspectMode == InspectionMode.GRADIOMETER) FieldSource.Gradient else FieldSource.S1
'''
_zl_feature_patch(_zl_final_key, _zl_final_sig_old, _zl_final_sig_new, "Final inspection dual-ViewModel signature and mode state")

_zl_final_data_old = '''    val isDemo = ui.s1.isEmpty() || ui.s2.isEmpty()
    val demo = remember { fiDemoData() }
    val s1 = if (isDemo) demo.s1 else ui.s1
    val s2 = if (isDemo) demo.s2 else ui.s2
    val cfg = if (isDemo) demo.config else ui.config
    val drawUi = if (isDemo) GridScanUiState() else ui

    val analysis = remember(s1, s2, bg) { analyze(s1, s2, FieldSource.Gradient, bg) }
'''
_zl_final_data_new = '''    val isDemo = activeUi.s1.isEmpty() || activeUi.s2.isEmpty()
    val demo = remember { fiDemoData() }
    val s1 = if (isDemo) demo.s1 else activeUi.s1
    val s2 = if (isDemo) demo.s2 else activeUi.s2
    val cfg = if (isDemo) demo.config else activeUi.config
    val drawUi = if (isDemo) GridScanUiState() else activeUi

    val analysis = remember(s1, s2, bg, inspectMode, activeSource) { analyze(s1, s2, activeSource, bg) }
'''
_zl_feature_patch(_zl_final_key, _zl_final_data_old, _zl_final_data_new, "Final inspection mode-aware data and analysis")
_zl_feature_patch(
    _zl_final_key,
    '''    val depth = remember(analysis, cfg, shape, sensorH) {
        analysis?.let { estimateDepth(it, cfg, FieldSource.Gradient, shape, sensorH) }
    }
''',
    '''    val depth = remember(analysis, cfg, shape, sensorH, activeSource) {
        analysis?.let { estimateDepth(it, cfg, activeSource, shape, sensorH) }
    }
''',
    "Final inspection source-aware depth estimate"
)
_zl_feature_patch(
    _zl_final_key,
    '            vm = vm,\n',
    '            vm = if (inspectMode == InspectionMode.GRADIOMETER) gradiometerVm else magnetometerVm,\n            sourceKind = if (inspectMode == InspectionMode.GRADIOMETER) "gradiometer" else "magnetometer",\n',
    "Pass active archive ViewModel and kind to settings"
)
_zl_feature_patch(
    _zl_final_key,
    '''                "الفحص النهائي — جراديومتر (S1 − S2)",
''',
    '''                if (inspectMode == InspectionMode.GRADIOMETER)
                    "الفحص النهائي — جراديومتر (S1 − S2)"
                else
                    "الفحص النهائي — ماغنومتر (S1)",
''',
    "Final inspection dynamic title"
)
_zl_feature_patch(
    _zl_final_key,
    '''            FilledTonalButton(
                onClick = { showSettings = true },
''',
    '''            Row(horizontalArrangement = Arrangement.spacedBy(4.dp)) {
                FilterChip(
                    selected = inspectMode == InspectionMode.GRADIOMETER,
                    onClick = { inspectMode = InspectionMode.GRADIOMETER },
                    label = { Text("📊 جراديومتر", fontSize = d.font, maxLines = 1) }
                )
                FilterChip(
                    selected = inspectMode == InspectionMode.MAGNETOMETER,
                    onClick = { inspectMode = InspectionMode.MAGNETOMETER },
                    label = { Text("🧭 ماغنومتر", fontSize = d.font, maxLines = 1) }
                )
            }
            FilledTonalButton(
                onClick = { showSettings = true },
''',
    "Final inspection internal mode selector"
)
_zl_feature_patch(
    _zl_final_key,
    '''                    "معاينة تجريبية — أنجز مسحاً في «الجراديومتر – تجميع البيانات» لتظهر نتائجك هنا.",
''',
    '''                    if (inspectMode == InspectionMode.GRADIOMETER)
                        "معاينة تجريبية — أنجز مسحاً في «الجراديومتر – تجميع البيانات» لتظهر نتائجك هنا."
                    else
                        "معاينة تجريبية — أنجز مسحاً في «الماغنومتر – تجميع البيانات» لتظهر نتائجك هنا.",
''',
    "Mode-specific demo hint"
)

# Settings archive must operate on the selected mode and its corresponding kind.
_zl_feature_patch(
    _zl_final_key,
    '''private fun FiSettingsPage(
    vm: GridScanViewModel,
    view3d: Boolean, onView3d: (Boolean) -> Unit,''',
    '''private fun FiSettingsPage(
    vm: GridScanViewModel,
    sourceKind: String,
    view3d: Boolean, onView3d: (Boolean) -> Unit,''',
    "FiSettingsPage active archive kind parameter"
)
_zl_feature_patch(
    _zl_final_key,
    '            SurveyArchiveBar(vm, "gradiometer", Modifier.fillMaxWidth())',
    '            SurveyArchiveBar(vm, sourceKind, Modifier.fillMaxWidth())',
    "Archive bar follows selected inspection mode"
)

# 5) New transfer confirmation for magnetometer in both language resources.
for _zl_res_key, _zl_new_line in (
    (_zl_en_key, '    <string name="live_transferred_to_magnetometer">Live search results transferred to the Magnetometer page</string>\n'),
    (_zl_ar_key, '    <string name="live_transferred_to_magnetometer">تم نقل نتائج البحث الحي إلى صفحة الماغنومتر</string>\n'),
):
    _zl_res = FILES.get(_zl_res_key)
    if _zl_res is None:
        print(f">> [WARNING] Magnetometer transfer string [{_zl_res_key}]: file missing; skipped.")
    elif 'name="live_transferred_to_magnetometer"' in _zl_res:
        print(f">> [OK] Magnetometer transfer string [{_zl_res_key}]: already present.")
    elif _zl_res.count('</resources>') != 1:
        print(f">> [WARNING] Magnetometer transfer string [{_zl_res_key}]: resources closing tag not unique; skipped.")
    else:
        FILES[_zl_res_key] = _zl_res.replace('</resources>', _zl_new_line + '</resources>', 1)
        print(f">> [OK] Magnetometer transfer string [{_zl_res_key}]: added.")

# Remove the obsolete action label only when its exact line is uniquely present.
for _zl_res_key in (_zl_en_key, _zl_ar_key):
    _zl_res = FILES.get(_zl_res_key)
    if _zl_res is None:
        continue
    _zl_dead_lines = [line for line in _zl_res.splitlines(keepends=True) if 'name="live_transfer_to_gradiometer"' in line]
    if not _zl_dead_lines:
        print(f">> [OK] Obsolete live_transfer_to_gradiometer [{_zl_res_key}]: already absent.")
    elif len(_zl_dead_lines) == 1:
        FILES[_zl_res_key] = _zl_res.replace(_zl_dead_lines[0], '', 1)
        print(f">> [OK] Obsolete live_transfer_to_gradiometer [{_zl_res_key}]: removed.")
    else:
        print(f">> [WARNING] Obsolete live_transfer_to_gradiometer [{_zl_res_key}]: found {len(_zl_dead_lines)} occurrences; left unchanged.")

print(">> Unified live Gradiometer/Magnetometer modes and dual-mode final inspection patch processed.")


# ==============================================================================
# Active-mode hardware scan-button routing (prevents both live VMs toggling)
# ==============================================================================
_zl_event_vm_key = "app/src/main/java/io/mycompany/gradiometer/bluetooth/LiveGridViewModel.kt"
_zl_event_vm = FILES.get(_zl_event_vm_key)
_zl_event_old = '''    private var lastButtonMs = 0L
'''
_zl_event_new = '''    private var lastButtonMs = 0L
    @Volatile private var deviceButtonEnabled = true

    fun setDeviceButtonEnabled(enabled: Boolean) {
        deviceButtonEnabled = enabled
    }
'''
if _zl_event_vm is None:
    print(f">> [WARNING] Active-mode hardware scan-button routing [{_zl_event_vm_key}]: file missing; skipped.")
elif _zl_event_new in _zl_event_vm:
    print(">> [OK] Active-mode hardware scan-button routing: already applied.")
elif _zl_event_vm.count(_zl_event_old) != 1:
    print(f">> [WARNING] Active-mode hardware scan-button routing [{_zl_event_vm_key}]: expected original exactly once, found {_zl_event_vm.count(_zl_event_old)}; skipped.")
else:
    _zl_event_vm = _zl_event_vm.replace(_zl_event_old, _zl_event_new, 1)
    _zl_event_old_handler = '''    private fun onDeviceButton() {
        val now = SystemClock.elapsedRealtime()
'''
    _zl_event_new_handler = '''    private fun onDeviceButton() {
        if (!deviceButtonEnabled) return
        val now = SystemClock.elapsedRealtime()
'''
    if _zl_event_new_handler not in _zl_event_vm and _zl_event_vm.count(_zl_event_old_handler) == 1:
        _zl_event_vm = _zl_event_vm.replace(_zl_event_old_handler, _zl_event_new_handler, 1)
    elif _zl_event_new_handler not in _zl_event_vm:
        print(f">> [WARNING] Device-button guard [{_zl_event_vm_key}]: handler was not unique; setter added but handler guard skipped.")
    FILES[_zl_event_vm_key] = _zl_event_vm
    print(">> [OK] Active-mode hardware scan-button routing: applied.")

_zl_event_main_key = "app/src/main/java/io/mycompany/gradiometer/MainActivity.kt"
_zl_event_main = FILES.get(_zl_event_main_key)
_zl_event_old_main = '''                    LaunchedEffect(btVm, liveGradVm) { liveGradVm.bind(btVm.readings, btVm.deviceEvents) }
                    LaunchedEffect(btVm, liveMagVm) { liveMagVm.bind(btVm.readings, btVm.deviceEvents) }
'''
_zl_event_new_main = '''                    LaunchedEffect(btVm, liveGradVm) { liveGradVm.bind(btVm.readings, btVm.deviceEvents) }
                    LaunchedEffect(btVm, liveMagVm) { liveMagVm.bind(btVm.readings, btVm.deviceEvents) }
                    LaunchedEffect(liveMode, liveGradVm, liveMagVm) {
                        liveGradVm.setDeviceButtonEnabled(liveMode == LiveMode.GRADIOMETER)
                        liveMagVm.setDeviceButtonEnabled(liveMode == LiveMode.MAGNETOMETER)
                    }
'''
if _zl_event_main is None:
    print(f">> [WARNING] Active-mode hardware scan-button routing [{_zl_event_main_key}]: file missing; skipped.")
elif _zl_event_new_main in _zl_event_main:
    print(">> [OK] MainActivity active-mode hardware event selection: already applied.")
elif _zl_event_main.count(_zl_event_old_main) != 1:
    print(f">> [WARNING] MainActivity active-mode hardware event selection [{_zl_event_main_key}]: expected original exactly once, found {_zl_event_main.count(_zl_event_old_main)}; skipped.")
else:
    FILES[_zl_event_main_key] = _zl_event_main.replace(_zl_event_old_main, _zl_event_new_main, 1)
    print(">> [OK] MainActivity active-mode hardware event selection: applied.")

print(">> Active-mode hardware scan-button routing patch processed.")

# ==============================================================================
# Live search fixes:
#  1) Squares must colour one by one while recording: if the Gradient source (S1-S2) has no S2 data
#     (single-sensor device / Magnetometer mode) every square stayed grey until the end.
#  2) A search stopped before the last square never reached "Finished", so nothing was transferred.
#     New button "Finish & transfer" ends the search early and transfers the measured squares.
# ==============================================================================
_zl_fix_vm_key = "app/src/main/java/io/mycompany/gradiometer/bluetooth/LiveGridViewModel.kt"
_zl_fix_live_key = "app/src/main/java/io/mycompany/gradiometer/bluetooth/LiveSearchScreen.kt"
_zl_fix_en_key = "app/src/main/res/values/strings.xml"
_zl_fix_ar_key = "app/src/main/res/values-ar/strings.xml"

_zl_feature_patch(
    _zl_fix_vm_key,
    "    /** زر واحد يبدّل: بدء / إيقاف مؤقت / متابعة (يُستخدم لزر الصفحة وزر الجهاز) */\n",
    "    /** إنهاء البحث مبكراً: يحتفظ بالمربعات المسجّلة ويحوّل الحالة إلى Finished فيُنقل المسح تلقائياً. */\n"
    "    fun finishEarly() {\n"
    "        val s = _ui.value\n"
    "        if (s.phase != LivePhase.Running && s.phase != LivePhase.Paused) return\n"
    "        if (s.filled <= 0) return\n"
    "        tickJob?.cancel()\n"
    "        _ui.update { it.copy(phase = LivePhase.Finished, noSignal = false) }\n"
    "    }\n\n"
    "    /** زر واحد يبدّل: بدء / إيقاف مؤقت / متابعة (يُستخدم لزر الصفحة وزر الجهاز) */\n",
    "Live search: finishEarly() added"
)

_zl_feature_patch(
    _zl_fix_live_key,
    "    var source by rememberSaveable { mutableStateOf(FieldSource.Gradient) }\n",
    "    var sourceChoice by rememberSaveable { mutableStateOf(FieldSource.Gradient) }\n"
    "    // الفرق S1-S2 يحتاج حساسين؛ في وضع الماغنومتر أو إن لم يصل الحساس 2 نعرض الحساس 1\n"
    "    // حتى تتلوّن المربعات واحداً واحداً أثناء التسجيل بدل بقائها رمادية حتى النهاية.\n"
    "    val hasSecondSensor = g.s2.any { it.isFinite() } || (btUi.lastReading?.values?.size ?: 0) > 1\n"
    "    val source = when {\n"
    "        sourceChoice == FieldSource.Gradient && (mode == LiveMode.MAGNETOMETER || !hasSecondSensor) -> FieldSource.S1\n"
    "        sourceChoice == FieldSource.S2 && !hasSecondSensor -> FieldSource.S1\n"
    "        else -> sourceChoice\n"
    "    }\n",
    "Live search: automatic S1 fallback for colouring"
)
for _zl_s in ("S1", "S2", "Gradient"):
    _zl_feature_patch(
        _zl_fix_live_key,
        "{ source = FieldSource." + _zl_s + " }",
        "{ sourceChoice = FieldSource." + _zl_s + " }",
        "Live search: tile selects sourceChoice (" + _zl_s + ")"
    )

_zl_feature_patch(
    _zl_fix_live_key,
    "            OutlinedButton(\n"
    "                onClick = gridVm::reset,\n"
    "                enabled = g.phase != LivePhase.Idle,\n",
    "            FilledTonalButton(\n"
    "                onClick = gridVm::finishEarly,\n"
    "                enabled = (g.phase == LivePhase.Running || g.phase == LivePhase.Paused) && g.filled > 0,\n"
    "                modifier = Modifier.weight(1.4f)\n"
    "            ) { Text(stringResource(R.string.live_finish_transfer), fontSize = 13.sp, maxLines = 1) }\n"
    "            OutlinedButton(\n"
    "                onClick = gridVm::reset,\n"
    "                enabled = g.phase != LivePhase.Idle,\n",
    "Live search: Finish & transfer button"
)

for _zl_k, _zl_line in (
    (_zl_fix_en_key, '    <string name="live_finish_transfer">Finish &amp; transfer</string>\n'),
    (_zl_fix_ar_key, '    <string name="live_finish_transfer">إنهاء ونقل</string>\n'),
):
    _zl_x = FILES.get(_zl_k)
    if _zl_x is not None and 'name="live_finish_transfer"' not in _zl_x:
        FILES[_zl_k] = _zl_x.replace("</resources>", _zl_line + "</resources>", 1)

print(">> Live search fixes processed: colouring fallback + Finish & transfer button.")


# ==============================================================================
# Live search: squares fill from the bottom row upwards (display only; data order is unchanged).
# ==============================================================================
_zl_feature_patch(
    _zl_fix_live_key,
    "if (c < cols && r < rows) onSelect(r to c)",
    "if (c < cols && r < rows) onSelect((rows - 1 - r) to c)",
    "Live grid bottom-up: tap mapping"
)
_zl_feature_patch(
    _zl_fix_live_key,
    "Offset(ox + c * cell + gap / 2f, oy + r * cell + gap / 2f),",
    "Offset(ox + c * cell + gap / 2f, oy + (rows - 1 - r) * cell + gap / 2f),",
    "Live grid bottom-up: cells"
)
_zl_feature_patch(
    _zl_fix_live_key,
    "            val (r, c) = cellOf(nextIdx, cols, zigzag)\n",
    "            val (r0, c) = cellOf(nextIdx, cols, zigzag)\n            val r = rows - 1 - r0\n",
    "Live grid bottom-up: next-cell marker"
)
_zl_feature_patch(
    _zl_fix_live_key,
    "        selected?.let { (r, c) ->\n            drawRect(Color.Black, Offset(ox",
    "        selected?.let { (r0, c) ->\n            val r = rows - 1 - r0\n            drawRect(Color.Black, Offset(ox",
    "Live grid bottom-up: selected marker"
)
print(">> Live grid now fills bottom-to-top.")
_zl_feature_patch(
    _zl_fix_live_key,
    "cellOf(nextIdx, cols, zigzag)",
    "cellOf(nextIdx, rows, cols, zigzag)",
    "Live grid vertical order: next-cell marker"
)
print(">> Live grid order is now vertical (up, then down).")


# ==============================================================================
# BLE: automatic characteristic detection (for BLE devices whose UUIDs are unknown, e.g. Conrad GR3D)
# and Conrad/GR3D name hints in the device list.
# ==============================================================================
_zl_ble_key = "app/src/main/java/io/mycompany/gradiometer/bluetooth/BleGattTransport.kt"
_zl_feature_patch(
    _zl_ble_key,
    "                    val service = g.getService(serviceUuid)\n"
    "                    val readCh = service?.getCharacteristic(readCharacteristicUuid)\n"
    "                    val writeCh = service?.getCharacteristic(writeCharacteristicUuid)\n",
    "                    val service = g.getService(serviceUuid)\n"
    "                    val exactRead = service?.getCharacteristic(readCharacteristicUuid)\n"
    "                    val exactWrite = service?.getCharacteristic(writeCharacteristicUuid)\n"
    "                    val notifyMask = BluetoothGattCharacteristic.PROPERTY_NOTIFY or BluetoothGattCharacteristic.PROPERTY_INDICATE\n"
    "                    val writeMask = BluetoothGattCharacteristic.PROPERTY_WRITE or BluetoothGattCharacteristic.PROPERTY_WRITE_NO_RESPONSE\n"
    "                    // اكتشاف تلقائي: إن لم تُطابق UUID المدخلة نستعمل أول خاصية إشعار/كتابة في الخدمات غير القياسية\n"
    "                    val candidates = if (exactRead != null && exactWrite != null) emptyList() else\n"
    "                        g.services\n"
    "                            .filter { s -> val u = s.uuid.toString().lowercase(); listOf(\"00001800\", \"00001801\", \"0000180a\", \"0000180f\").none { u.startsWith(it) } }\n"
    "                            .flatMap { s -> s.characteristics }\n"
    "                    val readCh = exactRead ?: candidates.firstOrNull { (it.properties and notifyMask) != 0 }\n"
    "                    val writeCh = exactWrite ?: candidates.firstOrNull { (it.properties and writeMask) != 0 } ?: readCh\n",
    "BLE: automatic characteristic detection"
)
_zl_feature_patch(
    "app/src/main/java/io/mycompany/gradiometer/bluetooth/BluetoothControlViewModel.kt",
    "                name.contains(\"Gradiometer\", ignoreCase = true)\n}",
    "                name.contains(\"Gradiometer\", ignoreCase = true) ||\n"
    "                name.contains(\"GR3D\", ignoreCase = true) ||\n"
    "                name.contains(\"Conrad\", ignoreCase = true)\n}",
    "Device list: Conrad/GR3D name hints"
)
print(">> BLE auto-detect and Conrad/GR3D hints processed.")


# ==============================================================================
# Raw data monitor (diagnostics): shows the exact bytes/text the device sends (hex + text),
# the BLE services/characteristics, and the notification-enable result.
# Card is at the end of the connection section in Live search -> Settings.
# ==============================================================================
FILES[_ZL_PKG + "bluetooth/RawMonitor.kt"] = r'''package io.mycompany.gradiometer.bluetooth

import android.bluetooth.BluetoothGattCharacteristic
import android.bluetooth.BluetoothGattService
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Card
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalClipboardManager
import androidx.compose.ui.platform.LocalLayoutDirection
import androidx.compose.ui.text.AnnotatedString
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.LayoutDirection
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale

/** سجل مؤقت (آخر 150 سطراً) لما يصل فعلاً من الجهاز، لأغراض التشخيص فقط. */
object RawMonitor {
    private const val MAX = 150
    private val lock = Any()
    private val items = ArrayList<String>()
    private val fmt = SimpleDateFormat("HH:mm:ss.SSS", Locale.US)
    private val _lines = MutableStateFlow<List<String>>(emptyList())
    val lines: StateFlow<List<String>> = _lines.asStateFlow()

    /** true عندما يكون المتصل جهاز Conrad GR-3 (قناة واحدة = قراءة الفرق) */
    val conradActive = MutableStateFlow(false)

    /** نوع الجهاز كما يعلنه الجهاز نفسه: "GRAD" أو "MAG" (سطر TYPE=GRAD أو TYPE=MAG) */
    val deviceType = MutableStateFlow<String?>(null)

    /** يلتقط سطر TYPE=... ويرجع true إن كان السطر تعريفاً (فلا يُعامل كقراءة). */
    fun consumeTypeLine(line: String): Boolean {
        val t = line.trim().uppercase().replace(" ", "")
        if (!t.startsWith("TYPE=") && !t.startsWith("TYPE:")) return false
        val v = t.substring(5)
        if (v.startsWith("GRAD")) deviceType.value = "GRAD"
        else if (v.startsWith("MAG")) deviceType.value = "MAG"
        note("نوع الجهاز المعلَن: " + v)
        return true
    }

    private fun push(text: String) {
        synchronized(lock) {
            items.add(fmt.format(Date()) + "  " + text)
            while (items.size > MAX) items.removeAt(0)
            _lines.value = items.toList()
        }
    }

    /** حزمة بيانات خام: عدد البايتات + HEX + النص (النقطة = حرف غير مطبوع) */
    fun addBytes(source: String, bytes: ByteArray) {
        val hex = bytes.take(40).joinToString(" ") { "%02X".format(it) } + (if (bytes.size > 40) " ..." else "")
        val text = String(bytes, Charsets.ISO_8859_1).take(60)
            .map { if (it.code in 32..126) it else '.' }.joinToString("")
        push(source + " (" + bytes.size + "B)  " + hex + "  |  " + text)
    }

    fun addText(source: String, line: String) = push((source + "  " + line).take(200))

    fun note(text: String) = push(text)

    fun clear() {
        synchronized(lock) {
            items.clear()
            _lines.value = emptyList()
        }
    }

    private fun props(p: Int): String {
        val out = ArrayList<String>()
        if ((p and BluetoothGattCharacteristic.PROPERTY_READ) != 0) out.add("Read")
        if ((p and BluetoothGattCharacteristic.PROPERTY_WRITE) != 0) out.add("Write")
        if ((p and BluetoothGattCharacteristic.PROPERTY_WRITE_NO_RESPONSE) != 0) out.add("WriteNoResp")
        if ((p and BluetoothGattCharacteristic.PROPERTY_NOTIFY) != 0) out.add("Notify")
        if ((p and BluetoothGattCharacteristic.PROPERTY_INDICATE) != 0) out.add("Indicate")
        return out.joinToString("/")
    }

    /** كل الخدمات والخصائص التي يعرضها الجهاز (بديل nRF Connect). */
    fun dumpServices(services: List<BluetoothGattService>) {
        note("--- خدمات BLE: " + services.size + " ---")
        for (s in services) {
            note("SERVICE " + s.uuid.toString().uppercase())
            for (c in s.characteristics) {
                note("   CHAR " + c.uuid.toString().uppercase() + "  [" + props(c.properties) + "]")
            }
        }
    }
}

/** بطاقة عرض النص الخام (تظهر في إعدادات البحث الحي تحت الاتصال بالجهاز). */
@Suppress("DEPRECATION")
@Composable
fun RawMonitorCard(modifier: Modifier = Modifier) {
    val lines by RawMonitor.lines.collectAsStateWithLifecycle()
    val clip = LocalClipboardManager.current
    var paused by remember { mutableStateOf(false) }
    var frozen by remember { mutableStateOf<List<String>>(emptyList()) }
    val shown = if (paused) frozen else lines

    Card(modifier.fillMaxWidth()) {
        Column(Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            Text("📟 النص الخام من الجهاز", style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.SemiBold)
            Text(
                "اتصل بالجهاز وانتظر. يعرض هذا السجل ما يصل فعلاً: عدد البايتات، HEX، والنص، مع خدمات BLE ونتيجة تفعيل الإشعارات.",
                style = MaterialTheme.typography.bodySmall,
                color = MaterialTheme.colorScheme.onSurfaceVariant
            )
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                OutlinedButton(onClick = {
                    if (!paused) frozen = lines
                    paused = !paused
                }) { Text(if (paused) "▶ متابعة" else "⏸ إيقاف") }
                OutlinedButton(onClick = { clip.setText(AnnotatedString(shown.joinToString("\n"))) }) { Text("نسخ") }
                OutlinedButton(onClick = { RawMonitor.clear(); frozen = emptyList() }) { Text("مسح") }
            }
            Text("عدد الأسطر: " + shown.size, style = MaterialTheme.typography.labelMedium)
            CompositionLocalProvider(LocalLayoutDirection provides LayoutDirection.Ltr) {
                Box(Modifier.fillMaxWidth().heightIn(max = 320.dp).verticalScroll(rememberScrollState())) {
                    Text(
                        if (shown.isEmpty()) "(لا توجد بيانات بعد)" else shown.takeLast(80).asReversed().joinToString("\n"),
                        fontFamily = FontFamily.Monospace,
                        fontSize = 11.sp
                    )
                }
            }
        }
    }
}
'''

_zl_feature_patch(
    "app/src/main/java/io/mycompany/gradiometer/bluetooth/LiveSearchScreen.kt",
    "            BluetoothDevicesPanel(btVm, btUi)\n",
    "            BluetoothDevicesPanel(btVm, btUi)\n            RawMonitorCard()\n",
    "Raw monitor: card in live settings"
)
_zl_feature_patch(
    _zl_ble_key,
    r'''                    val service = g.getService(serviceUuid)
                    val exactRead''',
    r'''                    RawMonitor.dumpServices(g.services)
                    val service = g.getService(serviceUuid)
                    val exactRead''',
    "Raw monitor: BLE services dump"
)
_zl_feature_patch(
    _ZL_PKG + "bluetooth/BluetoothService.kt",
    r'''                    val line = reader.readLine() ?: break
''',
    r'''                    val line = reader.readLine() ?: break
                    RawMonitor.addText("SPP", line)
''',
    "Raw monitor: Classic SPP lines"
)
print(">> Raw data monitor added.")


# ==============================================================================
# Reliable live -> data-page transfer.
#  * The transfer now lives in MainActivity (always composed), not in the live screen, so it happens
#    the moment a search finishes, whichever tab is open, and always to the page of the mode that
#    finished (gradiometer or magnetometer).
#  * Data pages fall back to S1 when the transferred survey has no S2 (otherwise the picture stayed blank).
# ==============================================================================
_zl_main_key = "app/src/main/java/io/mycompany/gradiometer/MainActivity.kt"
_zl_gs_key = "app/src/main/java/io/mycompany/gradiometer/bluetooth/GridScanScreen.kt"

_zl_feature_patch(
    _zl_main_key,
    "import androidx.compose.runtime.LaunchedEffect\n",
    "import androidx.compose.runtime.LaunchedEffect\n"
    "import io.mycompany.gradiometer.bluetooth.GridConfig\n"
    "import io.mycompany.gradiometer.bluetooth.LivePhase\n"
    "import io.mycompany.gradiometer.bluetooth.SurveyStore\n"
    "import kotlinx.coroutines.Dispatchers\n"
    "import kotlinx.coroutines.flow.distinctUntilChanged\n"
    "import kotlinx.coroutines.flow.map\n"
    "import kotlinx.coroutines.launch\n"
    "import kotlinx.coroutines.withContext\n",
    "MainActivity: transfer imports"
)

_zl_feature_patch(
    _zl_main_key,
    "                        liveMagVm.setDeviceButtonEnabled(liveMode == LiveMode.MAGNETOMETER)\n                    }\n",
    "                        liveMagVm.setDeviceButtonEnabled(liveMode == LiveMode.MAGNETOMETER)\n"
    "                    }\n\n"
    "                    // نقل نتائج البحث الحي عند انتهائه (يعمل مهما كان التبويب المفتوح)\n"
    "                    LaunchedEffect(liveGradVm, liveMagVm) {\n"
    "                        suspend fun transferFinished(vm: LiveGridViewModel, isGrad: Boolean) {\n"
    "                            val g = vm.ui.value\n"
    "                            if (g.phase != LivePhase.Finished) return\n"
    "                            val rows = g.rows\n"
    "                            val cols = g.cols\n"
    "                            val toRows = { flat: FloatArray ->\n"
    "                                List(rows) { r -> FloatArray(cols) { c -> flat.getOrElse(r * cols + c) { Float.NaN } } }\n"
    "                            }\n"
    "                            val cfg = GridConfig(\n"
    "                                lines = rows, pointsPerLine = cols,\n"
    "                                lineLengthM = g.lineLengthM, lineSpacingM = g.lineSpacingM, zigzag = g.zigzag\n"
    "                            )\n"
    "                            val s1Rows = toRows(g.s1)\n"
    "                            val s2Rows = toRows(g.s2)\n"
    "                            val saved = try {\n"
    "                                withContext(Dispatchers.IO) {\n"
    "                                    val name = \"مسح حي \" + java.text.SimpleDateFormat(\"yyyy-MM-dd HH:mm\", java.util.Locale.US).format(java.util.Date())\n"
    "                                    SurveyStore.save(applicationContext, if (isGrad) \"gradiometer\" else \"magnetometer\", name, cfg, s1Rows, s2Rows)\n"
    "                                }\n"
    "                            } catch (_: Exception) { null }\n"
    "                            if (isGrad) gradiometerVm.loadSaved(cfg, s1Rows, s2Rows)\n"
    "                            else magnetometerVm.loadSaved(cfg, s1Rows, s2Rows)\n"
    "                            Toast.makeText(\n"
    "                                applicationContext,\n"
    "                                getString(if (isGrad) R.string.live_transferred_to_gradiometer else R.string.live_transferred_to_magnetometer) +\n"
    "                                    (if (saved != null) \"\" else \" (تعذّر حفظ النسخة التلقائية)\"),\n"
    "                                Toast.LENGTH_LONG\n"
    "                            ).show()\n"
    "                            if (tab == 0) tab = if (isGrad) 1 else 2\n"
    "                            vm.reset()\n"
    "                        }\n"
    "                        launch {\n"
    "                            liveGradVm.ui.map { it.phase }.distinctUntilChanged()\n"
    "                                .collect { if (it == LivePhase.Finished) transferFinished(liveGradVm, true) }\n"
    "                        }\n"
    "                        launch {\n"
    "                            liveMagVm.ui.map { it.phase }.distinctUntilChanged()\n"
    "                                .collect { if (it == LivePhase.Finished) transferFinished(liveMagVm, false) }\n"
    "                        }\n"
    "                    }\n",
    "MainActivity: always-on live transfer"
)

# the live screen no longer transfers by itself (MainActivity does it)
_zl_feature_patch(
    "app/src/main/java/io/mycompany/gradiometer/bluetooth/LiveSearchScreen.kt",
    "    var transferred by rememberSaveable { mutableStateOf(false) }\n    LaunchedEffect(g.phase) {\n"
    "        if (g.phase == LivePhase.Finished && !transferred && onTransfer != null) {\n",
    "    var transferred by rememberSaveable { mutableStateOf(false) }\n    val hostHandlesTransfer = true // MainActivity ينقل النتائج\n    LaunchedEffect(g.phase) {\n"
    "        if (!hostHandlesTransfer && g.phase == LivePhase.Finished && !transferred && onTransfer != null) {\n",
    "Live screen: defer transfer to MainActivity"
)

_zl_feature_patch(
    _zl_gs_key,
    "    val source = fixedSource ?: sourceChoice\n",
    "    // إن لم يحوِ المسح حساساً ثانياً (جهاز بقناة واحدة) نعرض الحساس 1 كي لا تبقى الصورة فارغة\n"
    "    val hasS2Data = ui.s2.any { row -> row.any { it.isFinite() } }\n"
    "    val source = when {\n"
    "        ui.s1.isNotEmpty() && !hasS2Data && (fixedSource ?: sourceChoice) != FieldSource.S1 -> FieldSource.S1\n"
    "        else -> fixedSource ?: sourceChoice\n"
    "    }\n",
    "Data pages: fall back to S1 when no S2 data"
)
print(">> Reliable live transfer patch processed.")


# ==============================================================================
# Two-sensor BLE devices (e.g. Conrad GR3D):
#  * Sensors that arrive on SEPARATE BLE characteristics are now merged into one reading (S1,S2).
#  * Parser accepts labelled values ("S1:12,S2:34", "a=1;b=2") and the "|" separator.
# ==============================================================================
_zl_ble2_key = "app/src/main/java/io/mycompany/gradiometer/bluetooth/BleGattTransport.kt"
_zl_svc_key = "app/src/main/java/io/mycompany/gradiometer/bluetooth/BluetoothService.kt"

_zl_feature_patch(
    _zl_ble2_key,
    "    private val pending = StringBuilder()\n",
    "    private val pending = StringBuilder()\n"
    "    private val buffers = HashMap<UUID, StringBuilder>()\n"
    "    private val lastLines = HashMap<UUID, String>()\n"
    "    private var notifyOrder: List<UUID> = emptyList()\n"
    "    private val descriptorQueue = ArrayDeque<BluetoothGattDescriptor>()\n",
    "BLE: per-characteristic state"
)

_zl_t = FILES[_zl_ble2_key]
_zl_a = _zl_t.find("                    characteristic = writeCh\n")
_zl_m = "                    if (continuation.isActive) continuation.resume(Result.success(Unit))\n"
_zl_b = _zl_t.find(_zl_m, _zl_a) if _zl_a >= 0 else -1
if _zl_a < 0 or _zl_b < 0:
    print(">> [WARNING] BLE multi-notify block: anchor not found, skipped.")
else:
    _zl_new = r'''                    characteristic = writeCh
                    // اشتراك في كل خصائص الإشعار (حساس لكل خاصية) ثم دمج قراءاتها في قراءة واحدة
                    val notifyChars: List<BluetoothGattCharacteristic> =
                        if (exactRead != null) listOf(exactRead)
                        else candidates.filter { (it.properties and notifyMask) != 0 }.ifEmpty { listOf(readCh) }
                    notifyOrder = notifyChars.map { it.uuid }
                    lastLines.clear(); buffers.clear(); descriptorQueue.clear()
                    var needRead = true
                    for (nc in notifyChars) {
                        if ((nc.properties and notifyMask) == 0) continue
                        needRead = false
                        g.setCharacteristicNotification(nc, true)
                        val descriptor = nc.getDescriptor(UUID.fromString("00002902-0000-1000-8000-00805F9B34FB"))
                        if (descriptor != null) {
                            descriptor.value = if ((nc.properties and BluetoothGattCharacteristic.PROPERTY_INDICATE) != 0)
                                BluetoothGattDescriptor.ENABLE_INDICATION_VALUE else BluetoothGattDescriptor.ENABLE_NOTIFICATION_VALUE
                            descriptorQueue.addLast(descriptor)
                        }
                    }
                    if (needRead && (readCh.properties and BluetoothGattCharacteristic.PROPERTY_READ) != 0) g.readCharacteristic(readCh)
                    descriptorQueue.removeFirstOrNull()?.let { g.writeDescriptor(it) }
'''
    FILES[_zl_ble2_key] = _zl_t[:_zl_a] + _zl_new + _zl_t[_zl_b:]
    print(">> [OK] BLE: subscribe to all notify characteristics: applied.")

_zl_feature_patch(_zl_ble2_key,
    "if (status == BluetoothGatt.GATT_SUCCESS) ch.value?.let { consume(it) }",
    "if (status == BluetoothGatt.GATT_SUCCESS) ch.value?.let { consume(ch.uuid, it) }",
    "BLE: read callback uuid")
_zl_feature_patch(_zl_ble2_key,
    "if (status == BluetoothGatt.GATT_SUCCESS) consume(value)",
    "if (status == BluetoothGatt.GATT_SUCCESS) consume(ch.uuid, value)",
    "BLE: read callback(2) uuid")
_zl_feature_patch(_zl_ble2_key,
    "                    ch.value?.let { consume(it) }\n",
    "                    ch.value?.let { consume(ch.uuid, it) }\n",
    "BLE: changed callback uuid")
_zl_feature_patch(_zl_ble2_key,
    "                    consume(value)\n                }\n            }\n            try {\n",
    "                    consume(ch.uuid, value)\n                }\n\n"
    "                override fun onDescriptorWrite(g: BluetoothGatt, descriptor: BluetoothGattDescriptor, status: Int) {\n"
    "                    descriptorQueue.removeFirstOrNull()?.let { g.writeDescriptor(it) }\n"
    "                }\n            }\n            try {\n",
    "BLE: descriptor write queue")

_zl_t = FILES[_zl_ble2_key]
_zl_a = _zl_t.find("    @Synchronized private fun consume(bytes: ByteArray) {\n")
_zl_b = _zl_t.find("    @Suppress(\"DEPRECATION\")\n    fun send", _zl_a) if _zl_a >= 0 else -1
if _zl_a < 0 or _zl_b < 0:
    print(">> [WARNING] BLE consume(): anchor not found, skipped.")
else:
    _zl_cons = r'''    @Synchronized private fun consume(uuid: UUID, bytes: ByteArray) {
        val buf = buffers.getOrPut(uuid) { StringBuilder() }
        bytes.toString(Charsets.UTF_8).forEach { c ->
            if (c == '\n') {
                val line = buf.toString().trim()
                buf.clear()
                if (line.isNotEmpty()) handleLine(uuid, line)
            } else if (c != '\r' && buf.length < 4096) buf.append(c)
        }
    }

    /** يدمج أسطر الخصائص المتعددة (كل حساس على خاصية) بترتيب ثابت في سطر واحد: v1,v2,... */
    private fun handleLine(uuid: UUID, line: String) {
        if (notifyOrder.size <= 1 || BluetoothService.parseEvent(line) != null) { onLine(line); return }
        if (BluetoothService.parseLine(line) == null) return // خاصية ليست بيانات (حالة/بطارية...) تُتجاهل
        lastLines[uuid] = line.replace(Regex("^\\s*[A-Za-z][A-Za-z0-9_]{0,2}\\s*[:=]\\s*"), "")
        val present = notifyOrder.mapNotNull { lastLines[it] }
        onLine(present.joinToString(","))
    }

'''
    FILES[_zl_ble2_key] = _zl_t[:_zl_a] + _zl_cons + _zl_t[_zl_b:]
    print(">> [OK] BLE: merged multi-characteristic lines: applied.")

_zl_feature_patch(_zl_ble2_key,
    "synchronized(this) { pending.clear() }",
    "synchronized(this) { pending.clear(); buffers.clear(); lastLines.clear(); notifyOrder = emptyList() }",
    "BLE: close() resets buffers")

_zl_feature_patch(_zl_svc_key,
    "if (colon in 0..3) line = line.substring(colon + 1).trim()",
    "if (colon in 0..3 && line.substring(0, colon).none { it == ',' || it == ';' || it == ' ' || it == '\\t' || it == '|' }) line = line.substring(colon + 1).trim()",
    "Parser: safer label prefix strip")
_zl_feature_patch(_zl_svc_key,
    "val parts = line.split(',', ';', ' ', '\\t')",
    "val parts = line.split(',', ';', ' ', '\\t', '|')",
    "Parser: '|' separator")
_zl_feature_patch(_zl_svc_key,
    "out[i] = parts[i].toDoubleOrNull() ?: return null",
    "out[i] = parts[i].toDoubleOrNull() ?: parts[i].substringAfterLast(':').substringAfterLast('=').toDoubleOrNull() ?: return null",
    "Parser: labelled values (S1:12,S2:34)")
print(">> Two-sensor BLE patch processed.")
_zl_feature_patch(
    _zl_ble_key,
    r'''    @Synchronized private fun consume(uuid: UUID, bytes: ByteArray) {
''',
    r'''    @Synchronized private fun consume(uuid: UUID, bytes: ByteArray) {
        RawMonitor.addBytes(uuid.toString().substring(4, 8).uppercase(), bytes)
''',
    "Raw monitor: BLE bytes"
)
_zl_feature_patch(
    _zl_ble_key,
    r'''                override fun onDescriptorWrite(g: BluetoothGatt, descriptor: BluetoothGattDescriptor, status: Int) {
''',
    r'''                override fun onDescriptorWrite(g: BluetoothGatt, descriptor: BluetoothGattDescriptor, status: Int) {
                    RawMonitor.note("تفعيل الإشعارات " + descriptor.characteristic.uuid.toString().substring(4, 8).uppercase() + " status=" + status + (if (status == 0) " (نجح)" else " (فشل)"))
''',
    "Raw monitor: descriptor write result"
)

# ==============================================================================
# Conrad GR-3 / GR-3 Plus (Nordic UART): the device sends nothing by itself. The original Conrad app
# writes the ASCII letter "S" to 6E400002 every ~100-220ms; the device answers with an integer 0..4095 on
# 6E400003 (no newline). Here we do the same polling and treat each notification as one complete reading.
# ==============================================================================
_zl_feature_patch(
    _zl_ble_key,
    "import android.os.Build\n",
    "import android.os.Build\nimport android.os.Handler\nimport android.os.Looper\n",
    "Conrad: imports"
)
_zl_feature_patch(
    _zl_ble_key,
    "    private val descriptorQueue = ArrayDeque<BluetoothGattDescriptor>()\n",
    r'''    private val descriptorQueue = ArrayDeque<BluetoothGattDescriptor>()
    // Conrad GR-3: يرد برقم عند إرسال الحرف S فقط (استطلاع دوري)
    private var conradMode = false
    private val pollHandler = Handler(Looper.getMainLooper())
    private val pollRunnable = object : Runnable {
        override fun run() {
            if (conradMode && gatt != null) {
                send("S")
                pollHandler.postDelayed(this, 150)
            }
        }
    }
''',
    "Conrad: polling fields"
)
_zl_feature_patch(
    _zl_ble_key,
    "                    val exactRead = service?.getCharacteristic(readCharacteristicUuid)\n",
    r'''                    val conradService = g.getService(UUID.fromString("6E400001-B5A3-F393-E0A9-E50E24DCCA9E"))
                    val conradTx = conradService?.getCharacteristic(UUID.fromString("6E400002-B5A3-F393-E0A9-E50E24DCCA9E"))
                    val conradRx = conradService?.getCharacteristic(UUID.fromString("6E400003-B5A3-F393-E0A9-E50E24DCCA9E"))
                    val exactRead = service?.getCharacteristic(readCharacteristicUuid)
''',
    "Conrad: detect Nordic UART"
)
_zl_feature_patch(
    _zl_ble_key,
    "                    val readCh = exactRead ?: candidates.firstOrNull",
    "                    val readCh = exactRead ?: conradRx ?: candidates.firstOrNull",
    "Conrad: read characteristic"
)
_zl_feature_patch(
    _zl_ble_key,
    "                    val writeCh = exactWrite ?: candidates.firstOrNull",
    "                    val writeCh = exactWrite ?: conradTx ?: candidates.firstOrNull",
    "Conrad: write characteristic"
)
_zl_feature_patch(
    _zl_ble_key,
    "                        if (exactRead != null) listOf(exactRead)\n",
    "                        if (exactRead != null) listOf(exactRead)\n                        else if (conradRx != null) listOf(conradRx)\n",
    "Conrad: notify characteristic"
)
_zl_feature_patch(
    _zl_ble_key,
    r'''                    descriptorQueue.removeFirstOrNull()?.let { g.writeDescriptor(it) }
                    if (continuation.isActive) continuation.resume(Result.success(Unit))''',
    r'''                    descriptorQueue.removeFirstOrNull()?.let { g.writeDescriptor(it) }
                    conradMode = exactRead == null && conradRx != null && conradTx != null
                    pollHandler.removeCallbacks(pollRunnable)
                    if (conradMode) {
                        RawMonitor.note("وضع Conrad GR-3: يرسل التطبيق الحرف S كل 150ms")
                        pollHandler.postDelayed(pollRunnable, 700)
                    }
                    if (continuation.isActive) continuation.resume(Result.success(Unit))''',
    "Conrad: start polling"
)
_zl_feature_patch(
    _zl_ble_key,
    "        RawMonitor.addBytes(uuid.toString().substring(4, 8).uppercase(), bytes)\n",
    r'''        RawMonitor.addBytes(uuid.toString().substring(4, 8).uppercase(), bytes)
        if (conradMode) {
            // الرد رقم بدون سطر جديد (0..4095)؛ كل إشعار = قراءة كاملة
            val t = bytes.toString(Charsets.UTF_8).trim()
            if (t.isNotEmpty() && t != "0.00") handleLine(uuid, t)
            return
        }
''',
    "Conrad: each notification is a reading"
)
_zl_feature_patch(
    _zl_ble_key,
    "    fun close() {\n        stopScan()\n",
    "    fun close() {\n        stopScan()\n        conradMode = false\n        pollHandler.removeCallbacks(pollRunnable)\n",
    "Conrad: stop polling"
)

# --- Conrad single channel = gradient (S1-S2) in gradiometer mode, S1 only in magnetometer mode ---
_zl_feature_patch(
    _zl_ble_key,
    "                    conradMode = exactRead == null && conradRx != null && conradTx != null\n",
    "                    conradMode = exactRead == null && conradRx != null && conradTx != null\n                    RawMonitor.conradActive.value = conradMode\n",
    "Conrad: flag on"
)
_zl_feature_patch(
    _zl_ble_key,
    "    fun close() {\n        stopScan()\n        conradMode = false\n",
    "    fun close() {\n        stopScan()\n        conradMode = false\n        RawMonitor.conradActive.value = false\n",
    "Conrad: flag off"
)
_zl_feature_patch(
    "app/src/main/java/io/mycompany/gradiometer/bluetooth/LiveGridViewModel.kt",
    "    @Volatile private var deviceButtonEnabled = true\n",
    "    @Volatile private var deviceButtonEnabled = true\n    /** جهاز بقناة واحدة (Conrad) في وضع الجراديومتر: القيمة هي الفرق نفسه، فنخزّن S2 = 0 ليصبح S1−S2 = القيمة */\n    @Volatile var singleIsGradient = false\n",
    "Conrad: VM flag"
)
_zl_feature_patch(
    "app/src/main/java/io/mycompany/gradiometer/bluetooth/LiveGridViewModel.kt",
    "        val v2 = if (n2 > 0) (sum2 / n2 * VALUE_SCALE).toFloat() else Float.NaN\n",
    "        val v2 = if (n2 > 0) (sum2 / n2 * VALUE_SCALE).toFloat() else if (singleIsGradient) 0f else Float.NaN\n",
    "Conrad: VM s2 = 0"
)
_zl_feature_patch(
    "app/src/main/java/io/mycompany/gradiometer/bluetooth/LiveSearchScreen.kt",
    "    var sourceChoice by rememberSaveable { mutableStateOf(FieldSource.Gradient) }\n",
    '''    val conradActive by RawMonitor.conradActive.collectAsStateWithLifecycle()
    val singleIsDiff = conradActive && mode == LiveMode.GRADIOMETER
    androidx.compose.runtime.SideEffect { gridVm.singleIsGradient = singleIsDiff }
    var sourceChoice by rememberSaveable { mutableStateOf(FieldSource.Gradient) }
''',
    "Conrad: UI flags"
)
_zl_feature_patch(
    "app/src/main/java/io/mycompany/gradiometer/bluetooth/LiveSearchScreen.kt",
    "    val source = when {\n        sourceChoice == FieldSource.Gradient &&",
    "    val source = when {\n        singleIsDiff -> FieldSource.Gradient\n        mode == LiveMode.MAGNETOMETER -> FieldSource.S1\n        sourceChoice == FieldSource.Gradient &&",
    "Conrad: source selection"
)
_zl_feature_patch(
    "app/src/main/java/io/mycompany/gradiometer/bluetooth/LiveSearchScreen.kt",
    '''    val v1: Float? = if (recorded) g.lastS1 else live1
    val v2: Float? = if (recorded && g.lastS2.isFinite()) g.lastS2 else if (recorded) null else live2
    val vd: Float? = if (v1 != null && v2 != null) v1 - v2 else null''',
    '''    val v1: Float? = if (singleIsDiff) null else if (recorded) g.lastS1 else live1
    val v2: Float? = if (singleIsDiff) null else if (recorded && g.lastS2.isFinite()) g.lastS2 else if (recorded) null else live2
    val vd: Float? = if (singleIsDiff) (if (recorded) g.lastS1 else live1) else if (v1 != null && v2 != null) v1 - v2 else null''',
    "Conrad: displayed values"
)
_zl_feature_patch(
    "app/src/main/java/io/mycompany/gradiometer/bluetooth/LiveSearchScreen.kt",
    '            SensorTile("S1", v1,',
    '            if (!singleIsDiff) SensorTile("S1", v1,',
    "Conrad: S1 tile"
)
_zl_feature_patch(
    "app/src/main/java/io/mycompany/gradiometer/bluetooth/LiveSearchScreen.kt",
    '            SensorTile("S2", v2,',
    '            if (!singleIsDiff && mode != LiveMode.MAGNETOMETER) SensorTile("S2", v2,',
    "Conrad: S2 tile"
)
_zl_feature_patch(
    "app/src/main/java/io/mycompany/gradiometer/bluetooth/LiveSearchScreen.kt",
    '            SensorTile("S1\u2212S2", vd,',
    '            if (mode != LiveMode.MAGNETOMETER) SensorTile("S1\u2212S2", vd,',
    "Conrad: S1-S2 tile"
)
_zl_feature_patch(
    "app/src/main/java/io/mycompany/gradiometer/bluetooth/LiveSearchScreen.kt",
    '''                label = { Text("\U0001F9ED ماغنومتر") }
            )
        }
''',
    '''                label = { Text("\U0001F9ED ماغنومتر") }
            )
        }
        if (conradActive) {
            Text(
                if (mode == LiveMode.GRADIOMETER) "كونراد GR-3: قراءة واحدة تُعرض كـ S1−S2" else "كونراد GR-3: قراءة واحدة تُعرض كـ S1",
                style = MaterialTheme.typography.bodySmall,
                color = MaterialTheme.colorScheme.onSurfaceVariant
            )
        }
''',
    "Conrad: device label"
)

# --- Auto mode: TYPE=GRAD / TYPE=MAG line from the device, else Conrad = gradiometer, else count of values ---
_zl_feature_patch(
    _ZL_PKG + "bluetooth/BluetoothService.kt",
    "    private fun emitIncomingLine(line: String) {\n",
    "    private fun emitIncomingLine(line: String) {\n        if (RawMonitor.consumeTypeLine(line)) return\n",
    "Auto mode: BLE TYPE line"
)
_zl_feature_patch(
    _ZL_PKG + "bluetooth/BluetoothService.kt",
    "                    RawMonitor.addText(\"SPP\", line)\n",
    "                    RawMonitor.addText(\"SPP\", line)\n                    if (RawMonitor.consumeTypeLine(line)) continue\n",
    "Auto mode: SPP TYPE line"
)
_zl_feature_patch(
    "app/src/main/java/io/mycompany/gradiometer/bluetooth/LiveSearchScreen.kt",
    "    androidx.compose.runtime.SideEffect { gridVm.singleIsGradient = singleIsDiff }\n",
    '''    androidx.compose.runtime.SideEffect { gridVm.singleIsGradient = singleIsDiff }
    // اختيار الوضع تلقائياً: سطر TYPE= من الجهاز، ثم كونراد، ثم عدد الأرقام في القراءة. الأزرار تبقى يدوية بعد ذلك.
    val devType by RawMonitor.deviceType.collectAsStateWithLifecycle()
    val isConn = btUi.connection is BtState.Connected
    val nVals = btUi.lastReading?.values?.size ?: 0
    val detectedMode: LiveMode? = when {
        devType == "GRAD" -> LiveMode.GRADIOMETER
        devType == "MAG" -> LiveMode.MAGNETOMETER
        conradActive -> LiveMode.GRADIOMETER
        isConn && nVals >= 2 -> LiveMode.GRADIOMETER
        isConn && nVals == 1 -> LiveMode.MAGNETOMETER
        else -> null
    }
    LaunchedEffect(isConn) { if (!isConn) RawMonitor.deviceType.value = null }
    LaunchedEffect(detectedMode) {
        if (detectedMode != null && detectedMode != mode && g.phase == LivePhase.Idle) onModeChange(detectedMode)
    }
''',
    "Auto mode: detection"
)
print(">> Conrad GR-3 polling added.")
print(">> Raw monitor BLE hooks added.")



# Metal detector page: live color signal from the shared Bluetooth Classic stream.
_FILES_METAL_KEY = _ZL_PKG + "bluetooth/MetalDetectorScreen.kt"
FILES[_FILES_METAL_KEY] = r'''package io.mycompany.gradiometer.bluetooth

import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Card
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.unit.dp
import java.util.Locale

@Composable
fun MetalDetectorScreen(readings: List<GradiometerReading>, connection: BtState, modifier: Modifier = Modifier) {
    val latest = readings.lastOrNull()?.values?.firstOrNull()
    val values = readings.takeLast(100).mapNotNull { it.values.firstOrNull()?.toFloat() }
    val amplitude = (latest ?: 0.0).toFloat()
    val normalized = (kotlin.math.abs(amplitude) / 1000f).coerceIn(0f, 1f)
    val signalColor = when {
        normalized < 0.20f -> Color(0xFF2196F3)
        normalized < 0.45f -> Color(0xFF00C853)
        normalized < 0.70f -> Color(0xFFFFEB3B)
        else -> Color(0xFFFF5722)
    }
    Column(modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
        Text("كاشف المعادن • Meta Détecteur", style = MaterialTheme.typography.titleLarge)
        Text(when (connection) {
            is BtState.Connected -> "متصل: ${connection.deviceName}"
            BtState.Connecting -> "جارٍ الاتصال…"
            is BtState.Error -> "خطأ: ${connection.message}"
            else -> "غير متصل — اتصل من تبويب البحث الحي"
        }, style = MaterialTheme.typography.bodyMedium)
        Card(Modifier.fillMaxWidth()) {
            Column(Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                Text("مؤشر الإشارة / Signal")
                Box(Modifier.fillMaxWidth().height(110.dp).clip(RoundedCornerShape(12.dp)).background(signalColor), contentAlignment = Alignment.Center) {
                    Text(latest?.let { String.format(Locale.US, "%.2f", it) } ?: "—", style = MaterialTheme.typography.headlineLarge, color = Color.Black)
                }
                Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(5.dp)) {
                    listOf(Color(0xFF2196F3), Color(0xFF00C853), Color(0xFFFFEB3B), Color(0xFFFF9800), Color(0xFFFF5722)).forEach { c ->
                        Box(Modifier.weight(1f).height(14.dp).clip(RoundedCornerShape(3.dp)).background(c))
                    }
                }
                Text("أزرق: ضعيف • أخضر: متوسط • أصفر/أحمر: قوي", style = MaterialTheme.typography.bodySmall)
            }
        }
        Card(Modifier.fillMaxWidth()) {
            Column(Modifier.padding(12.dp)) {
                Text("تاريخ الإشارة / Signal History")
                Canvas(Modifier.fillMaxWidth().height(180.dp)) {
                    if (values.size >= 2) {
                        val minV = values.minOrNull() ?: 0f
                        val maxV = values.maxOrNull() ?: 1f
                        val range = (maxV - minV).takeIf { it > 0.0001f } ?: 1f
                        val step = size.width / (values.size - 1)
                        values.forEachIndexed { index, value ->
                            val x = index * step
                            val y = size.height * (1f - (value - minV) / range)
                            val t = (value - minV) / range
                            val c = when {
                                t < 0.20f -> Color(0xFF2196F3)
                                t < 0.45f -> Color(0xFF00C853)
                                t < 0.70f -> Color(0xFFFFEB3B)
                                else -> Color(0xFFFF5722)
                            }
                            drawLine(c, Offset(x, y), Offset(x, size.height), strokeWidth = 4f)
                        }
                    }
                }
            }
        }
        Text("يدعم ESP32 و HC-05 و HC-06 عبر Bluetooth Classic / SPP. أرسل قيماً رقمية مفصولة بفواصل أو مسافات في كل سطر.", style = MaterialTheme.typography.bodySmall)
    }
}
'''

_main_key = _ZL_PKG + "MainActivity.kt"
_main = FILES[_main_key]
if "MetalDetectorScreen" not in _main:
    _imp = "import io.mycompany.gradiometer.bluetooth.MagnetometerDataScreen\n"
    if _main.count(_imp) == 1:
        _main = _main.replace(_imp, _imp + "import io.mycompany.gradiometer.bluetooth.MetalDetectorScreen\n", 1)
    _tabs = '    "اللغة\\nعربي ⇄ English"\n'
    if _main.count(_tabs) == 1:
        _main = _main.replace(_tabs, '    "اللغة\\nعربي ⇄ English",\n    "كاشف المعادن\\nMeta Détecteur"\n', 1)
    _branch = "                            else -> LanguageScreen(modifier = Modifier.weight(1f))\n"
    if _main.count(_branch) == 1:
        _main = _main.replace(_branch, "                            6 -> MetalDetectorScreen(readings = ui.recent, connection = ui.connection, modifier = Modifier.weight(1f))\n" + _branch, 1)
    FILES[_main_key] = _main


# Visibility fix: move Metal Detector to tab 3 (right after magnetometer data).
_main_key = _ZL_PKG + "MainActivity.kt"
_main = FILES[_main_key]
if "_ZL_METAL_TAB_REORDERED" not in _main:
    _old_titles = "    \\\"فحص نهائي\\\\nجراديومتر\\\",\\n    \\\"المجتمع\\\\nدوائر DIY\\\",\\n    \\\"اللغة\\\\nعربي ⇄ English\\\",\\n    \\\"كاشف المعادن\\\\nMeta Détecteur\\\""
    _new_titles = "    \\\"كاشف المعادن\\\\nMeta Détecteur\\\",\\n    \\\"فحص نهائي\\\\nجراديومتر\\\",\\n    \\\"المجتمع\\\\nدوائر DIY\\\",\\n    \\\"اللغة\\\\nعربي ⇄ English\\\""
    if _old_titles in _main:
        _main = _main.replace(_old_titles, _new_titles, 1)
        _main = _main.replace("                            6 -> MetalDetectorScreen(readings = ui.recent, connection = ui.connection, modifier = Modifier.weight(1f))\\n", "                            3 -> MetalDetectorScreen(readings = ui.recent, connection = ui.connection, modifier = Modifier.weight(1f))\\n", 1)
        _main = _main.replace("                            3 -> FinalInspectionScreen(\\n", "                            4 -> FinalInspectionScreen(\\n", 1)
        _main = _main.replace("                            4 -> CommunityScreen(modifier = Modifier.weight(1f))\\n", "                            5 -> CommunityScreen(modifier = Modifier.weight(1f))\\n", 1)
        _main += "\\n// _ZL_METAL_TAB_REORDERED\\n"
        FILES[_main_key] = _main


# _ZL_METAL_TAB_ACCESSIBILITY_FIX_V2
# Move Metal Detector to a visible primary tab and keep the tab strip visible there.
_mk = _ZL_PKG + "MainActivity.kt"
_m = FILES[_mk]
_old_titles = '''private val TAB_TITLES = listOf(
    "البحث الحي\nجراديومتر / ماغنومتر",
    "الجراديومتر\nتجميع البيانات",
    "الماغنومتر\nتجميع البيانات",
    "فحص نهائي\nجراديومتر",
    "المجتمع\nدوائر DIY",
    "اللغة\nعربي ⇄ English",
    "كاشف المعادن\nMeta Détecteur"
)'''
_new_titles = '''private val TAB_TITLES = listOf(
    "البحث الحي\nجراديومتر / ماغنومتر",
    "الجراديومتر\nتجميع البيانات",
    "الماغنومتر\nتجميع البيانات",
    "كاشف المعادن\nMeta Détecteur",
    "فحص نهائي\nجراديومتر",
    "المجتمع\nدوائر DIY",
    "اللغة\nعربي ⇄ English"
)'''
if _old_titles in _m:
    _m = _m.replace(_old_titles, _new_titles, 1)
    _m = _m.replace("                            6 -> MetalDetectorScreen(readings = ui.recent, connection = ui.connection, modifier = Modifier.weight(1f))\n", "                            3 -> MetalDetectorScreen(readings = ui.recent, connection = ui.connection, modifier = Modifier.weight(1f))\n", 1)
    _m = _m.replace("                            3 -> FinalInspectionScreen(\n", "                            4 -> FinalInspectionScreen(\n", 1)
    _m = _m.replace("                            4 -> CommunityScreen(modifier = Modifier.weight(1f))\n", "                            5 -> CommunityScreen(modifier = Modifier.weight(1f))\n", 1)
    _m = _m.replace("                            6 -> MetalDetectorScreen(readings = ui.recent, connection = ui.connection, modifier = Modifier.weight(1f))\n", "                            6 -> LanguageScreen(modifier = Modifier.weight(1f))\n", 1)
    _m = _m.replace("if (tab != 3) {", "if (tab != 4) {", 1)
    FILES[_mk] = _m
else:
    print('Accessibility fix already exists; skipped')

# _ZL_METAL_TAB_ACCESSIBILITY_FIX_V3
import re as _zl_re
_mk = _ZL_PKG + "MainActivity.kt"
_m = FILES[_mk]
_titles_block = 'private val TAB_TITLES = listOf(\n    "البحث الحي\\nجراديومتر / ماغنومتر",\n    "الجراديومتر\\nتجميع البيانات",\n    "الماغنومتر\\nتجميع البيانات",\n    "كاشف المعادن\\nMeta Détecteur",\n    "فحص نهائي\\nجراديومتر",\n    "المجتمع\\nدوائر DIY",\n    "اللغة\\nعربي ⇄ English"\n)'
_m = _zl_re.sub(r"private val TAB_TITLES = listOf\(.*?\n\)", lambda _match: _titles_block, _m, count=1, flags=_zl_re.S)
_m = _m.replace("                            6 -> MetalDetectorScreen(readings = ui.recent, connection = ui.connection, modifier = Modifier.weight(1f))", "                            3 -> MetalDetectorScreen(readings = ui.recent, connection = ui.connection, modifier = Modifier.weight(1f))", 1)
_m = _m.replace("                            3 -> FinalInspectionScreen(", "                            4 -> FinalInspectionScreen(", 1)
_m = _m.replace("                            4 -> CommunityScreen(modifier = Modifier.weight(1f))", "                            5 -> CommunityScreen(modifier = Modifier.weight(1f))", 1)
_m = _m.replace("                            else -> LanguageScreen(modifier = Modifier.weight(1f))", "                            6 -> LanguageScreen(modifier = Modifier.weight(1f))\n                            else -> LanguageScreen(modifier = Modifier.weight(1f))", 1)
_m = _m.replace("if (tab != 3) {", "if (tab != 4) {", 1)
FILES[_mk] = _m

# _ZL_METAL_DETECTOR_RICH_PROTOCOL_V1
# Keep raw serial telemetry so the detector page can display optional target fields.
_zl_bt_key = _ZL_PKG + "bluetooth/BluetoothService.kt"
_zl_bt = FILES[_zl_bt_key]
_zl_bt = _zl_bt.replace(
    "class GradiometerReading(\n    val timestampMs: Long,\n    val values: DoubleArray\n)",
    "class GradiometerReading(\n    val timestampMs: Long,\n    val values: DoubleArray,\n    val rawText: String = \"\"\n)"
)
_zl_bt = _zl_bt.replace(
    "_readings.tryEmit(GradiometerReading(System.currentTimeMillis(), values))",
    "_readings.tryEmit(GradiometerReading(System.currentTimeMillis(), values, line))"
)
_zl_old_parse = '''            val parts = line.split(',', ';', ' ', '\\t').filter { it.isNotBlank() }
            if (parts.isEmpty()) return null

            val out = DoubleArray(parts.size)
            for (i in parts.indices) {
                out[i] = parts[i].toDoubleOrNull() ?: return null // سطر تالف -> تجاهله كاملاً
            }
            return out'''
_zl_new_parse = '''            val parts = line.split(',', ';', ' ', '\\t').filter { it.isNotBlank() && !it.contains('=') }
            val numeric = parts.mapNotNull { it.toDoubleOrNull() }
            // Key=value telemetry may be entirely textual/named; rawText carries its fields.
            if (numeric.isEmpty() && !line.contains('=')) return null
            return numeric.toDoubleArray()'''
if _zl_old_parse in _zl_bt:
    _zl_bt = _zl_bt.replace(_zl_old_parse, _zl_new_parse, 1)
FILES[_zl_bt_key] = _zl_bt

_zl_parser_old = "\n".join([
    "            val parts = line.split(',', ';', ' ', '\\t', '|').filter { it.isNotBlank() }",
    "            if (parts.isEmpty()) return null",
    "",
    "            val out = DoubleArray(parts.size)",
    "            for (i in parts.indices) {",
    "                out[i] = parts[i].toDoubleOrNull() ?: parts[i].substringAfterLast(':').substringAfterLast('=').toDoubleOrNull() ?: return null // سطر تالف -> تجاهله كاملاً",
    "            }",
    "            return out"
])
_zl_parser_new = "\n".join([
    "            val parts = line.split(',', ';', ' ', '\\t', '|').filter { it.isNotBlank() && !it.contains('=') }",
    "            val numeric = parts.mapNotNull { it.toDoubleOrNull() }",
    "            if (numeric.isEmpty() && !line.contains('=')) return null",
    "            return numeric.toDoubleArray()"
])
if _zl_parser_old in _zl_bt:
    _zl_bt = _zl_bt.replace(_zl_parser_old, _zl_parser_new, 1)
FILES[_zl_bt_key] = _zl_bt

FILES[_FILES_METAL_KEY] = r'''package io.mycompany.gradiometer.bluetooth

import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Card
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.unit.dp
import java.util.Locale

private fun metalField(raw: String, key: String): String? {
    val aliases = when (key.uppercase()) {
        "METAL" -> listOf("METAL", "TYPE", "TARGET")
        "COLOR" -> listOf("COLOR", "COLOUR", "HUE")
        "DEPTH" -> listOf("DEPTH", "DEPTHCM", "DEPTH_CM", "Z")
        "CONF" -> listOf("CONF", "CONFIDENCE", "PROB")
        "SIGNAL" -> listOf("SIGNAL", "SIG", "VALUE", "V")
        else -> listOf(key.uppercase())
    }
    return raw.split(',', ';', '\t', '|').mapNotNull { token ->
        val parts = token.trim().split('=', ':', limit = 2)
        if (parts.size == 2 && parts[0].trim().uppercase() in aliases) parts[1].trim() else null
    }.firstOrNull()
}


@Composable
fun MetalDetectorScreen(readings: List<GradiometerReading>, connection: BtState, modifier: Modifier = Modifier) {
    val last = readings.lastOrNull()
    val raw = last?.rawText.orEmpty()
    val signalText = metalField(raw, "SIGNAL") ?: last?.values?.firstOrNull()?.let { String.format(Locale.US, "%.2f", it) } ?: "—"
    val metal = metalField(raw, "METAL") ?: "غير محدد / Unknown"
    val targetColorText = metalField(raw, "COLOR") ?: "غير محدد / Unknown"
    val depthText = metalField(raw, "DEPTH")?.let { "$it cm" } ?: "غير متاح / Not provided"
    val confidenceText = metalField(raw, "CONF")?.let { "$it%" } ?: "غير متاح / Not provided"
    val parsedSignal = metalField(raw, "SIGNAL")?.toFloatOrNull() ?: last?.values?.firstOrNull()?.toFloat() ?: 0f
    val norm = (kotlin.math.abs(parsedSignal) / 1000f).coerceIn(0f, 1f)
    val signalColor = when {
        norm < 0.20f -> Color(0xFF2196F3)
        norm < 0.45f -> Color(0xFF00C853)
        norm < 0.70f -> Color(0xFFFFEB3B)
        else -> Color(0xFFFF5722)
    }
    val colorName = targetColorText.lowercase()
    val targetColor = when {
        colorName.contains("red") || colorName.contains("أحمر") -> Color(0xFFFF5252)
        colorName.contains("orange") || colorName.contains("برتقالي") -> Color(0xFFFF9800)
        colorName.contains("yellow") || colorName.contains("أصفر") -> Color(0xFFFFEB3B)
        colorName.contains("green") || colorName.contains("أخضر") -> Color(0xFF00C853)
        colorName.contains("blue") || colorName.contains("أزرق") -> Color(0xFF2196F3)
        colorName.contains("purple") || colorName.contains("بنفسجي") -> Color(0xFF9C27B0)
        else -> Color(0xFF9E9E9E)
    }
    val chart = readings.takeLast(100).mapNotNull { r ->
        metalField(r.rawText, "SIGNAL")?.toFloatOrNull() ?: r.values.firstOrNull()?.toFloat()
    }
    Column(modifier.padding(12.dp).verticalScroll(rememberScrollState()), verticalArrangement = Arrangement.spacedBy(12.dp)) {
        Text("كاشف المعادن • Meta Détecteur", style = MaterialTheme.typography.titleLarge)
        Text(when (connection) {
            is BtState.Connected -> "متصل: ${connection.deviceName}"
            BtState.Connecting -> "جارٍ الاتصال…"
            is BtState.Error -> "خطأ: ${connection.message}"
            else -> "غير متصل — اتصل من تبويب البحث الحي"
        })
        Card(Modifier.fillMaxWidth()) {
            Column(Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                Text("قوة الإشارة / Signal")
                Box(Modifier.fillMaxWidth().height(100.dp).clip(RoundedCornerShape(14.dp)).background(signalColor), contentAlignment = Alignment.Center) {
                    Text(signalText, style = MaterialTheme.typography.headlineLarge, color = Color.Black)
                }
                Text("شدة تقريبية؛ اللون لا يحدد نوع المعدن وحده")
            }
        }
        Card(Modifier.fillMaxWidth()) {
            Column(Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                Text("خصائص الهدف / Target properties", style = MaterialTheme.typography.titleMedium)
                Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                    Box(Modifier.size(58.dp).clip(RoundedCornerShape(10.dp)).background(targetColor))
                    Column {
                        Text("لون الهدف / Target color", style = MaterialTheme.typography.bodySmall)
                        Text(targetColorText, style = MaterialTheme.typography.titleMedium)
                    }
                }
                Text("نوع المعدن / Metal type: $metal")
                Text("العمق / Depth: $depthText")
                Text("الثقة / Confidence: $confidenceText")
            }
        }
        Card(Modifier.fillMaxWidth()) {
            Column(Modifier.padding(12.dp)) {
                Text("تاريخ الإشارة / Signal history")
                Canvas(Modifier.fillMaxWidth().height(170.dp)) {
                    if (chart.size > 1) {
                        val minV = chart.minOrNull() ?: 0f
                        val maxV = chart.maxOrNull() ?: 1f
                        val range = (maxV - minV).takeIf { it > 0.0001f } ?: 1f
                        val step = size.width / (chart.size - 1)
                        chart.forEachIndexed { i, v ->
                            val y = size.height * (1f - (v - minV) / range)
                            drawLine(signalColor, Offset(i * step, y), Offset(i * step, size.height), strokeWidth = 3f)
                        }
                    }
                }
            }
        }
        Card(Modifier.fillMaxWidth()) {
            Column(Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(5.dp)) {
                Text("صيغة البيانات المقترحة / Suggested format", style = MaterialTheme.typography.titleMedium)
                Text("SIGNAL=850;COLOR=red;METAL=iron;DEPTH=12;CONF=78")
                Text("يمكن إرسال SIGNAL أو قيمة رقمية خام فقط. اللون/المعدن/العمق/الثقة تظهر إذا أرسلها الجهاز، ولا يتم تخمينها من الإشارة.", style = MaterialTheme.typography.bodySmall)
                Text("Bluetooth Classic / SPP: ESP32 • HC-05 • HC-06", style = MaterialTheme.typography.bodySmall)
            }
        }
    }
}
'''


# _ZL_METAL_SCOPE_COLOR_V1
# شاشة كاشف المعادن: أوسيلوسكوب صغير (أعلى) + شاشة ألوان كبيرة (أسفل).
#  - PI: التدرج اللوني حسب التأخير الزمني (delay, µs)
#  - VLF / BFO: التدرج اللوني حسب فرق التردد (Δf = f1 - f2, Hz)
FILES[_FILES_METAL_KEY] = r'''package io.mycompany.gradiometer.bluetooth

import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Slider
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.*
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.drawscope.DrawScope
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.lerp
import androidx.compose.ui.graphics.luminance
import androidx.compose.ui.platform.LocalLayoutDirection
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.LayoutDirection
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import java.util.Locale
import kotlin.math.max

/*
 * بروتوكول الأسطر من الجهاز (SPP/BLE) — أي من الصيغتين:
 *   مفتاحية :  MODE=PI;FREQ=1250;MA=38.2;DELAY=42
 *              MODE=BFO;F1=10120.5;F2=10000;MA=21     (أو DIFF=120.5)
 *              MODE=VLF;FREQ=15000;F1=15120;F2=15000;MA=64
 *   رقمية    :  PI  -> delay_us, mA, pulse_Hz
 *               VLF/BFO -> f1_Hz, f2_Hz, mA
 * إن لم يوجد MODE يُستنتج الوضع من الحقول، ويمكن فرضه يدوياً من الأزرار.
 */

private enum class DetMode(val label: String) { PI("PI"), VLF("VLF"), BFO("BFO") }

private class DetSample(
    val primary: Float,   // PI: delay (µs) — VLF/BFO: Δf (Hz)
    val freqHz: Float,
    val mA: Float,
    val delayUs: Float,
    val diffHz: Float
)

private val NumRe = Regex("[-+]?\\d*\\.?\\d+(?:[eE][-+]?\\d+)?")

private fun rawField(raw: String, vararg keys: String): Float? {
    val wanted = keys.map { it.uppercase() }
    for (token in raw.split(',', ';', '|', '\t', ' ')) {
        val kv = token.trim().split('=', ':', limit = 2)
        if (kv.size == 2 && kv[0].trim().uppercase() in wanted) {
            return NumRe.find(kv[1])?.value?.toFloatOrNull()
        }
    }
    return null
}

private fun modeOf(raw: String): DetMode? {
    for (token in raw.uppercase().split(',', ';', '|', '\t', ' ')) {
        val kv = token.trim().split('=', ':', limit = 2)
        if (kv.size == 2 && (kv[0] == "MODE" || kv[0] == "DET")) {
            return when {
                kv[1].contains("VLF") -> DetMode.VLF
                kv[1].contains("BFO") -> DetMode.BFO
                kv[1].contains("PI") -> DetMode.PI
                else -> null
            }
        }
    }
    return when {
        rawField(raw, "DELAY", "TAU", "DT") != null -> DetMode.PI
        rawField(raw, "DIFF", "DF", "F1") != null -> DetMode.BFO
        else -> null
    }
}

private fun decode(r: GradiometerReading, mode: DetMode): DetSample {
    val raw = r.rawText
    val keyed = raw.contains('=')
    val v = r.values
    fun num(i: Int): Float? = v.getOrNull(i)?.toFloat()

    var freq = rawField(raw, "FREQ", "HZ", "F", "PULSE")
    var ma = rawField(raw, "MA", "CURRENT", "I")
    var delay = rawField(raw, "DELAY", "TAU", "DT", "US")
    var f1 = rawField(raw, "F1", "FS", "SEARCH", "TX")
    var f2 = rawField(raw, "F2", "FR", "REF", "RX")
    var diff = rawField(raw, "DIFF", "DF", "DELTAF")
    if (!keyed) {
        if (mode == DetMode.PI) {
            delay = num(0); ma = num(1); freq = num(2)
        } else {
            f1 = num(0); f2 = num(1); ma = num(2)
        }
    }
    if (diff == null && f1 != null && f2 != null) diff = f1 - f2
    if (mode != DetMode.PI && freq == null) freq = f1
    val primary = if (mode == DetMode.PI) delay else diff
    return DetSample(
        primary ?: Float.NaN, freq ?: Float.NaN, ma ?: Float.NaN,
        delay ?: Float.NaN, diff ?: Float.NaN
    )
}

// قصير ← طويل (PI): أحمر، برتقالي، أصفر، أخضر، سماوي، أزرق، بنفسجي
private val PiStops = listOf(
    Color(0xFFD50000), Color(0xFFFF6D00), Color(0xFFFFD600), Color(0xFF00C853),
    Color(0xFF00B8D4), Color(0xFF2962FF), Color(0xFFAA00FF)
)

// فرق التردد: سالب (أحمر/برتقالي/أصفر) ← صفر (رمادي) ← موجب (أخضر/أزرق/بنفسجي)
private val DiffStops = listOf(
    Color(0xFFB71C1C), Color(0xFFFF6D00), Color(0xFFFFD600), Color(0xFF455A64),
    Color(0xFF00C853), Color(0xFF2962FF), Color(0xFFAA00FF)
)

private fun stopsColor(stops: List<Color>, t: Float): Color {
    val x = t.coerceIn(0f, 1f) * (stops.size - 1)
    val i = x.toInt().coerceAtMost(stops.size - 2)
    return lerp(stops[i], stops[i + 1], x - i)
}

private fun fmt(v: Float?, pattern: String): String =
    if (v != null && v.isFinite()) String.format(Locale.US, pattern, v) else "—"

private fun DrawScope.drawTrace(data: List<Float>, color: Color, width: Float) {
    val pts = data.filter { it.isFinite() }
    if (pts.size < 2) return
    val lo = pts.min()
    val hi = pts.max()
    val range = max(hi - lo, 1e-3f)
    val padY = size.height * 0.14f
    val h = size.height - 2f * padY
    val step = size.width / 119f
    val path = Path()
    pts.forEachIndexed { i, v ->
        val x = size.width - (pts.size - 1 - i) * step
        val y = padY + h * (1f - (v - lo) / range)
        if (i == 0) path.moveTo(x, y) else path.lineTo(x, y)
    }
    drawPath(path, color, style = Stroke(width = width))
}

@Composable
fun MetalDetectorScreen(readings: List<GradiometerReading>, connection: BtState, modifier: Modifier = Modifier) {
    var manualName by rememberSaveable { mutableStateOf("AUTO") }
    var piMax by rememberSaveable { mutableFloatStateOf(200f) }
    var diffRange by rememberSaveable { mutableFloatStateOf(300f) }
    var showCfg by remember { mutableStateOf(false) }

    val mode = DetMode.values().firstOrNull { it.name == manualName }
        ?: remember(readings) { readings.asReversed().firstNotNullOfOrNull { modeOf(it.rawText) } }
        ?: DetMode.PI

    val samples = remember(readings, mode) { readings.takeLast(120).map { decode(it, mode) } }
    val cur = samples.lastOrNull { it.primary.isFinite() }

    val stops = if (mode == DetMode.PI) PiStops else DiffStops
    val normOf: (Float) -> Float = { v ->
        if (mode == DetMode.PI) v / piMax else (v + diffRange) / (2f * diffRange)
    }
    val colorOf: (Float) -> Color = { v -> stopsColor(stops, normOf(v)) }

    CompositionLocalProvider(LocalLayoutDirection provides LayoutDirection.Ltr) {
        Column(modifier.fillMaxSize().background(Color.Black)) {
            ScopePanel(
                samples = samples, mode = mode, cur = cur, connection = connection,
                manualName = manualName, onManual = { manualName = it }, onCfg = { showCfg = true },
                modifier = Modifier.fillMaxWidth().weight(0.3f)
            )
            ColorPanel(
                samples = samples, mode = mode, cur = cur, stops = stops,
                normOf = normOf, colorOf = colorOf, piMax = piMax, diffRange = diffRange,
                modifier = Modifier.fillMaxWidth().weight(0.7f)
            )
        }
    }

    if (showCfg) {
        AlertDialog(
            onDismissRequest = { showCfg = false },
            confirmButton = { TextButton(onClick = { showCfg = false }) { Text("تم") } },
            title = { Text("مدى الألوان") },
            text = {
                Column {
                    Text("PI: أقصى تأخير = " + piMax.toInt() + " µs")
                    Slider(value = piMax, onValueChange = { piMax = it }, valueRange = 20f..1000f)
                    Text("VLF / BFO: ± " + diffRange.toInt() + " Hz")
                    Slider(value = diffRange, onValueChange = { diffRange = it }, valueRange = 50f..2000f)
                }
            }
        )
    }
}

@Composable
private fun ToolChip(label: String, selected: Boolean, onClick: () -> Unit) {
    Box(
        Modifier
            .clip(RoundedCornerShape(6.dp))
            .background(if (selected) Color(0xFF39FF14) else Color(0x33FFFFFF))
            .clickable(onClick = onClick)
            .padding(horizontal = 7.dp, vertical = 3.dp)
    ) {
        Text(
            label, fontSize = 11.sp, fontWeight = FontWeight.Bold,
            color = if (selected) Color.Black else Color(0xFFB9F6CA)
        )
    }
}

/** الأوسيلوسكوب الصغير: شبكة + أثر الإشارة الرئيسية (أخضر) + أثر التيار (كهرماني) + القيم بالأرقام */
@Composable
private fun ScopePanel(
    samples: List<DetSample>, mode: DetMode, cur: DetSample?, connection: BtState,
    manualName: String, onManual: (String) -> Unit, onCfg: () -> Unit,
    modifier: Modifier = Modifier
) {
    val phosphor = Color(0xFF39FF14)
    Box(modifier.background(Color(0xFF04140B))) {
        Canvas(Modifier.fillMaxSize()) {
            val grid = Color(0xFF0E3D22)
            for (i in 1..9) {
                val x = size.width * i / 10f
                drawLine(grid, Offset(x, 0f), Offset(x, size.height), 1f)
            }
            for (j in 1..3) {
                val y = size.height * j / 4f
                drawLine(grid, Offset(0f, y), Offset(size.width, y), 1f)
            }
            drawTrace(samples.map { it.mA }, Color(0xFFFFB300), 1.5f)
            drawTrace(samples.map { it.primary }, phosphor, 2.5f)
        }

        Column(Modifier.align(Alignment.TopStart).padding(8.dp)) {
            Text(
                mode.label + "   f " + fmt(cur?.freqHz, "%.0f") + " Hz   I " + fmt(cur?.mA, "%.1f") + " mA",
                color = phosphor, fontSize = 12.sp, fontFamily = FontFamily.Monospace, fontWeight = FontWeight.Bold
            )
            Text(
                if (mode == DetMode.PI) "τ " + fmt(cur?.delayUs, "%.1f") + " µs"
                else "Δf " + fmt(cur?.diffHz, "%+.1f") + " Hz",
                color = phosphor, fontSize = 12.sp, fontFamily = FontFamily.Monospace
            )
        }

        Row(
            Modifier.align(Alignment.TopEnd).padding(6.dp),
            horizontalArrangement = Arrangement.spacedBy(4.dp),
            verticalAlignment = Alignment.CenterVertically
        ) {
            listOf("AUTO", "PI", "VLF", "BFO").forEach { n ->
                ToolChip(n, manualName == n) { onManual(n) }
            }
            ToolChip("⚙", false, onCfg)
        }

        Row(
            Modifier.align(Alignment.BottomStart).padding(8.dp),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(6.dp)
        ) {
            val ok = connection is BtState.Connected
            Box(
                Modifier.size(8.dp).clip(CircleShape)
                    .background(if (ok) Color(0xFF00E676) else Color(0xFF757575))
            )
            Text(
                when (connection) {
                    is BtState.Connected -> connection.deviceName
                    BtState.Connecting -> "جارٍ الاتصال…"
                    is BtState.Error -> "خطأ في الاتصال"
                    else -> "غير متصل — اتصل من تبويب البحث الحي"
                },
                color = Color(0xFFB9F6CA), fontSize = 10.sp
            )
        }
    }
}

/** الشاشة السفلية الكبيرة: تاريخ الألوان متدرجاً + لون اللحظة الحالية + شريط مفتاح الألوان */
@Composable
private fun ColorPanel(
    samples: List<DetSample>, mode: DetMode, cur: DetSample?, stops: List<Color>,
    normOf: (Float) -> Float, colorOf: (Float) -> Color, piMax: Float, diffRange: Float,
    modifier: Modifier = Modifier
) {
    val history = samples.filter { it.primary.isFinite() }.map { colorOf(it.primary).copy(alpha = 0.65f) }
    val tile = cur?.let { colorOf(it.primary) } ?: Color(0xFF455A64)
    val valueText = when {
        cur == null -> "—"
        mode == DetMode.PI -> fmt(cur.primary, "%.1f") + " µs"
        else -> fmt(cur.primary, "%+.1f") + " Hz"
    }

    Box(modifier.background(Color.Black)) {
        Canvas(Modifier.fillMaxSize()) {
            if (history.size >= 2) drawRect(Brush.horizontalGradient(history))
            else if (history.size == 1) drawRect(history[0])
        }

        Text(
            if (mode == DetMode.PI) "PI • تدرج حسب التأخير الزمني" else mode.label + " • تدرج حسب فرق التردد",
            color = Color.White, fontSize = 12.sp, fontWeight = FontWeight.SemiBold,
            modifier = Modifier.align(Alignment.TopStart).padding(10.dp)
        )

        Box(
            Modifier
                .align(Alignment.Center)
                .fillMaxWidth(0.8f)
                .fillMaxHeight(0.5f)
                .clip(RoundedCornerShape(24.dp))
                .background(tile),
            contentAlignment = Alignment.Center
        ) {
            Text(
                valueText, fontSize = 40.sp, fontWeight = FontWeight.Bold, fontFamily = FontFamily.Monospace,
                color = if (tile.luminance() > 0.5f) Color.Black else Color.White
            )
        }

        Column(Modifier.align(Alignment.BottomCenter).fillMaxWidth().padding(12.dp)) {
            Canvas(Modifier.fillMaxWidth().height(18.dp).clip(RoundedCornerShape(6.dp))) {
                drawRect(Brush.horizontalGradient(stops))
                if (cur != null) {
                    val x = normOf(cur.primary).coerceIn(0f, 1f) * size.width
                    drawLine(Color.Black, Offset(x, 0f), Offset(x, size.height), 6f)
                    drawLine(Color.White, Offset(x, 0f), Offset(x, size.height), 3f)
                }
            }
            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
                val lo = if (mode == DetMode.PI) "0 µs" else "-" + diffRange.toInt() + " Hz"
                val mid = if (mode == DetMode.PI) (piMax / 2f).toInt().toString() else "0"
                val hi = if (mode == DetMode.PI) piMax.toInt().toString() + " µs" else "+" + diffRange.toInt() + " Hz"
                Text(lo, color = Color.White, fontSize = 11.sp, fontFamily = FontFamily.Monospace)
                Text(mid, color = Color.White, fontSize = 11.sp, fontFamily = FontFamily.Monospace)
                Text(hi, color = Color.White, fontSize = 11.sp, fontFamily = FontFamily.Monospace)
            }
        }
    }
}
'''

# نبذة عن صيغة البيانات في دليل المستخدم
if "docs/USER_GUIDE.ar.md" in FILES and "MODE=BFO" not in FILES["docs/USER_GUIDE.ar.md"]:
    FILES["docs/USER_GUIDE.ar.md"] += (
        "\n\n## كاشف المعادن (أوسيلوسكوب + ألوان)\n"
        "الشاشة العلوية الصغيرة أوسيلوسكوب يعرض الإشارة والتردد (Hz) والتيار (mA) والتأخير (µs) أو فرق التردد، "
        "والشاشة السفلية الكبيرة تعرض اللون: في وضع PI حسب التأخير الزمني، وفي VLF/BFO حسب فرق التردد.\n\n"
        "صيغ الأسطر من الجهاز:\n"
        "- `MODE=PI;FREQ=1250;MA=38.2;DELAY=42`\n"
        "- `MODE=BFO;F1=10120.5;F2=10000;MA=21` (أو `DIFF=120.5`)\n"
        "- `MODE=VLF;FREQ=15000;F1=15120;F2=15000;MA=64`\n"
        "- أرقام فقط: PI = `delay_us,mA,pulse_Hz` — VLF/BFO = `f1_Hz,f2_Hz,mA`\n"
    )



# ==============================================================================
# i18n: ترجمة عناوين صفحات التبويبات العلوية (TAB_TITLES) فعلياً عبر موارد Android
# (آمن للتكرار: لا يضيف شيئاً موجوداً، ويجب أن تتطابق الأسماء في values و values-ar)
# ==============================================================================
_TABI_MAP = "app/src/main/java/io/mycompany/gradiometer/i18n/StringResourceMap.kt"
_TABI_EN = "app/src/main/res/values/strings.xml"
_TABI_AR = "app/src/main/res/values-ar/strings.xml"
_TABI_ITEMS = (
    ("tab_live_search", "البحث الحي\\nجراديومتر / ماغنومتر", "Live Search\\nGradiometer / Magnetometer"),
    ("tab_gradiometer_data", "الجراديومتر\\nتجميع البيانات", "Gradiometer\\nData Collection"),
    ("tab_magnetometer_data", "الماغنومتر\\nتجميع البيانات", "Magnetometer\\nData Collection"),
    ("tab_metal_detector", "كاشف المعادن\\nMeta Détecteur", "Metal Detector\\nMeta Détecteur"),
    ("tab_final_inspection", "فحص نهائي\\nجراديومتر", "Final Inspection\\nGradiometer"),
    ("tab_community", "المجتمع\\nدوائر DIY", "Community\\nDIY Circuits"),
    ("tab_language", "اللغة\\nعربي ⇄ English", "Language\\nArabic ⇄ English"),
)
_tabi_done = 0
for _name, _ar, _en in _TABI_ITEMS:
    try:
        if _TABI_MAP not in FILES or _TABI_EN not in FILES or _TABI_AR not in FILES:
            _zl_warn("tab i18n: ملفات الترجمة غير موجودة")
            break
        _decl = 'name="' + _name + '"'
        _entry = '        "' + _ar + '" to R.string.' + _name + ',\n'
        if _decl not in FILES[_TABI_EN]:
            FILES[_TABI_EN] = FILES[_TABI_EN].replace(
                "</resources>", '    <string name="' + _name + '">' + _en + '</string>\n</resources>', 1)
        if _decl not in FILES[_TABI_AR]:
            FILES[_TABI_AR] = FILES[_TABI_AR].replace(
                "</resources>", '    <string name="' + _name + '">' + _ar + '</string>\n</resources>', 1)
        if ('"' + _ar + '" to R.string.') not in FILES[_TABI_MAP]:
            _m = FILES[_TABI_MAP]
            _end = _m.rfind("    )\n}")
            if _end < 0:
                _zl_warn("tab i18n: نهاية StringResourceMap غير موجودة")
                break
            FILES[_TABI_MAP] = _m[:_end] + _entry + _m[_end:]
        _tabi_done += 1
    except Exception as _e:
        _zl_warn("tab i18n " + _name + ": " + repr(_e))
print(">> TAB TITLES i18n: " + str(_tabi_done) + "/" + str(len(_TABI_ITEMS)) + " tab titles translated (Arabic/English).")


# ==============================================================================
# i18n: لغة التطبيق تتبع لغة الهاتف عند أول تثبيت (الافتراضي «لغة الهاتف»)
#   - AppLanguage يحفظ وضعاً من ثلاث قيم: system (افتراضي) / ar / en
#   - system: لا نفرض لغة (إفراغ قائمة اللغات) فيختار أندرويد الموارد حسب لغة الهاتف،
#     وتُحسب english لاتجاه الواجهة بنفس منطق أندرويد: أول لغة ar أو en في قائمة لغات الهاتف،
#     وأي لغة أخرى تُعرض بالإنجليزية (الموارد الافتراضية values/).
#   - المستخدمون الحاليون: من اختار لغة سابقاً (english في SharedPreferences) تبقى لغته.
#   - صفحة اللغة (LanguageScreen) محفوظة، وأُضيف لها خيار «لغة الهاتف» + سطر توضيحي.
# آمن للتكرار: إن لم يُعثر على النص المستهدف يُطبع تحذير ولا ينهار السكربت.
# ==============================================================================
_LANG_DIR = "app/src/main/java/io/mycompany/gradiometer/i18n/"
_LANG_APP = _LANG_DIR + "AppLanguage.kt"
_LANG_SCREEN = _LANG_DIR + "LanguageScreen.kt"

_LANG_OLD_OBJECT_START = "/** Uses AndroidX per-app locales; translations live in values/strings.xml and values-ar/strings.xml. */\nobject AppLanguage {"
_LANG_OLD_OBJECT_END = "/** Resolve the generated Android string resource for a literal UI string. */"

_LANG_NEW_OBJECT = r'''/**
 * Uses AndroidX per-app locales; translations live in values/strings.xml and values-ar/strings.xml.
 *
 * Three modes: MODE_SYSTEM (default, follows the phone language), MODE_AR, MODE_EN.
 * Fresh installs have no saved mode, so they start in MODE_SYSTEM.
 * Users who picked a language in an older version keep it (legacy "english" key is migrated).
 */
object AppLanguage {
    private const val PREFS = "app_language_prefs"
    private const val KEY_ENGLISH = "english" // legacy boolean from older versions
    private const val KEY_MODE = "mode"

    const val MODE_SYSTEM = "system"
    const val MODE_AR = "ar"
    const val MODE_EN = "en"

    /** What the user picked: MODE_SYSTEM / MODE_AR / MODE_EN. */
    var mode by mutableStateOf(MODE_SYSTEM)
        private set

    /** True when the UI is currently English (drives LTR/RTL); already resolved for MODE_SYSTEM. */
    var english by mutableStateOf(false)
        private set

    fun init(context: Context) {
        val app = context.applicationContext
        val prefs = app.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
        mode = when {
            prefs.contains(KEY_MODE) -> prefs.getString(KEY_MODE, MODE_SYSTEM) ?: MODE_SYSTEM
            prefs.contains(KEY_ENGLISH) -> if (prefs.getBoolean(KEY_ENGLISH, false)) MODE_EN else MODE_AR
            else -> MODE_SYSTEM
        }.let { if (it == MODE_AR || it == MODE_EN) it else MODE_SYSTEM }
        apply(app)
    }

    fun setMode(context: Context, newMode: String) {
        val app = context.applicationContext
        mode = if (newMode == MODE_AR || newMode == MODE_EN) newMode else MODE_SYSTEM
        app.getSharedPreferences(PREFS, Context.MODE_PRIVATE).edit().putString(KEY_MODE, mode).apply()
        apply(app)
    }

    /** Kept for existing call sites. */
    fun set(context: Context, useEnglish: Boolean) = setMode(context, if (useEnglish) MODE_EN else MODE_AR)

    private fun apply(app: Context) {
        english = when (mode) {
            MODE_EN -> true
            MODE_AR -> false
            else -> systemPrefersEnglish(app)
        }
        AppCompatDelegate.setApplicationLocales(
            when (mode) {
                MODE_EN -> LocaleListCompat.forLanguageTags("en")
                MODE_AR -> LocaleListCompat.forLanguageTags("ar")
                else -> LocaleListCompat.getEmptyLocaleList() // follow the phone
            }
        )
    }

    /**
     * Mirrors Android's resource choice for the phone's language list: the first Arabic or English entry wins;
     * a phone with neither falls back to the default resources (English).
     */
    private fun systemPrefersEnglish(app: Context): Boolean {
        val phone = LocaleManagerCompat.getSystemLocales(app)
        for (i in 0 until phone.size()) {
            when (phone.get(i)?.language) {
                "ar" -> return false
                "en" -> return true
            }
        }
        return true
    }
}

'''

_LANG_SYSTEM_EN = "Phone language (default)"
_LANG_SYSTEM_AR = "لغة الهاتف (افتراضي)"
_LANG_HINT_EN = "On first launch the app follows your phone language (Arabic or English; other languages show English). You can change it anytime."
_LANG_HINT_AR = "عند أول تشغيل يتبع التطبيق لغة هاتفك (العربية أو الإنجليزية، وأي لغة أخرى تُعرض بالإنجليزية). يمكنك تغييرها في أي وقت."

try:
    if _LANG_APP not in FILES or _LANG_SCREEN not in FILES:
        _zl_warn("language: ملفات اللغة غير موجودة")
    else:
        _lv = FILES[_LANG_APP]
        if "MODE_SYSTEM" not in _lv:
            _a = _lv.find(_LANG_OLD_OBJECT_START)
            _b = _lv.find(_LANG_OLD_OBJECT_END)
            if _a < 0 or _b < _a:
                _zl_warn("language: AppLanguage object not found")
            else:
                _lv = _lv[:_a] + _LANG_NEW_OBJECT + _lv[_b:]
                _lv = _lv.replace(
                    "import androidx.core.os.LocaleListCompat",
                    "import androidx.core.app.LocaleManagerCompat\nimport androidx.core.os.LocaleListCompat", 1)
                FILES[_LANG_APP] = _lv

        _zl_patch(
            _LANG_SCREEN,
            '        LanguageChoice(label = "العربية", selected = !english, onClick = { AppLanguage.set(ctx, false) })\n'
            '        LanguageChoice(label = "English", selected = english, onClick = { AppLanguage.set(ctx, true) })\n',
            '        LanguageChoice(\n'
            '            label = stringResource(R.string.language_system_default),\n'
            '            selected = AppLanguage.mode == AppLanguage.MODE_SYSTEM,\n'
            '            onClick = { AppLanguage.setMode(ctx, AppLanguage.MODE_SYSTEM) }\n'
            '        )\n'
            '        LanguageChoice(label = "العربية", selected = AppLanguage.mode == AppLanguage.MODE_AR, onClick = { AppLanguage.setMode(ctx, AppLanguage.MODE_AR) })\n'
            '        LanguageChoice(label = "English", selected = AppLanguage.mode == AppLanguage.MODE_EN, onClick = { AppLanguage.setMode(ctx, AppLanguage.MODE_EN) })\n'
            '        Text(stringResource(R.string.language_system_hint), style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)\n',
            "language: خيار لغة الهاتف في LanguageScreen")

        for _lk, _len, _lar in (
            ("language_system_default", _LANG_SYSTEM_EN, _LANG_SYSTEM_AR),
            ("language_system_hint", _LANG_HINT_EN, _LANG_HINT_AR),
        ):
            for _lpath, _lval in (("app/src/main/res/values/strings.xml", _len), ("app/src/main/res/values-ar/strings.xml", _lar)):
                if _lpath not in FILES:
                    _zl_warn("language: " + _lpath + " غير موجود")
                elif 'name="' + _lk + '"' not in FILES[_lpath]:
                    FILES[_lpath] = FILES[_lpath].replace(
                        "</resources>", '    <string name="' + _lk + '">' + _lval + '</string>\n</resources>', 1)
        print(">> LANGUAGE: app now follows the phone language on first install (Arabic/English), language page kept.")
except Exception as _e:
    _zl_warn("language patch: " + repr(_e))


# FIX live scan completion: route to final inspection and keep selected mode.
_zl_fix_main_key = "app/src/main/java/io/mycompany/gradiometer/MainActivity.kt"
_zl_fix_final_key = "app/src/main/java/io/mycompany/gradiometer/bluetooth/FinalInspectionScreen.kt"
_zl_feature_patch(_zl_fix_main_key,
    '                            if (tab == 0) tab = if (isGrad) 1 else 2\n',
    '                            if (tab == 0) tab = 4\n',
    "FIX live completion auto-open final inspection")
_zl_feature_patch(_zl_fix_final_key,
    '    magnetometerVm: GridScanViewModel = viewModel<GridScanViewModel>(key = "magnetometer")\n) {\n    var showSettings by rememberSaveable { mutableStateOf(false) }\n    var inspectMode by rememberSaveable { mutableStateOf(InspectionMode.GRADIOMETER) }\n',
    '    magnetometerVm: GridScanViewModel = viewModel<GridScanViewModel>(key = "magnetometer"),\n    initialMode: InspectionMode = InspectionMode.GRADIOMETER\n) {\n    var showSettings by rememberSaveable { mutableStateOf(false) }\n    var inspectMode by rememberSaveable { mutableStateOf(initialMode) }\n',
    "FIX final inspection initial mode from live search")
_zl_feature_patch(_zl_fix_final_key,
    '    val isDemo = activeUi.s1.isEmpty() || activeUi.s2.isEmpty()\n',
    '    val isDemo = if (inspectMode == InspectionMode.MAGNETOMETER) activeUi.s1.isEmpty() else (activeUi.s1.isEmpty() || activeUi.s2.isEmpty())\n',
    "FIX magnetometer inspection accepts single-sensor S1 data")
_zl_feature_patch(_zl_fix_main_key,
    '                                magnetometerVm = magnetometerVm\n                            )\n',
    '                                magnetometerVm = magnetometerVm,\n                                initialMode = if (liveMode == LiveMode.GRADIOMETER) InspectionMode.GRADIOMETER else InspectionMode.MAGNETOMETER\n                            )\n',
    "FIX pass selected live mode to final inspection")
# FIX build: MainActivity uses InspectionMode (package .bluetooth) but did not import it.
_zl_feature_patch(_zl_fix_main_key,
    'import io.mycompany.gradiometer.bluetooth.LiveMode\n',
    'import io.mycompany.gradiometer.bluetooth.InspectionMode\nimport io.mycompany.gradiometer.bluetooth.LiveMode\n',
    "MainActivity: InspectionMode import")
print(">> FIX: auto transfer opens final inspection with mode-correct dataset.")


# ==============================================================================
# FINAL INSPECTION: ثبات الصورة + حذف + حفظ/استرجاع + اتجاه الصفوف من الأسفل للأعلى
#  * الفحص النهائي صار يقرأ من «صورة ثابتة» مستقلة (ViewModel لكل وضع) تُملأ عند انتهاء البحث الحي،
#    فلا تتأثر بما يحدث في صفحات التجميع، وتبقى محفوظة في ذاكرة الهاتف حتى بعد إغلاق التطبيق.
#  * تُحذف الصورة: بزر «حذف الصورة»، أو تلقائياً عند بدء بحث حي جديد لنفس الوضع.
#  * أزرار «حفظ النتائج / المحفوظات» (استرجاع) و«حذف الصورة» ظاهرة في الشاشة الرئيسية.
#  * العرض ثنائي الأبعاد يبدأ من الأسفل (الصف 0 في الأسفل) تماماً كما في البحث الحي.
# ==============================================================================
_FP_PKG = "app/src/main/java/io/mycompany/gradiometer/"
_FP_FILE = _FP_PKG + "bluetooth/FinalPicture.kt"
_FP_STORE = _FP_PKG + "bluetooth/SurveyStore.kt"
_FP_MAIN = _FP_PKG + "MainActivity.kt"
_FP_FINAL = _FP_PKG + "bluetooth/FinalInspectionScreen.kt"

FILES[_FP_FILE] = r'''package io.mycompany.gradiometer.bluetooth

import android.content.Context
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.distinctUntilChanged
import kotlinx.coroutines.flow.map
import kotlinx.coroutines.withContext
import java.io.File

/** قلب الخريطة رأسياً للعرض فقط: الصف 0 (بداية البحث) يظهر في الأسفل كما في البحث الحي. التحليل والإحداثيات لا تتغير. */
internal fun FieldAnalysis.flippedVertically(): FieldAnalysis {
    val rows = matrix.size
    return FieldAnalysis(
        matrix = matrix.reversed(),
        lo = lo, hi = hi, min = min, max = max, mean = mean, std = std,
        peakRow = rows - 1 - peakRow, peakCol = peakCol, peakValue = peakValue,
        centroidRow = (rows - 1).toFloat() - centroidRow, centroidCol = centroidCol,
        ref = ref
    )
}

/** الصورة الثابتة للفحص النهائي: تُحفظ في ذاكرة التطبيق وتُستعاد عند فتح التطبيق، وتُحذف عندما تصبح فارغة. */
object FinalPicture {
    private fun file(ctx: Context, kind: String) = File(ctx.applicationContext.filesDir, "final_picture_$kind.json")

    private fun hasData(s1: List<FloatArray>) = s1.any { row -> row.any { it.isFinite() } }

    /** يستعيد الصورة المخزنة (إن وُجدت) ثم يُبقي الملف مطابقاً لحالة [vm] (حفظ عند التغيير، حذف عند الإفراغ). */
    suspend fun keepSynced(ctx: Context, kind: String, vm: GridScanViewModel) {
        val f = file(ctx, kind)
        if (!hasData(vm.ui.value.s1)) {
            val saved = withContext(Dispatchers.IO) { if (f.exists()) SurveyStore.load(f) else null }
            if (saved != null && hasData(saved.s1) && !hasData(vm.ui.value.s1)) {
                vm.loadSaved(saved.config, saved.s1, saved.s2)
            }
        }
        vm.ui.map { Triple(it.s1, it.s2, it.config) }.distinctUntilChanged().collect { (s1, s2, cfg) ->
            withContext(Dispatchers.IO) {
                try {
                    if (hasData(s1)) {
                        SurveyStore.saveAs(f, kind, "final_picture", cfg, s1, s2)
                    } else if (f.exists()) {
                        f.delete()
                    }
                } catch (_: Exception) {
                }
                Unit
            }
        }
    }
}
'''

# SurveyStore.saveAs: كتابة مسح في ملف محدد (خارج قائمة المحفوظات)
_zl_feature_patch(
    _FP_STORE,
    '    fun load(file: File): SavedSurvey? = try {\n',
    '''    /** يكتب مسحاً في ملف محدد (صورة الفحص النهائي الثابتة؛ لا تظهر في قائمة المحفوظات). */
    fun saveAs(file: File, kind: String, name: String, cfg: GridConfig, s1: List<FloatArray>, s2: List<FloatArray>) {
        val obj = JSONObject()
        obj.put("v", 1)
        obj.put("kind", kind)
        obj.put("name", name)
        obj.put("time", System.currentTimeMillis())
        obj.put(
            "config", JSONObject()
                .put("lines", cfg.lines)
                .put("pointsPerLine", cfg.pointsPerLine)
                .put("lineLengthM", cfg.lineLengthM.toString().toDouble())
                .put("lineSpacingM", cfg.lineSpacingM.toString().toDouble())
                .put("zigzag", cfg.zigzag)
        )
        obj.put("s1", toJson(s1))
        obj.put("s2", toJson(s2))
        file.parentFile?.mkdirs()
        file.writeText(obj.toString(), Charsets.UTF_8)
    }

    fun load(file: File): SavedSurvey? = try {
''',
    "FinalPicture: SurveyStore.saveAs")

# MainActivity: import + ViewModels الصورة الثابتة + ربط الحذف ببدء بحث جديد
_zl_feature_patch(
    _FP_MAIN,
    "import io.mycompany.gradiometer.bluetooth.LivePhase\n",
    "import io.mycompany.gradiometer.bluetooth.LivePhase\nimport io.mycompany.gradiometer.bluetooth.FinalPicture\n",
    "FinalPicture: MainActivity import")

_zl_feature_patch(
    _FP_MAIN,
    '                    val liveMagVm: LiveGridViewModel = viewModel(key = "livegrid_magnetometer")\n',
    '                    val liveMagVm: LiveGridViewModel = viewModel(key = "livegrid_magnetometer")\n'
    '\n'
    '                    // الصورة الثابتة للفحص النهائي (مستقلة عن صفحات التجميع، ومحفوظة في ذاكرة الهاتف)\n'
    '                    val finalGradVm: GridScanViewModel = viewModel(key = "final_gradiometer")\n'
    '                    val finalMagVm: GridScanViewModel = viewModel(key = "final_magnetometer")\n'
    '                    LaunchedEffect(finalGradVm) { FinalPicture.keepSynced(applicationContext, "gradiometer", finalGradVm) }\n'
    '                    LaunchedEffect(finalMagVm) { FinalPicture.keepSynced(applicationContext, "magnetometer", finalMagVm) }\n'
    '                    // بدء بحث حي جديد (أول مربع) يحذف الصورة السابقة لنفس الوضع\n'
    '                    LaunchedEffect(liveGradVm, finalGradVm) {\n'
    '                        liveGradVm.ui.map { it.phase == LivePhase.Running && it.filled == 0 }.distinctUntilChanged()\n'
    '                            .collect { if (it) finalGradVm.resetSession() }\n'
    '                    }\n'
    '                    LaunchedEffect(liveMagVm, finalMagVm) {\n'
    '                        liveMagVm.ui.map { it.phase == LivePhase.Running && it.filled == 0 }.distinctUntilChanged()\n'
    '                            .collect { if (it) finalMagVm.resetSession() }\n'
    '                    }\n',
    "FinalPicture: MainActivity picture ViewModels")

# عند انتهاء البحث الحي: املأ الصورة الثابتة أيضاً
_zl_feature_patch(
    _FP_MAIN,
    '                            if (isGrad) gradiometerVm.loadSaved(cfg, s1Rows, s2Rows)\n'
    '                            else magnetometerVm.loadSaved(cfg, s1Rows, s2Rows)\n',
    '                            if (isGrad) gradiometerVm.loadSaved(cfg, s1Rows, s2Rows)\n'
    '                            else magnetometerVm.loadSaved(cfg, s1Rows, s2Rows)\n'
    '                            if (isGrad) finalGradVm.loadSaved(cfg, s1Rows, s2Rows)\n'
    '                            else finalMagVm.loadSaved(cfg, s1Rows, s2Rows)\n',
    "FinalPicture: fill picture when live search finishes")

# الفحص النهائي يقرأ من الصورة الثابتة
_zl_feature_patch(
    _FP_MAIN,
    '                                gradiometerVm = gradiometerVm,\n'
    '                                magnetometerVm = magnetometerVm,\n'
    '                                initialMode =',
    '                                gradiometerVm = finalGradVm,\n'
    '                                magnetometerVm = finalMagVm,\n'
    '                                initialMode =',
    "FinalPicture: final inspection reads the fixed picture")

# FinalInspectionScreen: استيرادات + حالة الحذف
_zl_feature_patch(
    _FP_FINAL,
    "import androidx.compose.material3.Card\n",
    "import androidx.compose.material3.AlertDialog\nimport androidx.compose.material3.OutlinedButton\nimport androidx.compose.material3.Card\n",
    "FinalPicture: dialog imports")

_zl_feature_patch(
    _FP_FINAL,
    '    val activeSource = if (inspectMode == InspectionMode.GRADIOMETER) FieldSource.Gradient else FieldSource.S1\n',
    '    val activeSource = if (inspectMode == InspectionMode.GRADIOMETER) FieldSource.Gradient else FieldSource.S1\n'
    '    val activeVm = if (inspectMode == InspectionMode.GRADIOMETER) gradiometerVm else magnetometerVm\n'
    '    var confirmDelete by remember { mutableStateOf(false) }\n',
    "FinalPicture: active picture VM + delete state")

# عرض 2D من الأسفل للأعلى
_zl_feature_patch(
    _FP_FINAL,
    '    val bitmap = remember(analysis, colorScale, view3d) {\n'
    '        if (analysis != null && colorScale != null && !view3d) buildHeatBitmap(analysis, colorScale) else null\n'
    '    }\n',
    '    // للعرض فقط: الصف 0 (بداية البحث) في الأسفل كما في البحث الحي\n'
    '    val displayAnalysis = remember(analysis) { analysis?.flippedVertically() }\n'
    '    val bitmap = remember(displayAnalysis, colorScale, view3d) {\n'
    '        if (displayAnalysis != null && colorScale != null && !view3d) buildHeatBitmap(displayAnalysis, colorScale) else null\n'
    '    }\n',
    "FinalPicture: bottom-to-top 2D bitmap")

_zl_feature_patch(
    _FP_FINAL,
    '                        drawHeatmap2D(analysis, colorScale, bitmap, rows, cols, drawUi, null)\n',
    '                        drawHeatmap2D(displayAnalysis, colorScale, bitmap, rows, cols, GridScanUiState(), null)\n',
    "FinalPicture: bottom-to-top 2D drawing")

# صف الأزرار: حفظ / محفوظات (استرجاع) / حذف
_zl_feature_patch(
    _FP_FINAL,
    '        // ---- المنظر الرئيسي (يملأ المساحة المتاحة) ----\n',
    '        // ---- حفظ / استرجاع / حذف الصورة الثابتة ----\n'
    '        Row(\n'
    '            Modifier.fillMaxWidth(),\n'
    '            horizontalArrangement = Arrangement.spacedBy(6.dp),\n'
    '            verticalAlignment = Alignment.CenterVertically\n'
    '        ) {\n'
    '            SurveyArchiveBar(\n'
    '                activeVm,\n'
    '                if (inspectMode == InspectionMode.GRADIOMETER) "gradiometer" else "magnetometer",\n'
    '                Modifier.weight(2f)\n'
    '            )\n'
    '            OutlinedButton(\n'
    '                onClick = { confirmDelete = true },\n'
    '                enabled = !isDemo,\n'
    '                modifier = Modifier.weight(1f),\n'
    '                contentPadding = CompactButtonPadding\n'
    '            ) { Text("🗑 حذف الصورة", fontSize = d.font, maxLines = 1) }\n'
    '        }\n'
    '        if (confirmDelete) {\n'
    '            AlertDialog(\n'
    '                onDismissRequest = { confirmDelete = false },\n'
    '                title = { Text("حذف الصورة؟") },\n'
    '                text = { Text("ستُحذف الصورة الحالية من الفحص النهائي. لا يمكن استرجاعها إلا إن كنت قد حفظتها بزر «حفظ النتائج».") },\n'
    '                confirmButton = { TextButton(onClick = { activeVm.resetSession(); confirmDelete = false }) { Text("حذف") } },\n'
    '                dismissButton = { TextButton(onClick = { confirmDelete = false }) { Text("إلغاء") } }\n'
    '            )\n'
    '        }\n\n'
    '        // ---- المنظر الرئيسي (يملأ المساحة المتاحة) ----\n',
    "FinalPicture: save / restore / delete buttons")

# ترجمة النصوص الجديدة (عربي/إنجليزي)
_FP_MAP = _FP_PKG + "i18n/StringResourceMap.kt"
_FP_EN = "app/src/main/res/values/strings.xml"
_FP_AR = "app/src/main/res/values-ar/strings.xml"
_FP_ITEMS = (
    ("fi_delete_picture", "🗑 حذف الصورة", "🗑 Delete picture"),
    ("fi_delete_title", "حذف الصورة؟", "Delete the picture?"),
    ("fi_delete_message",
     "ستُحذف الصورة الحالية من الفحص النهائي. لا يمكن استرجاعها إلا إن كنت قد حفظتها بزر «حفظ النتائج».",
     "The current picture will be removed from the final inspection. It can only be restored if you saved it with the Save results button."),
)
for _n, _ar, _en in _FP_ITEMS:
    try:
        if _FP_MAP not in FILES or _FP_EN not in FILES or _FP_AR not in FILES:
            print(">> [WARNING] FinalPicture i18n: files missing")
            break
        if 'name="' + _n + '"' not in FILES[_FP_EN]:
            FILES[_FP_EN] = FILES[_FP_EN].replace("</resources>", '    <string name="' + _n + '">' + _en + '</string>\n</resources>', 1)
        if 'name="' + _n + '"' not in FILES[_FP_AR]:
            FILES[_FP_AR] = FILES[_FP_AR].replace("</resources>", '    <string name="' + _n + '">' + _ar + '</string>\n</resources>', 1)
        if ('"' + _ar + '" to R.string.') not in FILES[_FP_MAP]:
            _m = FILES[_FP_MAP]
            _e = _m.rfind("    )\n}")
            if _e < 0:
                print(">> [WARNING] FinalPicture i18n: map end not found")
                break
            FILES[_FP_MAP] = _m[:_e] + '        "' + _ar + '" to R.string.' + _n + ',\n' + _m[_e:]
    except Exception as _ex:
        print(">> [WARNING] FinalPicture i18n " + _n + ": " + repr(_ex))
print(">> FINAL PICTURE: fixed picture + delete + save/restore + bottom-to-top view.")


# ==============================================================================
# كشف نوع الجهاز من بيانات البلوتوث:
#   S1 فقط  -> ماغنومتر      |      S1_S2 / S1+S2 / S1-S2 / S1,S2 (أو S2 موجود) -> جراديومتر
#  * أسطر التعريف: TYPE=S1_S2 ، TYPE=GRAD ، DEVICE=S1+S2 ، أو سطر عناوين مثل  S1,S2,Roll,Pitch
#  * أسطر القراءات المسمّاة: S1:12,S2:34  أو  S1=12;S2=34  (كانت تفقد S2 سابقاً)
#  * الاختيار تلقائي فقط قبل بدء البحث، وزرّا الوضع يبقيان يدويين، ويظهر سطر «الكشف التلقائي».
# ==============================================================================
_DM_RAW = _FP_PKG + "bluetooth/RawMonitor.kt"
_DM_SVC = _FP_PKG + "bluetooth/BluetoothService.kt"
_DM_LIVE = _FP_PKG + "bluetooth/LiveSearchScreen.kt"

_zl_feature_patch(
    _DM_RAW,
    '''    fun consumeTypeLine(line: String): Boolean {
        val t = line.trim().uppercase().replace(" ", "")
        if (!t.startsWith("TYPE=") && !t.startsWith("TYPE:")) return false
        val v = t.substring(5)
        if (v.startsWith("GRAD")) deviceType.value = "GRAD"
        else if (v.startsWith("MAG")) deviceType.value = "MAG"
        note("نوع الجهاز المعلَن: " + v)
        return true
    }
''',
    '''    fun consumeTypeLine(line: String): Boolean {
        val t = line.trim().uppercase().replace(" ", "")
        if (t.isEmpty()) return false
        val prefixed = t.startsWith("TYPE=") || t.startsWith("TYPE:") || t.startsWith("DEVICE=") || t.startsWith("DEVICE:")
        val v = if (prefixed) t.substring(t.indexOfFirst { it == '=' || it == ':' } + 1) else t
        val kind = typeOf(v)
        if (kind != null) {
            deviceType.value = kind
            note("نوع الجهاز المعلَن: " + v)
            return true
        }
        if (prefixed && t.startsWith("TYPE")) { // TYPE=... غير معروف: يُستهلك ولا يُعامل كقراءة
            note("نوع الجهاز المعلَن: " + v)
            return true
        }
        return false
    }

    /** GRAD/MAG أو أسماء القنوات: S1 -> MAG ، وجود S2 (S1_S2 أو S1+S2 أو S1-S2 أو S1,S2…) -> GRAD. أرقام القراءات لا تطابق أبداً. */
    private fun typeOf(v: String): String? {
        if (v.startsWith("GRAD")) return "GRAD"
        if (v.startsWith("MAG")) return "MAG"
        val tokens = v.split('_', '+', '-', '&', ',', ';', '|', '/').filter { it.isNotEmpty() }
        if (tokens.isEmpty() || tokens.any { it != "S1" && it != "S2" && it != "ROLL" && it != "PITCH" && it != "TILT" }) return null
        return if ("S2" in tokens) "GRAD" else if ("S1" in tokens) "MAG" else null
    }
''',
    "DeviceMode: TYPE / headers S1, S1_S2, S1+S2")

_zl_feature_patch(
    _DM_SVC,
    '''        fun parseLine(raw: String): DoubleArray? {
            var line = raw.trim()
            if (line.isEmpty()) return null
''',
    '''        /** قراءات مسمّاة: S1:12,S2:34,Roll:1.2,Pitch:-0.5 (أو بـ =). تُرتَّب [S1,S2,Roll,Pitch] وتتوقف عند أول قناة ناقصة. null إن لم تكن كل الأجزاء مسمّاة. */
        private fun parseLabelled(line: String): DoubleArray? {
            val tokens = line.split(',', ';', '|', ' ', '\\t').filter { it.isNotBlank() }
            if (tokens.isEmpty()) return null
            val slots = arrayOfNulls<Double>(4)
            for (tk in tokens) {
                val sep = tk.indexOfFirst { it == ':' || it == '=' }
                if (sep <= 0) return null
                val idx = when (tk.substring(0, sep).uppercase()) {
                    "S1" -> 0
                    "S2" -> 1
                    "ROLL" -> 2
                    "PITCH" -> 3
                    else -> return null
                }
                slots[idx] = tk.substring(sep + 1).toDoubleOrNull() ?: return null
            }
            val out = ArrayList<Double>()
            for (s in slots) out.add(s ?: break)
            return if (out.isEmpty()) null else out.toDoubleArray()
        }

        fun parseLine(raw: String): DoubleArray? {
            var line = raw.trim()
            if (line.isEmpty()) return null
            parseLabelled(line)?.let { return it }
''',
    "DeviceMode: labelled readings S1:12,S2:34")

_zl_feature_patch(
    _DM_LIVE,
    '''    LaunchedEffect(detectedMode) {
        if (detectedMode != null && detectedMode != mode && g.phase == LivePhase.Idle) onModeChange(detectedMode)
    }
''',
    '''    LaunchedEffect(detectedMode) {
        if (detectedMode != null && detectedMode != mode && g.phase == LivePhase.Idle) onModeChange(detectedMode)
    }
    val autoDetectedText: String? = when (detectedMode) {
        LiveMode.GRADIOMETER -> "الكشف التلقائي: جراديومتر (S1 + S2)"
        LiveMode.MAGNETOMETER -> "الكشف التلقائي: ماغنومتر (S1)"
        null -> null
    }
''',
    "DeviceMode: detected text")

_zl_feature_patch(
    _DM_LIVE,
    '''        if (conradActive) {
            Text(
                if (mode == LiveMode.GRADIOMETER) "كونراد GR-3''',
    '''        if (autoDetectedText != null && !conradActive) {
            Text(
                autoDetectedText,
                style = MaterialTheme.typography.bodySmall,
                color = MaterialTheme.colorScheme.primary
            )
        }
        if (conradActive) {
            Text(
                if (mode == LiveMode.GRADIOMETER) "كونراد GR-3''',
    "DeviceMode: show detected text")

for _n, _ar, _en in (
    ("live_auto_grad", "الكشف التلقائي: جراديومتر (S1 + S2)", "Auto-detected: Gradiometer (S1 + S2)"),
    ("live_auto_mag", "الكشف التلقائي: ماغنومتر (S1)", "Auto-detected: Magnetometer (S1)"),
):
    try:
        if 'name="' + _n + '"' not in FILES[_FP_EN]:
            FILES[_FP_EN] = FILES[_FP_EN].replace("</resources>", '    <string name="' + _n + '">' + _en + '</string>\n</resources>', 1)
        if 'name="' + _n + '"' not in FILES[_FP_AR]:
            FILES[_FP_AR] = FILES[_FP_AR].replace("</resources>", '    <string name="' + _n + '">' + _ar + '</string>\n</resources>', 1)
        if ('"' + _ar + '" to R.string.') not in FILES[_FP_MAP]:
            _m = FILES[_FP_MAP]
            _e = _m.rfind("    )\n}")
            FILES[_FP_MAP] = _m[:_e] + '        "' + _ar + '" to R.string.' + _n + ',\n' + _m[_e:]
    except Exception as _ex:
        print(">> [WARNING] DeviceMode i18n " + _n + ": " + repr(_ex))
print(">> DEVICE MODE: S1 -> magnetometer, S1_S2 / S1+S2 -> gradiometer (auto, before search starts).")


# ==============================================================================
# FINAL INSPECTION: تكبير/تصغير بإصبعين + نقر على الخريطة لإظهار بيانات الهدف (العمق وغيره)
#   - يعمل في عرض 2D فقط؛ عرض 3D ومنطق التحليل والتدوير كما هي بلا تغيير.
# ==============================================================================
_FI_TAP_KEY = _FP_FINAL

_zl_feature_patch(
    _FI_TAP_KEY,
    '''import androidx.compose.foundation.gestures.detectTransformGestures
''',
    '''import androidx.compose.foundation.clickable
import androidx.compose.foundation.gestures.detectTapGestures
import androidx.compose.foundation.gestures.detectTransformGestures
''',
    "FinalInspection tap/zoom: gesture imports")

_zl_feature_patch(
    _FI_TAP_KEY,
    '''import androidx.compose.ui.graphics.Brush
''',
    '''import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.drawscope.withTransform
''',
    "FinalInspection tap/zoom: graphics imports")

_zl_feature_patch(
    _FI_TAP_KEY,
    '''import kotlin.math.pow
''',
    '''import kotlin.math.abs
import kotlin.math.pow
''',
    "FinalInspection tap/zoom: abs import")

_zl_feature_patch(
    _FI_TAP_KEY,
    '''import kotlin.math.sin
''',
    '''import kotlin.math.sin
import kotlin.math.sqrt
''',
    "FinalInspection tap/zoom: sqrt import")

_zl_feature_patch(
    _FI_TAP_KEY,
    '''    // زر الرجوع في الهاتف يغلق صفحة الإعدادات بدل الخروج من التبويب
    BackHandler(enabled = showSettings) { showSettings = false }
''',
    '''    // ---- تكبير/تصغير بإصبعين + نقر على الخريطة لإظهار بيانات الهدف ----
    var fiScale by remember { mutableFloatStateOf(1f) }
    var fiPan by remember { mutableStateOf(Offset.Zero) }
    var fiTap by remember(analysis) { mutableStateOf<Pair<Int, Int>?>(null) }   // (صف، عمود) في إحداثيات التحليل الأصلية
    var fiTapLower by remember { mutableStateOf(false) }                        // النقرة في النصف السفلي؟ (يُوضع المربع في الأعلى)

    // زر الرجوع في الهاتف يغلق صفحة الإعدادات بدل الخروج من التبويب
    BackHandler(enabled = showSettings) { showSettings = false }
''',
    "FinalInspection tap/zoom: state")

_zl_feature_patch(
    _FI_TAP_KEY,
    '''                    Canvas(Modifier.fillMaxSize()) {
                        drawHeatmap2D(displayAnalysis, colorScale, bitmap, rows, cols, GridScanUiState(), null)
                    }
''',
    '''                    Canvas(
                        Modifier
                            .fillMaxSize()
                            // تكبير/تصغير بإصبعين وتحريك الصورة وهي مكبّرة
                            .pointerInput(analysis) {
                                detectTransformGestures { centroid, pan, zoomChange, _ ->
                                    val cx = size.width / 2f
                                    val cy = size.height / 2f
                                    val old = fiScale
                                    val ns = (old * zoomChange).coerceIn(1f, 8f)
                                    val k = ns / old
                                    // التكبير حول موضع الإصبعين: تبقى النقطة تحتهما ثابتة
                                    val tx = (centroid.x - cx) - ((centroid.x - cx) - fiPan.x) * k + pan.x
                                    val ty = (centroid.y - cy) - ((centroid.y - cy) - fiPan.y) * k + pan.y
                                    val mx = cx * (ns - 1f)
                                    val my = cy * (ns - 1f)
                                    fiScale = ns
                                    fiPan = if (ns <= 1.001f) Offset.Zero
                                    else Offset(tx.coerceIn(-mx, mx), ty.coerceIn(-my, my))
                                }
                            }
                            // نقرة بإصبع واحد على مكان الهدف المشكوك: يظهر مربع بياناته
                            .pointerInput(analysis, rows, cols) {
                                detectTapGestures { p ->
                                    val s = fiScale
                                    val cx = size.width / 2f
                                    val cy = size.height / 2f
                                    val px = (p.x - cx - fiPan.x) / s + cx
                                    val py = (p.y - cy - fiPan.y) / s + cy
                                    val c = (px / size.width * cols).toInt()
                                    val dr = (py / size.height * rows).toInt()
                                    if (px >= 0f && py >= 0f && c in 0 until cols && dr in 0 until rows) {
                                        fiTap = (rows - 1 - dr) to c   // الخريطة مقلوبة رأسياً للعرض فقط
                                        fiTapLower = p.y > size.height / 2f
                                    }
                                }
                            }
                    ) {
                        withTransform({
                            translate(fiPan.x, fiPan.y)
                            scale(fiScale, fiScale, pivot = center)
                        }) {
                            drawHeatmap2D(
                                displayAnalysis, colorScale, bitmap, rows, cols, GridScanUiState(),
                                fiTap?.let { (r, c) -> (rows - 1 - r) to c }
                            )
                        }
                    }
                    fiTap?.let { (r, c) ->
                        if (r in 0 until rows && c in 0 until cols) {
                            FiTapBox(
                                a = analysis, cfg = cfg, d = depth, row = r, col = c,
                                onClose = { fiTap = null },
                                modifier = Modifier
                                    .align(if (fiTapLower) Alignment.TopCenter else Alignment.BottomCenter)
                                    .padding(start = 6.dp, end = 6.dp, bottom = 6.dp, top = if (isDemo && fiTapLower) 34.dp else 6.dp)
                            )
                        }
                    }
''',
    "FinalInspection tap/zoom: 2D canvas gestures + box")

_zl_feature_patch(
    _FI_TAP_KEY,
    '''@Composable
private fun FiSummary(a: FieldAnalysis''',
    '''/** مربع بيانات النقطة المنقورة: الموضع والإحداثيات والقيمة، وإن كانت ضمن منطقة الهدف المشكوك فيه فمعها العمق المقدَّر. النقر عليه يغلقه. */
@Composable
private fun FiTapBox(
    a: FieldAnalysis, cfg: GridConfig, d: DepthEstimate?,
    row: Int, col: Int, onClose: () -> Unit, modifier: Modifier = Modifier
) {
    val cols = a.matrix[0].size
    fun xM(c: Float) = c / (cols - 1).coerceAtLeast(1) * cfg.lineLengthM
    fun yM(r: Float) = r * cfg.lineSpacingM
    val v = a.matrix[row][col]
    val dev = v - a.ref
    val pd = a.peakValue - a.ref
    // نفس معيار المركز المقدَّر: نفس إشارة الذروة وبانحراف لا يقل عن نصفها
    val inTarget = v.isFinite() && dev * pd > 0f && abs(dev) >= 0.5f * abs(pd)
    val x = xM(col.toFloat())
    val y = yM(row.toFloat())
    val dx = x - xM(a.peakCol.toFloat())
    val dy = y - yM(a.peakRow.toFloat())
    val ok = d?.takeIf { it.depthM.isFinite() }
    Card(
        modifier.clickable(onClick = onClose),
        colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.primaryContainer.copy(alpha = 0.95f))
    ) {
        Column(Modifier.padding(horizontal = 10.dp, vertical = 6.dp), verticalArrangement = Arrangement.spacedBy(2.dp)) {
            Text(
                stringResource(if (inTarget) R.string.fi_tap_title_target else R.string.fi_tap_title_outside),
                style = MaterialTheme.typography.labelLarge,
                fontWeight = FontWeight.Bold
            )
            Text(stringResource(R.string.fi_tap_position, row + 1, col + 1), style = MaterialTheme.typography.bodySmall)
            Text(stringResource(R.string.fi_tap_coords, x, y), style = MaterialTheme.typography.bodySmall, fontFamily = FontFamily.Monospace)
            if (v.isFinite()) {
                Text(stringResource(R.string.fi_tap_value, v, dev), style = MaterialTheme.typography.bodySmall, fontFamily = FontFamily.Monospace)
            }
            if (inTarget) {
                if (ok != null) {
                    Text(
                        stringResource(R.string.fi_tap_depth, ok.depthM),
                        style = MaterialTheme.typography.bodyMedium,
                        fontWeight = FontWeight.Bold,
                        fontFamily = FontFamily.Monospace
                    )
                    Text(stringResource(R.string.fi_tap_depth_range, ok.minDepthM, ok.maxDepthM), style = MaterialTheme.typography.bodySmall, fontFamily = FontFamily.Monospace)
                } else {
                    Text(stringResource(R.string.fi_tap_depth_na), style = MaterialTheme.typography.bodySmall)
                }
            } else {
                Text(stringResource(R.string.fi_tap_distance, sqrt(dx * dx + dy * dy)), style = MaterialTheme.typography.bodySmall, fontFamily = FontFamily.Monospace)
            }
        }
    }
}

@Composable
private fun FiSummary(a: FieldAnalysis''',
    "FinalInspection tap/zoom: FiTapBox composable")

for _n, _ar, _en in (
    ("fi_tap_title_target", "🎯 هدف مشكوك", "🎯 Suspected target"),
    ("fi_tap_title_outside", "📍 نقطة خارج الهدف", "📍 Point outside the target"),
    ("fi_tap_position", "الخط %1$d • النقطة %2$d", "Line %1$d • Point %2$d"),
    ("fi_tap_coords", "x %1$.2f م • y %2$.2f م", "x %1$.2f m • y %2$.2f m"),
    ("fi_tap_value", "القيمة: %1$.1f (انحراف %2$+.1f)", "Value: %1$.1f (deviation %2$+.1f)"),
    ("fi_tap_depth", "العمق المقدَّر: %1$.2f م", "Estimated depth: %1$.2f m"),
    ("fi_tap_depth_range", "المدى: %1$.2f – %2$.2f م", "Range: %1$.2f – %2$.2f m"),
    ("fi_tap_depth_na", "العمق المقدَّر: —", "Estimated depth: —"),
    ("fi_tap_distance", "يبعد %1$.2f م عن الذروة", "%1$.2f m from the peak"),
):
    try:
        if 'name="' + _n + '"' not in FILES[_FP_EN]:
            FILES[_FP_EN] = FILES[_FP_EN].replace("</resources>", '    <string name="' + _n + '">' + _en + '</string>\n</resources>', 1)
        if 'name="' + _n + '"' not in FILES[_FP_AR]:
            FILES[_FP_AR] = FILES[_FP_AR].replace("</resources>", '    <string name="' + _n + '">' + _ar + '</string>\n</resources>', 1)
    except Exception as _ex:
        print(">> [WARNING] FinalInspection tap/zoom i18n " + _n + ": " + repr(_ex))
print(">> FINAL INSPECTION: tap a spot for target data (depth...) + pinch to zoom/pan the 2D map.")


# ==============================================================================
# FINAL INSPECTION 3D: نفس النقر لإظهار بيانات الهدف (التكبير بإصبعين موجود أصلاً في 3D)
# ==============================================================================
_zl_feature_patch(_FI_TAP_KEY, '''import androidx.compose.ui.graphics.Brush
''', '''import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
''', "FinalInspection 3D tap: Color import")
_zl_feature_patch(_FI_TAP_KEY, '''import kotlin.math.abs
''', '''import kotlin.math.abs
import kotlin.math.cos
''', "FinalInspection 3D tap: cos import")
_zl_feature_patch(_FI_TAP_KEY, '''import kotlin.math.sqrt
''', '''import kotlin.math.max
import kotlin.math.min
import kotlin.math.sign
import kotlin.math.sqrt
''', "FinalInspection 3D tap: max/min/sign imports")

_zl_feature_patch(
    _FI_TAP_KEY,
    '''                            }
                    ) {
                        drawScene3D(analysis, colorScale, cfg, mode3d, isolate / 100f, yaw, pitch, zoom)
                    }
''',
    '''                            }
                            // نقرة بإصبع واحد: اختيار أقرب خلية على المجسّم وإظهار بياناتها
                            .pointerInput(analysis, rows, cols) {
                                detectTapGestures { p ->
                                    val pr = fiProj3D(analysis, cfg, mode3d, isolate / 100f, yaw, pitch, zoom, size.width.toFloat(), size.height.toFloat())
                                    fiPick3D(pr, rows, cols, p)?.let { fiTap = it }
                                }
                            }
                    ) {
                        drawScene3D(analysis, colorScale, cfg, mode3d, isolate / 100f, yaw, pitch, zoom)
                        fiTap?.let { (r, c) ->
                            if (r in 0 until rows && c in 0 until cols) {
                                val pt = fiProj3D(analysis, cfg, mode3d, isolate / 100f, yaw, pitch, zoom, size.width, size.height).point(r, c)
                                if (pt != null) {
                                    drawCircle(Color.Black, 12f, pt)
                                    drawCircle(Color(0xFFFFEB3B), 8f, pt)
                                }
                            }
                        }
                    }
                    fiTap?.let { (r, c) ->
                        if (r in 0 until rows && c in 0 until cols) {
                            FiTapBox(
                                a = analysis, cfg = cfg, d = depth, row = r, col = c,
                                onClose = { fiTap = null },
                                modifier = Modifier
                                    .align(Alignment.TopCenter)
                                    .padding(start = 6.dp, end = 6.dp, bottom = 6.dp, top = if (isDemo) 34.dp else 6.dp)
                            )
                        }
                    }
''',
    "FinalInspection 3D tap: canvas tap + marker + box")

_zl_feature_patch(
    _FI_TAP_KEY,
    '''/** مربع بيانات النقطة المنقورة''',
    '''/** إسقاط المشهد ثلاثي الأبعاد (نفس معادلات drawScene3D) لمعرفة موضع كل خلية على الشاشة عند النقر. */
private class Fi3DProj(
    val a: FieldAnalysis, val cellX: Float, val cellY: Float, val extX: Float, val extY: Float,
    val screen: (Float, Float, Float) -> Offset, val zOf: (Float) -> Float
) {
    fun point(r: Int, c: Int): Offset? {
        val v = a.matrix[r][c]
        if (!v.isFinite()) return null
        return screen(c * cellX + cellX / 2f - extX / 2f, r * cellY + cellY / 2f - extY / 2f, zOf(v - a.ref))
    }
}

private fun fiProj3D(
    a: FieldAnalysis, cfg: GridConfig, mode: View3DMode, isolate: Float,
    yawDeg: Float, pitchDeg: Float, zoom: Float, w: Float, h: Float
): Fi3DProj {
    val rows = a.matrix.size
    val cols = a.matrix[0].size
    val cellX = cfg.lineLengthM / (cols - 1).coerceAtLeast(1)
    val cellY = cfg.lineSpacingM
    val extX = cellX * cols
    val extY = cellY * rows
    var maxAbs = 1e-6f
    for (row in a.matrix) for (v in row) if (v.isFinite()) maxAbs = max(maxAbs, abs(v - a.ref))
    val hMax = 0.35f * max(extX, extY)
    val thr = isolate.coerceIn(0f, 0.95f)
    val yaw = yawDeg * 0.017453292f
    val pitch = pitchDeg.coerceIn(0f, 90f) * 0.017453292f
    val cy = cos(yaw)
    val sy = sin(yaw)
    val cp = cos(pitch)
    val sp = sin(pitch)
    val soilDepth = hMax + 0.15f * max(extX, extY)
    val zBot = -soilDepth
    val zTopRange = hMax * 1.2f
    val zc = (zTopRange + zBot) / 2f
    val zSpan = zTopRange - zBot
    val radius = 0.5f * sqrt(extX * extX + extY * extY + zSpan * zSpan)
    val s = min(w, h) / (2f * radius * 1.05f) * zoom
    val ox = w / 2f
    val oy = h / 2f
    return Fi3DProj(
        a, cellX, cellY, extX, extY,
        screen = { x, y, z ->
            val y1 = x * sy + y * cy
            Offset(ox + (x * cy - y * sy) * s, oy - (y1 * sp + (z - zc) * cp) * s)
        },
        zOf = { d ->
            if (mode == View3DMode.Bars) d / maxAbs * hMax
            else {
                val u = abs(d) / maxAbs
                if (u < thr) 0f else sign(d) * (u - thr) / (1f - thr) * hMax
            }
        }
    )
}

private fun fiPick3D(p: Fi3DProj, rows: Int, cols: Int, tap: Offset): Pair<Int, Int>? {
    var best: Pair<Int, Int>? = null
    var bd = Float.MAX_VALUE
    for (r in 0 until rows) for (c in 0 until cols) {
        val pt = p.point(r, c) ?: continue
        val dx = pt.x - tap.x
        val dy = pt.y - tap.y
        val dd = dx * dx + dy * dy
        if (dd < bd) { bd = dd; best = r to c }
    }
    return best
}

/** مربع بيانات النقطة المنقورة''',
    "FinalInspection 3D tap: projection helpers")
print(">> FINAL INSPECTION 3D: tap a spot on the 3D model for target data.")


# ==============================================================================
# METAL DETECTOR: مصدر «🎧 صوت» — يحلّل نغمة الكاشف عبر الميكروفون/دخل الصوت ويعرضها كـ Δf في نفس الأوسيلوسكوب والألوان.
#   (أندرويد لا يتيح استقبال صوت A2DP من جهاز بلوتوث، فالصوت يُلتقط من الميكروفون أو دخل سلكي/USB.)
# ==============================================================================
_MD_KEY = "app/src/main/java/io/mycompany/gradiometer/bluetooth/MetalDetectorScreen.kt"
_MD_MANIFEST = "app/src/main/AndroidManifest.xml"

_zl_feature_patch(_MD_MANIFEST,
    '''    <uses-permission android:name="android.permission.INTERNET" />
''',
    '''    <uses-permission android:name="android.permission.INTERNET" />
    <uses-permission android:name="android.permission.RECORD_AUDIO" />
''', "MetalDetector audio: RECORD_AUDIO permission")
_zl_feature_patch(_MD_MANIFEST,
    '''    <uses-feature android:name="android.hardware.bluetooth" android:required="false" />
''',
    '''    <uses-feature android:name="android.hardware.bluetooth" android:required="false" />
    <uses-feature android:name="android.hardware.microphone" android:required="false" />
''', "MetalDetector audio: microphone feature")

_zl_feature_patch(_MD_KEY,
    '''import java.util.Locale
import kotlin.math.max
''',
    '''import android.Manifest
import android.annotation.SuppressLint
import android.content.pm.PackageManager
import android.media.AudioFormat
import android.media.AudioRecord
import android.media.MediaRecorder
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.core.content.ContextCompat
import androidx.compose.ui.platform.LocalContext
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.isActive
import kotlinx.coroutines.withContext
import java.util.Locale
import kotlin.math.max
import kotlin.math.sqrt
''', "MetalDetector audio: imports")

_zl_feature_patch(_MD_KEY,
    '''    val mode = DetMode.values().firstOrNull { it.name == manualName }
        ?: remember(readings) { readings.asReversed().firstNotNullOfOrNull { modeOf(it.rawText) } }
        ?: DetMode.PI

    val samples = remember(readings, mode) { readings.takeLast(120).map { decode(it, mode) } }
''',
    '''    // ---- مصدر الصوت 🎧: نغمة الكاشف عبر الميكروفون/دخل الصوت تُحوَّل إلى أسطر MODE=BFO;F1=نغمة;F2=خط الأساس ----
    val ctx = LocalContext.current
    val audioOn = manualName == "AUDIO"
    var audioReadings by remember { mutableStateOf<List<GradiometerReading>>(emptyList()) }
    val micLauncher = rememberLauncherForActivityResult(ActivityResultContracts.RequestPermission()) { granted ->
        if (granted) manualName = "AUDIO"
    }
    LaunchedEffect(audioOn) {
        if (audioOn) {
            audioReadings = emptyList()
            var base = Float.NaN
            runAudioPitch { f ->
                base = if (base.isNaN()) f else base + (f - base) * 0.02f   // خط أساس بطيء = نغمة الصمت/العتبة
                val raw = String.format(Locale.US, "MODE=BFO;F1=%.1f;F2=%.1f", f, base)
                audioReadings = (audioReadings + GradiometerReading(
                    System.currentTimeMillis(), doubleArrayOf(f.toDouble(), base.toDouble()), raw
                )).takeLast(120)
            }
        }
    }
    val src = if (audioOn) audioReadings else readings

    val mode = if (audioOn) DetMode.BFO else (DetMode.values().firstOrNull { it.name == manualName }
        ?: remember(src) { src.asReversed().firstNotNullOfOrNull { modeOf(it.rawText) } }
        ?: DetMode.PI)

    val samples = remember(src, mode) { src.takeLast(120).map { decode(it, mode) } }
''', "MetalDetector audio: source selection")

_zl_feature_patch(_MD_KEY,
    '''manualName = manualName, onManual = { manualName = it }, onCfg = { showCfg = true },''',
    '''manualName = manualName,
                onManual = { n ->
                    if (n == "AUDIO" && ContextCompat.checkSelfPermission(ctx, Manifest.permission.RECORD_AUDIO) != PackageManager.PERMISSION_GRANTED) {
                        micLauncher.launch(Manifest.permission.RECORD_AUDIO)
                    } else manualName = n
                },
                onCfg = { showCfg = true },''', "MetalDetector audio: permission-aware chip")

_zl_feature_patch(_MD_KEY,
    '''listOf("AUTO", "PI", "VLF", "BFO").forEach { n ->''',
    '''listOf("AUTO", "PI", "VLF", "BFO", "AUDIO").forEach { n ->''', "MetalDetector audio: chip list")
_zl_feature_patch(_MD_KEY,
    '''                ToolChip(n, manualName == n) { onManual(n) }''',
    '''                ToolChip(if (n == "AUDIO") "🎧" else n, manualName == n) { onManual(n) }''', "MetalDetector audio: chip label")

_zl_feature_patch(_MD_KEY,
    '''@Composable
private fun ToolChip(''',
    '''/** يلتقط الصوت (16kHz أحادي) ويستخرج النغمة الأساسية كل ~128ms؛ يتوقف عند إلغاء الـ coroutine. الصمت لا يُرسل شيئاً. */
@SuppressLint("MissingPermission")
private suspend fun runAudioPitch(onPitch: (Float) -> Unit) = withContext(Dispatchers.IO) {
    val sr = 16000
    val frame = 2048
    val minBuf = AudioRecord.getMinBufferSize(sr, AudioFormat.CHANNEL_IN_MONO, AudioFormat.ENCODING_PCM_16BIT)
    val rec = try {
        AudioRecord(MediaRecorder.AudioSource.MIC, sr, AudioFormat.CHANNEL_IN_MONO, AudioFormat.ENCODING_PCM_16BIT, max(minBuf, frame * 4))
    } catch (e: Exception) {
        return@withContext
    }
    if (rec.state != AudioRecord.STATE_INITIALIZED) {
        rec.release()
        return@withContext
    }
    try {
        rec.startRecording()
        val buf = ShortArray(frame)
        while (isActive) {
            var got = 0
            while (got < frame && isActive) {
                val n = rec.read(buf, got, frame - got)
                if (n <= 0) break
                got += n
            }
            if (got < frame) break
            audioPitchHz(buf, frame, sr)?.let(onPitch)
        }
    } catch (_: Exception) {
    } finally {
        try { rec.stop() } catch (_: Exception) {}
        rec.release()
    }
}

/** النغمة الأساسية بالارتباط الذاتي (100–4000Hz) مع استيفاء قمي؛ null إن كان الصوت خافتاً أو غير دوري. */
private fun audioPitchHz(buf: ShortArray, n: Int, sr: Int): Float? {
    var e0 = 0.0
    for (i in 0 until n) e0 += buf[i].toDouble() * buf[i]
    if (sqrt(e0 / n) < 200.0) return null
    val minLag = sr / 4000
    val maxLag = sr / 100
    val c = DoubleArray(maxLag + 2)
    for (lag in minLag - 1..maxLag + 1) {
        var s = 0.0
        for (i in 0 until n - lag) s += buf[i].toDouble() * buf[i + lag]
        c[lag] = s
    }
    for (lag in minLag..maxLag) {
        if (c[lag] > 0.4 * e0 && c[lag] > c[lag - 1] && c[lag] >= c[lag + 1]) {
            val den = c[lag - 1] - 2 * c[lag] + c[lag + 1]
            val shift = if (den != 0.0) 0.5 * (c[lag - 1] - c[lag + 1]) / den else 0.0
            return (sr / (lag + shift)).toFloat()
        }
    }
    return null
}

@Composable
private fun ToolChip(''', "MetalDetector audio: capture + pitch functions")
print(">> METAL DETECTOR: audio (🎧) source added - pitch from microphone/audio input shown as delta-f.")


# ==============================================================================
# BLUETOOTH COMPATIBILITY: support many more module models (Classic + BLE)
#  * BLE: prefer well-known UART profiles in auto-detect (Nordic NUS, HM-10/FFE0, ISSC/RN487x, Laird, FFF0)
#  * BLE: request MTU 247 before discovery (ESP32/NimBLE truncate notifications longer than MTU-3 = 20 bytes)
#  * BLE: detect link loss after connect (state becomes Error instead of staying "Connected")
#  * Lines may end with \n, \r or \r\n
#  * Classic SPP: fall back to an insecure RFCOMM socket (HC-05/JDY/older ESP32 stacks)
#  * More name hints in the paired-device list (HC-05, HM-10, JDY, BT05, ...)
# ==============================================================================
_BC_BLE = "app/src/main/java/io/mycompany/gradiometer/bluetooth/BleGattTransport.kt"
_BC_SVC = "app/src/main/java/io/mycompany/gradiometer/bluetooth/BluetoothService.kt"
_BC_VM = "app/src/main/java/io/mycompany/gradiometer/bluetooth/BluetoothControlViewModel.kt"

_zl_feature_patch(_BC_BLE,
    "/** BLE GATT transport with configurable service/characteristic UUIDs. */\n",
    r'''/** UART-over-BLE profiles of common modules; preferred by auto-detect when the typed UUIDs do not match. */
private val KNOWN_UART_SERVICES = listOf(
    "6e400001-b5a3-f393-e0a9-e50e24dcca9e", // Nordic UART (ESP32/NimBLE/nRF52 sketches)
    "0000ffe0-0000-1000-8000-00805f9b34fb", // HM-10 / CC2541 / AT-09 / JDY
    "49535343-fe7d-4ae5-8fa9-9fafd205e455", // ISSC / Microchip RN4870-RN487x
    "569a1101-b87f-490c-92cb-11ba5ea5167c", // Laird VSP
    "0000fff0-0000-1000-8000-00805f9b34fb"  // generic FFF0 modules
)

/** BLE GATT transport with configurable service/characteristic UUIDs. */
''',
    "BT compat: known UART service list")

_zl_feature_patch(_BC_BLE,
    "                            .flatMap { s -> s.characteristics }\n",
    r'''                            .sortedBy { s -> KNOWN_UART_SERVICES.indexOf(s.uuid.toString().lowercase()).let { if (it < 0) Int.MAX_VALUE else it } }
                            .flatMap { s -> s.characteristics }
''',
    "BT compat: prefer known UART services in auto-detect")

_zl_feature_patch(_BC_BLE,
    "    private val pending = StringBuilder()\n",
    r'''    private val pending = StringBuilder()
    private var discovering = false
    /** يُستدعى مرة واحدة لكل اتصال (بعد تفاوض MTU أو بعد المهلة) */
    @Synchronized private fun startDiscovery(g: BluetoothGatt) {
        if (discovering) return
        discovering = true
        g.discoverServices()
    }
    /** يُستدعى عند انقطاع الاتصال بعد نجاحه لتحديث حالة التطبيق */
    var onClosed: (() -> Unit)? = null
''',
    "BT compat: discovery guard + onClosed")

_zl_feature_patch(_BC_BLE,
    "                        g.discoverServices()\n                    } else if (newState == BluetoothProfile.STATE_DISCONNECTED) {",
    r'''                        // MTU أكبر: ESP32 يقصّ الإشعار الأطول من MTU-3 (20 بايتاً افتراضياً) فتضيع الأسطر
                        if (g.requestMtu(247)) {
                            android.os.Handler(android.os.Looper.getMainLooper()).postDelayed({ startDiscovery(g) }, 2000)
                        } else startDiscovery(g)
                    } else if (newState == BluetoothProfile.STATE_DISCONNECTED) {''',
    "BT compat: request MTU before service discovery")

_zl_feature_patch(_BC_BLE,
    "                override fun onServicesDiscovered(g: BluetoothGatt, status: Int) {\n",
    r'''                override fun onMtuChanged(g: BluetoothGatt, mtu: Int, status: Int) { startDiscovery(g) }

                override fun onServicesDiscovered(g: BluetoothGatt, status: Int) {
''',
    "BT compat: onMtuChanged")

_zl_feature_patch(_BC_BLE,
    'if (continuation.isActive) continuation.resume(Result.failure(IllegalStateException("BLE connection status=$status")))',
    'if (continuation.isActive) continuation.resume(Result.failure(IllegalStateException("BLE connection status=$status"))) else onClosed?.invoke()',
    "BT compat: link loss (status error)")
_zl_feature_patch(_BC_BLE,
    'if (continuation.isActive) continuation.resume(Result.failure(IllegalStateException("BLE disconnected")))',
    'if (continuation.isActive) continuation.resume(Result.failure(IllegalStateException("BLE disconnected"))) else onClosed?.invoke()',
    "BT compat: link loss (disconnected)")

_zl_feature_patch(_BC_BLE,
    "synchronized(this) { pending.clear(); buffers.clear(); lastLines.clear(); notifyOrder = emptyList() }",
    "synchronized(this) { pending.clear(); buffers.clear(); lastLines.clear(); notifyOrder = emptyList(); discovering = false }",
    "BT compat: reset discovery flag")

_zl_feature_patch(_BC_BLE,
    "            if (c == '\\n') {\n                val line = buf.toString().trim()",
    "            if (c == '\\n' || c == '\\r') {\n                val line = buf.toString().trim()",
    "BT compat: CR / CRLF line endings")
_zl_feature_patch(_BC_BLE,
    "} else if (c != '\\r' && buf.length < 4096) buf.append(c)",
    "} else if (buf.length < 4096) buf.append(c)",
    "BT compat: CR line endings (2)")

_zl_feature_patch(_BC_SVC,
    "        val transport = BleGattTransport(appContext) { line -> emitIncomingLine(line) }\n        bleTransport = transport\n",
    r'''        val transport = BleGattTransport(appContext) { line -> emitIncomingLine(line) }
        transport.onClosed = { if (_state.value is BtState.Connected) _state.value = BtState.Error("انقطع اتصال BLE") }
        bleTransport = transport
''',
    "BT compat: BLE link-loss state")

_zl_feature_patch(_BC_SVC,
    "            val s = device.createRfcommSocketToServiceRecord(SPP_UUID)\n            s.connect() // blocking\n",
    r'''            // بعض الوحدات (HC-05/JDY/ESP32 القديم) ترفض الاتصال الآمن: نجرّب الآمن ثم غير الآمن
            val first = device.createRfcommSocketToServiceRecord(SPP_UUID)
            val s = try {
                first.connect() // blocking
                first
            } catch (e: IOException) {
                try { first.close() } catch (_: IOException) {}
                device.createInsecureRfcommSocketToServiceRecord(SPP_UUID).also { it.connect() }
            }
''',
    "BT compat: Classic SPP insecure fallback")

_zl_feature_patch(_BC_VM,
    '                name.contains("Conrad", ignoreCase = true)\n}',
    '                name.contains("Conrad", ignoreCase = true) ||\n'
    '                listOf("HC-05", "HC-06", "HC-08", "HM-10", "JDY", "BT05", "AT-09", "SPP", "BLE", "PI_Detector")\n'
    '                    .any { name.contains(it, ignoreCase = true) }\n}',
    "BT compat: more device-name hints")
print(">> Bluetooth compatibility patch processed.")


# ==============================================================================
# Live search: professional-detector style map (Elite 3D / Ger Detect look).
#   - smooth interpolated colour map over a dark background
#   - numeric value inside every measured cell
#   - grid lines + distance axes in metres (right = line length, bottom = line spacing)
#   - circle marker on the strongest anomaly
#   - four on/off switches in the live-search settings page
#   - optional 5th switch: target depth inside cells (from the S1/S2 ratio) with baseline/height sliders
# Safe to re-run: every step checks its anchor and prints a warning instead of failing.
# ==============================================================================
_PRO_KEY = "app/src/main/java/io/mycompany/gradiometer/bluetooth/LiveSearchScreen.kt"


def _pro_replace_once(key, old, new, label):
    _zl_patch(key, old, new, label)


_PRO_IMPORTS = (
    "import android.graphics.Bitmap\n"
    "import androidx.compose.ui.graphics.FilterQuality\n"
    "import androidx.compose.ui.graphics.ImageBitmap\n"
    "import androidx.compose.ui.graphics.asImageBitmap\n"
    "import androidx.compose.ui.graphics.luminance\n"
    "import androidx.compose.ui.graphics.toArgb\n"
    "import androidx.compose.ui.text.TextStyle\n"
    "import androidx.compose.ui.text.drawText\n"
    "import androidx.compose.ui.text.rememberTextMeasurer\n"
    "import androidx.compose.ui.unit.Density\n"
    "import androidx.compose.ui.unit.IntOffset\n"
    "import androidx.compose.ui.unit.IntSize\n"
)

_PRO_BODY = r'''/** إعدادات عرض الخريطة الحيّة بنمط الأجهزة الاحترافية (تُطبَّق فوراً وتبقى أثناء عمل التطبيق). */
private object LiveViewPrefs {
    var smooth by mutableStateOf(true)
    var showValues by mutableStateOf(true)
    var showAxes by mutableStateOf(true)
    var showPeak by mutableStateOf(true)
    var showDepth by mutableStateOf(false)
    var baselineM by mutableStateOf(0.5f)
    var sensorHeightM by mutableStateOf(0.3f)
}

private val ProMapBg = Color(0xFF0B0E13)
private val ProAxisColor = Color(0xFF7CE38B)

private class GridGeom(val cell: Float, val ox: Float, val oy: Float)

/** موضع الشبكة داخل اللوحة: خلايا مربعة متوسّطة، مع هوامش للمحاور (يمين = أمتار الخط، أسفل = أمتار التباعد). */
private fun gridGeom(d: Density, w: Float, h: Float, rows: Int, cols: Int, axes: Boolean): GridGeom {
    val u = d.density
    val padL = (if (axes) 14f else 3f) * u
    val padT = (if (axes) 8f else 3f) * u
    val padR = (if (axes) 46f else 3f) * u
    val padB = (if (axes) 20f else 3f) * u
    val aw = (w - padL - padR).coerceAtLeast(1f)
    val ah = (h - padT - padB).coerceAtLeast(1f)
    val cell = minOf(aw / cols.coerceAtLeast(1), ah / rows.coerceAtLeast(1))
    return GridGeom(cell, padL + (aw - cell * cols) / 2f, padT + (ah - cell * rows) / 2f)
}

/** صورة صغيرة (عمود = بكسل) تُكبَّر باستيفاء ثنائي الخطية فتظهر الألوان منعّمة؛ الخلايا غير المقاسة شفافة. */
private fun buildLiveBitmap(values: FloatArray, rows: Int, cols: Int, sc: ColorScale): ImageBitmap? {
    if (rows < 1 || cols < 1) return null
    val px = IntArray(rows * cols)
    for (r in 0 until rows) for (c in 0 until cols) {
        val v = values.getOrNull(r * cols + c) ?: Float.NaN
        px[(rows - 1 - r) * cols + c] = if (v.isFinite()) sc.color(v).toArgb() else 0
    }
    val bmp = Bitmap.createBitmap(cols, rows, Bitmap.Config.ARGB_8888)
    bmp.setPixels(px, 0, cols, 0, 0, cols, rows)
    return bmp.asImageBitmap()
}

private fun fmtMetres(v: Float, decimals: Int): String =
    String.format(Locale.US, "%." + decimals + "fm", v)

/**
 * عمق تقريبي لكل خلية من نسبة الحساسين بعد طرح الخلفية (S1 = السفلي، S2 = العلوي).
 * جسم نقطي: الحقل يتناقص بـ 1/r³ فتكون a1/a2 = ((z + d) / z)³ ومنها z = d / (∛(a1/a2) − 1)،
 * ثم العمق تحت السطح = z − ارتفاع الحساس السفلي. NaN حيث الإشارة ضعيفة أو النسبة غير منطقية.
 */
private fun depthCells(s1: FloatArray, s2: FloatArray, baselineM: Float, sensorHeightM: Float): FloatArray {
    val out = FloatArray(s1.size) { Float.NaN }
    val n = minOf(s1.size, s2.size)
    var cnt = 0
    var m1 = 0.0
    var m2 = 0.0
    for (i in 0 until n) if (s1[i].isFinite() && s2[i].isFinite()) { cnt++; m1 += s1[i]; m2 += s2[i] }
    if (cnt < 4) return out
    val r1 = (m1 / cnt).toFloat()
    val r2 = (m2 / cnt).toFloat()
    var maxA = 0f
    for (i in 0 until n) if (s1[i].isFinite() && s2[i].isFinite()) maxA = maxOf(maxA, abs(s1[i] - r1))
    if (maxA <= 0f) return out
    for (i in 0 until n) {
        if (!s1[i].isFinite() || !s2[i].isFinite()) continue
        val a1 = s1[i] - r1
        val a2 = s2[i] - r2
        if (abs(a1) < 0.25f * maxA || a1 * a2 <= 0f) continue
        val ratio = a1 / a2
        if (ratio <= 1.02f) continue
        val k = Math.cbrt(ratio.toDouble()).toFloat() - 1f
        val depth = baselineM / k - sensorHeightM
        if (depth.isFinite() && depth > 0f && depth < 50f) out[i] = depth
    }
    return out
}

/**
 * خريطة البحث الحي بنمط الأجهزة الاحترافية:
 * خلفية داكنة + ألوان منعّمة + رقم داخل كل خلية + شبكة ومحاور بالمتر + دائرة على أقوى شذوذ.
 * widthM = عرض الصفحة (عدد الخطوط × التباعد)، heightM = طول الخط. الصف 0 = أسفل الشاشة.
 */
@Composable
private fun SquaresGrid(
    rows: Int, cols: Int, values: FloatArray, scale: ColorScale?,
    nextIdx: Int, zigzag: Boolean,
    widthM: Float, heightM: Float,
    s1: FloatArray, s2: FloatArray, depthLabel: String,
    selected: Pair<Int, Int>?, onSelect: (Pair<Int, Int>) -> Unit,
    modifier: Modifier = Modifier
) {
    val smooth = LiveViewPrefs.smooth
    val showDepth = LiveViewPrefs.showDepth
    val baselineM = LiveViewPrefs.baselineM
    val sensorHeightM = LiveViewPrefs.sensorHeightM
    val depths = remember(s1, s2, showDepth, baselineM, sensorHeightM) {
        if (showDepth) depthCells(s1, s2, baselineM, sensorHeightM) else null
    }
    val showValues = LiveViewPrefs.showValues
    val showAxes = LiveViewPrefs.showAxes
    val showPeak = LiveViewPrefs.showPeak
    val measurer = rememberTextMeasurer(cacheSize = 512)

    val bmp = remember(values, scale, rows, cols, smooth) {
        if (smooth && scale != null) buildLiveBitmap(values, rows, cols, scale) else null
    }
    // أقوى شذوذ = أكبر انحراف عن متوسط القيم المسجّلة (يلزم 4 خلايا على الأقل)
    val peak = remember(values) {
        var n = 0
        var sum = 0.0
        for (v in values) if (v.isFinite()) { n++; sum += v }
        if (n < 4) -1 else {
            val mean = (sum / n).toFloat()
            var best = -1
            var bd = 0f
            for (i in values.indices) {
                val v = values[i]
                if (v.isFinite()) {
                    val d = abs(v - mean)
                    if (d > bd) { bd = d; best = i }
                }
            }
            best
        }
    }
    val vMin = remember(values) { values.filter { it.isFinite() }.minOrNull() ?: 0f }
    val vMax = remember(values) { values.filter { it.isFinite() }.maxOrNull() ?: 0f }

    Canvas(
        modifier.pointerInput(rows, cols, showAxes) {
            detectTapGestures { p ->
                val gm = gridGeom(this, size.width.toFloat(), size.height.toFloat(), rows, cols, showAxes)
                val fx = (p.x - gm.ox) / gm.cell
                val fy = (p.y - gm.oy) / gm.cell
                if (fx >= 0f && fy >= 0f) {
                    val c = fx.toInt()
                    val r = fy.toInt()
                    if (c < cols && r < rows) onSelect((rows - 1 - r) to c)
                }
            }
        }
    ) {
        val gm = gridGeom(this, size.width, size.height, rows, cols, showAxes)
        val cell = gm.cell
        val ox = gm.ox
        val oy = gm.oy
        val plotW = cell * cols
        val plotH = cell * rows

        // ---- خلفية الخلايا (غير المقاسة تبقى داكنة) ----
        drawRect(ProMapBg, Offset(ox, oy), Size(plotW, plotH))

        // ---- الألوان: منعّمة (استيفاء) أو مربعات صلبة ----
        if (bmp != null) {
            drawImage(
                image = bmp,
                srcOffset = IntOffset.Zero,
                srcSize = IntSize(bmp.width, bmp.height),
                dstOffset = IntOffset(ox.roundToInt(), oy.roundToInt()),
                dstSize = IntSize(plotW.roundToInt().coerceAtLeast(1), plotH.roundToInt().coerceAtLeast(1)),
                filterQuality = FilterQuality.High
            )
        } else {
            for (r in 0 until rows) for (c in 0 until cols) {
                val v = values.getOrNull(r * cols + c) ?: Float.NaN
                if (scale != null && v.isFinite()) {
                    drawRect(
                        scale.color(v),
                        Offset(ox + c * cell, oy + (rows - 1 - r) * cell),
                        Size(cell + 0.5f, cell + 0.5f)
                    )
                }
            }
        }

        // ---- الأرقام داخل الخلايا ----
        if ((showValues || showDepth) && scale != null && cell >= 22f * density) {
            val fs = (cell * 0.30f).coerceIn(9f * density, 15f * density)
            val maxChars = (cell * 0.94f / (fs * 0.6f)).toInt().coerceAtLeast(2)
            var decimals = if (depths != null) 1 else 0
            if (depths == null) for (dd in intArrayOf(2, 1)) {
                val f = "%." + dd + "f"
                val len = maxOf(String.format(Locale.US, f, vMax).length, String.format(Locale.US, f, vMin).length)
                if (len <= maxChars) { decimals = dd; break }
            }
            val f = "%." + decimals + "f"
            for (r in 0 until rows) for (c in 0 until cols) {
                val raw = values.getOrNull(r * cols + c) ?: Float.NaN
                val v = (depths ?: values).getOrNull(r * cols + c) ?: Float.NaN
                if (!v.isFinite() || !raw.isFinite()) continue
                val bg = scale.color(raw)
                val layout = measurer.measure(
                    text = String.format(Locale.US, f, v),
                    style = TextStyle(
                        color = if (bg.luminance() > 0.5f) Color.Black else Color.White,
                        fontSize = fs.toSp(),
                        fontFamily = FontFamily.Monospace,
                        fontWeight = FontWeight.SemiBold
                    ),
                    softWrap = false,
                    maxLines = 1
                )
                drawText(
                    layout,
                    topLeft = Offset(
                        ox + c * cell + (cell - layout.size.width) / 2f,
                        oy + (rows - 1 - r) * cell + (cell - layout.size.height) / 2f
                    )
                )
            }
        }

        // ---- الشبكة والمحاور بالمتر ----
        if (showAxes) {
            val gridColor = Color.White.copy(alpha = 0.30f)
            if (cell >= 4f * density) {
                for (c in 1 until cols) drawLine(gridColor, Offset(ox + c * cell, oy), Offset(ox + c * cell, oy + plotH), 1f)
                for (r in 1 until rows) drawLine(gridColor, Offset(ox, oy + r * cell), Offset(ox + plotW, oy + r * cell), 1f)
            }
            drawRect(Color.White.copy(alpha = 0.75f), Offset(ox, oy), Size(plotW, plotH), style = Stroke(1.5f))

            val axisStyle = TextStyle(color = ProAxisColor, fontSize = 10.sp, fontFamily = FontFamily.Monospace)
            val cellHm = heightM / rows.coerceAtLeast(1)
            val cellWm = widthM / cols.coerceAtLeast(1)
            val decY = if (cellHm < 0.095f) 2 else 1
            val decX = if (cellWm < 0.095f) 2 else 1
            val stepY = Math.ceil((16f * density / cell).toDouble()).toInt().coerceAtLeast(1)
            val stepX = Math.ceil((34f * density / cell).toDouble()).toInt().coerceAtLeast(1)

            // يمين: طول الخط (من الأسفل 0.0m إلى الأعلى)
            var j = 0
            while (j <= rows) {
                val t = measurer.measure(text = fmtMetres(j * cellHm, decY), style = axisStyle, softWrap = false, maxLines = 1)
                drawText(t, topLeft = Offset(ox + plotW + 4f * density, oy + (rows - j) * cell - t.size.height / 2f))
                j += stepY
            }
            // أسفل: عرض الصفحة (التباعد بين الخطوط)
            var i = 0
            while (i <= cols) {
                val t = measurer.measure(text = fmtMetres(i * cellWm, decX), style = axisStyle, softWrap = false, maxLines = 1)
                drawText(t, topLeft = Offset(ox + i * cell - t.size.width / 2f, oy + plotH + 3f * density))
                i += stepX
            }
        }

        // ---- وسم وضع العمق (الأرقام داخل الخلايا = عمق بالمتر) ----
        if (showDepth) {
            val t = measurer.measure(
                text = depthLabel,
                style = TextStyle(color = ProAxisColor, fontSize = 10.sp, fontFamily = FontFamily.Monospace),
                softWrap = false, maxLines = 1
            )
            drawRect(Color.Black.copy(alpha = 0.55f), Offset(ox, oy), Size(t.size.width + 8f * density, t.size.height + 4f * density))
            drawText(t, topLeft = Offset(ox + 4f * density, oy + 2f * density))
        }

        // ---- دائرة على أقوى شذوذ (كما في الأجهزة الاحترافية) ----
        if (showPeak && peak >= 0) {
            val pr = peak / cols
            val pc = peak % cols
            val ctr = Offset(ox + (pc + 0.5f) * cell, oy + (rows - 1 - pr + 0.5f) * cell)
            val rad = maxOf(cell * 0.85f, 7f * density)
            drawCircle(Color.Black, rad, ctr, style = Stroke(5f))
            drawCircle(Color.White, rad, ctr, style = Stroke(2.5f))
        }

        // ---- المربع التالي للتسجيل ----
        if (nextIdx in 0 until rows * cols) {
            val (r0, c) = cellOf(nextIdx, rows, cols, zigzag)
            val r = rows - 1 - r0
            drawRect(Color.Black, Offset(ox + c * cell, oy + r * cell), Size(cell, cell), style = Stroke(5f))
            drawRect(Color.White, Offset(ox + c * cell, oy + r * cell), Size(cell, cell), style = Stroke(2.5f))
        }
        // ---- المربع المحدد ----
        selected?.let { (r0, c) ->
            val r = rows - 1 - r0
            drawRect(Color.Black, Offset(ox + c * cell, oy + r * cell), Size(cell, cell), style = Stroke(4f))
            drawRect(Color(0xFFFFEB3B), Offset(ox + c * cell, oy + r * cell), Size(cell, cell), style = Stroke(2f))
        }
    }
}

'''

_PRO_SETTINGS_CARD = r'''            // ===== 3-ب) عرض الخريطة بنمط الأجهزة الاحترافية =====
            Card(Modifier.fillMaxWidth()) {
                Column(Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    Text(stringResource(R.string.live_pro_title), style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.SemiBold)
                    Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                        Text(stringResource(R.string.live_pro_smooth), style = MaterialTheme.typography.labelLarge, modifier = Modifier.weight(1f))
                        Switch(checked = LiveViewPrefs.smooth, onCheckedChange = { LiveViewPrefs.smooth = it })
                    }
                    Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                        Text(stringResource(R.string.live_pro_values), style = MaterialTheme.typography.labelLarge, modifier = Modifier.weight(1f))
                        Switch(checked = LiveViewPrefs.showValues, onCheckedChange = { LiveViewPrefs.showValues = it })
                    }
                    Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                        Text(stringResource(R.string.live_pro_axes), style = MaterialTheme.typography.labelLarge, modifier = Modifier.weight(1f))
                        Switch(checked = LiveViewPrefs.showAxes, onCheckedChange = { LiveViewPrefs.showAxes = it })
                    }
                    Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                        Text(stringResource(R.string.live_pro_peak), style = MaterialTheme.typography.labelLarge, modifier = Modifier.weight(1f))
                        Switch(checked = LiveViewPrefs.showPeak, onCheckedChange = { LiveViewPrefs.showPeak = it })
                    }
                    Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                        Text(stringResource(R.string.live_pro_depth), style = MaterialTheme.typography.labelLarge, modifier = Modifier.weight(1f))
                        Switch(checked = LiveViewPrefs.showDepth, onCheckedChange = { LiveViewPrefs.showDepth = it })
                    }
                    if (LiveViewPrefs.showDepth) {
                        Text(stringResource(R.string.live_pro_baseline, LiveViewPrefs.baselineM), style = MaterialTheme.typography.bodyMedium)
                        Slider(
                            value = LiveViewPrefs.baselineM,
                            onValueChange = { LiveViewPrefs.baselineM = (it * 20f).roundToInt() / 20f },
                            valueRange = 0.1f..2f
                        )
                        Text(stringResource(R.string.live_pro_height, LiveViewPrefs.sensorHeightM), style = MaterialTheme.typography.bodyMedium)
                        Slider(
                            value = LiveViewPrefs.sensorHeightM,
                            onValueChange = { LiveViewPrefs.sensorHeightM = (it * 20f).roundToInt() / 20f },
                            valueRange = 0f..2f
                        )
                        Hint(stringResource(R.string.live_pro_depth_hint))
                    }
                    Hint(stringResource(R.string.live_pro_hint))
                }
            }

'''

_pro_v = FILES.get(_PRO_KEY)
if _pro_v is None:
    _zl_warn("Live pro map: LiveSearchScreen.kt غير موجود")
elif "private object LiveViewPrefs" in _pro_v:
    pass  # already applied
else:
    _pro_start = _pro_v.find("/** شبكة مربعات حقيقية (كل خلية مربعة) تملأ المساحة المتاحة وتتوسّط فيها */")
    _pro_end = _pro_v.find("// ================================================================ صفحة الإعدادات")
    if _pro_start < 0 or _pro_end < _pro_start:
        _zl_warn("Live pro map: لم يُعثر على دالة SquaresGrid القديمة")
    else:
        _pro_v = _pro_v[:_pro_start] + _PRO_BODY + _pro_v[_pro_end:]
        FILES[_PRO_KEY] = _pro_v
        _zl_patch(_PRO_KEY, "import kotlinx.coroutines.delay\n",
                  "import kotlinx.coroutines.delay\n" + _PRO_IMPORTS, "Live pro map: imports")
        _zl_patch(
            _PRO_KEY,
            "        Box(Modifier.weight(1f).fillMaxWidth()) {\n            SquaresGrid(",
            "        Box(Modifier.weight(1f).fillMaxWidth().clip(RoundedCornerShape(10.dp)).background(ProMapBg)) {\n            SquaresGrid(",
            "Live pro map: dark panel")
        _zl_patch(
            _PRO_KEY,
            "                zigzag = g.zigzag, selected = selected, onSelect = { selected = it },\n                modifier = Modifier.fillMaxSize()\n            )\n        }",
            "                zigzag = g.zigzag,\n                widthM = g.cols * g.lineSpacingM, heightM = g.lineLengthM,\n                s1 = g.s1, s2 = g.s2, depthLabel = stringResource(R.string.live_pro_depth_label),\n                selected = selected, onSelect = { selected = it },\n                modifier = Modifier.fillMaxSize()\n            )\n        }",
            "Live pro map: call site")
        _zl_patch(
            _PRO_KEY,
            "            // ===== 4-ب) مراقبة الاستقامة (الجيروسكوب) =====\n",
            _PRO_SETTINGS_CARD + "            // ===== 4-ب) مراقبة الاستقامة (الجيروسكوب) =====\n",
            "Live pro map: settings card")

for _pro_k, _pro_lines in (
    (_zl_fix_en_key,
     '    <string name="live_pro_title">Map display (professional style)</string>\n'
     '    <string name="live_pro_smooth">Smooth colours (interpolation)</string>\n'
     '    <string name="live_pro_values">Show values inside cells</string>\n'
     '    <string name="live_pro_axes">Grid lines and distance axes (m)</string>\n'
     '    <string name="live_pro_peak">Circle the strongest anomaly</string>\n'
     '    <string name="live_pro_hint">Like professional detectors: a colour map with a number in every cell and axes in metres.</string>\n'
     '    <string name="live_pro_depth">Show target depth in cells (instead of the reading)</string>\n'
     '    <string name="live_pro_baseline">Distance between the two sensors: %1$.2f m</string>\n'
     '    <string name="live_pro_height">Lower sensor height above ground: %1$.2f m</string>\n'
     '    <string name="live_pro_depth_hint">Estimated from the S1/S2 ratio after removing the background (S1 = lower sensor). Rough estimate for an isolated target; cells with a weak signal show no number.</string>\n'
     '    <string name="live_pro_depth_label">Depth (m)</string>\n'),
    (_zl_fix_ar_key,
     '    <string name="live_pro_title">عرض الخريطة (نمط الأجهزة الاحترافية)</string>\n'
     '    <string name="live_pro_smooth">تنعيم الألوان (استيفاء)</string>\n'
     '    <string name="live_pro_values">إظهار القيم داخل الخلايا</string>\n'
     '    <string name="live_pro_axes">خطوط الشبكة ومحاور المسافة (م)</string>\n'
     '    <string name="live_pro_peak">تمييز أقوى شذوذ بدائرة</string>\n'
     '    <string name="live_pro_hint">كما في أجهزة الكشف الاحترافية: خريطة ملوّنة مع رقم داخل كل خلية ومحاور بالمتر.</string>\n'
     '    <string name="live_pro_depth">إظهار عمق الهدف داخل الخلايا (بدل القراءة)</string>\n'
     '    <string name="live_pro_baseline">المسافة بين الحساسين: %1$.2f م</string>\n'
     '    <string name="live_pro_height">ارتفاع الحساس السفلي عن الأرض: %1$.2f م</string>\n'
     '    <string name="live_pro_depth_hint">يُقدَّر من نسبة S1/S2 بعد طرح الخلفية (S1 = الحساس السفلي). تقدير تقريبي لهدف معزول؛ الخلايا ذات الإشارة الضعيفة لا تعرض رقماً.</string>\n'
     '    <string name="live_pro_depth_label">العمق (م)</string>\n'),
):
    _pro_x = FILES.get(_pro_k)
    if _pro_x is not None and 'name="live_pro_title"' not in _pro_x:
        FILES[_pro_k] = _pro_x.replace("</resources>", _pro_lines + "</resources>", 1)

print(">> Live search: professional-detector style map (smooth colours, values in cells, metre axes, peak circle).")



# ==============================================================================
# Data flow fixes (live search -> gradiometer / magnetometer collection -> final inspection)
#   1) Live search scans COLUMN by column (each column = one walked line with `rows` points),
#      while collection / final inspection treat a matrix ROW as a line. The transfer now
#      transposes the matrices: lines = live cols, pointsPerLine = live rows.
#      The live settings labels and the selected-cell caption follow the same meaning.
#   2) Manual collection tabs (gradiometer / magnetometer) now feed the final inspection
#      automatically whenever a line is completed or a saved survey is opened.
# Safe to re-run: every step checks its anchor and prints a warning instead of failing.
# ==============================================================================
_FLOW_MAIN = _ZL_PKG + "MainActivity.kt"
_FLOW_LIVE = _ZL_PKG + "bluetooth/LiveSearchScreen.kt"

_FLOW_OLD_MAIN = (
    "                            val toRows = { flat: FloatArray ->\n"
    "                                List(rows) { r -> FloatArray(cols) { c -> flat.getOrElse(r * cols + c) { Float.NaN } } }\n"
    "                            }\n"
    "                            val cfg = GridConfig(\n"
    "                                lines = rows, pointsPerLine = cols,\n"
    "                                lineLengthM = g.lineLengthM, lineSpacingM = g.lineSpacingM, zigzag = g.zigzag\n"
    "                            )\n"
    "                            val s1Rows = toRows(g.s1)\n"
    "                            val s2Rows = toRows(g.s2)"
)
_FLOW_NEW_MAIN = (
    "                            // البحث الحي يمسح عموداً بعد عمود (كل عمود = خط فيه rows نقطة)، وصفحتا التجميع والفحص تعدّان الصف = خطاً:\n"
    "                            // لذلك نبدّل المحورين: lines = cols و pointsPerLine = rows (flat[r * cols + c] ← الخط c، النقطة r)\n"
    "                            val toRows = { flat: FloatArray ->\n"
    "                                List(cols) { line -> FloatArray(rows) { pt -> flat.getOrElse(pt * cols + line) { Float.NaN } } }\n"
    "                            }\n"
    "                            val cfg = GridConfig(\n"
    "                                lines = cols, pointsPerLine = rows,\n"
    "                                lineLengthM = g.lineLengthM, lineSpacingM = g.lineSpacingM, zigzag = g.zigzag\n"
    "                            )\n"
    "                            val s1Rows = toRows(g.s1)\n"
    "                            val s2Rows = toRows(g.s2)"
)
_zl_patch(_FLOW_MAIN, _FLOW_OLD_MAIN, _FLOW_NEW_MAIN, "Data flow: transpose live results on transfer")

_FLOW_ANCHOR = "                    LaunchedEffect(btVm, liveGradVm) { liveGradVm.bind(btVm.readings, btVm.deviceEvents) }\n"
_FLOW_MIRROR = (
    "                    // التجميع اليدوي يغذّي الفحص النهائي تلقائياً (عند اكتمال خط أو فتح مسح محفوظ).\n"
    "                    // نتخطى النسخة نفسها (نقل البحث الحي يضع القائمة ذاتها في الاثنين).\n"
    "                    LaunchedEffect(gradiometerVm, finalGradVm) {\n"
    "                        gradiometerVm.ui.map { Triple(it.s1, it.s2, it.config) }.distinctUntilChanged()\n"
    "                            .collect { (s1, s2, cfg) ->\n"
    "                                if (s1.any { row -> row.any { v -> v.isFinite() } } && finalGradVm.ui.value.s1 !== s1) {\n"
    "                                    finalGradVm.loadSaved(cfg, s1, s2)\n"
    "                                }\n"
    "                            }\n"
    "                    }\n"
    "                    LaunchedEffect(magnetometerVm, finalMagVm) {\n"
    "                        magnetometerVm.ui.map { Triple(it.s1, it.s2, it.config) }.distinctUntilChanged()\n"
    "                            .collect { (s1, s2, cfg) ->\n"
    "                                if (s1.any { row -> row.any { v -> v.isFinite() } } && finalMagVm.ui.value.s1 !== s1) {\n"
    "                                    finalMagVm.loadSaved(cfg, s1, s2)\n"
    "                                }\n"
    "                            }\n"
    "                    }\n"
)
_zl_patch(_FLOW_MAIN, _FLOW_ANCHOR, _FLOW_MIRROR + _FLOW_ANCHOR, "Data flow: manual collection feeds final inspection")

# ---- dead fallback inside LiveSearchScreen (hostHandlesTransfer = true): keep it consistent ----
_FLOW_OLD_LIVE = (
    "            val toRows = { flat: FloatArray ->\n"
    "                List(rows) { r ->\n"
    "                    FloatArray(cols) { c -> flat.getOrElse(r * cols + c) { Float.NaN } }\n"
    "                }\n"
    "            }\n"
    "            val cfg = GridConfig(\n"
    "                lines = rows,\n"
    "                pointsPerLine = cols,\n"
)
_FLOW_NEW_LIVE = (
    "            val toRows = { flat: FloatArray ->\n"
    "                List(cols) { line ->\n"
    "                    FloatArray(rows) { pt -> flat.getOrElse(pt * cols + line) { Float.NaN } }\n"
    "                }\n"
    "            }\n"
    "            val cfg = GridConfig(\n"
    "                lines = cols,\n"
    "                pointsPerLine = rows,\n"
)
_zl_patch(_FLOW_LIVE, _FLOW_OLD_LIVE, _FLOW_NEW_LIVE, "Data flow: transpose (fallback transfer in live screen)")

# ---- live labels: a "line" is a column of the grid, "points per line" = rows ----
_zl_patch(
    _FLOW_LIVE,
    "                    Text(stringResource(R.string.grid_lines_count, g.rows), style = MaterialTheme.typography.bodyMedium)\n"
    "                    Slider(\n"
    "                        value = g.rows.toFloat(),\n"
    "                        onValueChange = { gridVm.setRows(it.roundToInt()) },\n",
    "                    Text(stringResource(R.string.grid_lines_count, g.cols), style = MaterialTheme.typography.bodyMedium)\n"
    "                    Slider(\n"
    "                        value = g.cols.toFloat(),\n"
    "                        onValueChange = { gridVm.setCols(it.roundToInt()) },\n",
    "Data flow: live label lines = columns")
_zl_patch(
    _FLOW_LIVE,
    "                    Text(stringResource(R.string.grid_points_per_line, g.cols), style = MaterialTheme.typography.bodyMedium)\n"
    "                    Slider(\n"
    "                        value = g.cols.toFloat(),\n"
    "                        onValueChange = { gridVm.setCols(it.roundToInt()) },\n",
    "                    Text(stringResource(R.string.grid_points_per_line, g.rows), style = MaterialTheme.typography.bodyMedium)\n"
    "                    Slider(\n"
    "                        value = g.rows.toFloat(),\n"
    "                        onValueChange = { gridVm.setRows(it.roundToInt()) },\n",
    "Data flow: live label points = rows")
_zl_patch(_FLOW_LIVE, "R.string.grid_line_square, r + 1, c + 1", "R.string.grid_line_square, c + 1, r + 1",
          "Data flow: selected cell caption (line = column)")

print(">> Data flow: live results transposed on transfer; manual collection feeds final inspection.")

# ==============================================================================
# FIX: صفحة الفحص النهائي تظهر فارغة (البيانات لا تظهر)
# السبب: أزرار الوضع (جراديومتر/ماغنومتر) + الإعدادات + رجوع كانت في نفس سطر العنوان،
# فتأخذ كل العرض ويبقى للعنوان عرض شبه صفري فيلتف حرفاً حرفاً ويصبح السطر العلوي بطول الشاشة كلها،
# فلا تبقى مساحة للخريطة. الحل: أزرار الوضع في سطر مستقل تحت العنوان. لا تغيير آخر.
# ==============================================================================
_FI_HEADER_OLD = '            Row(horizontalArrangement = Arrangement.spacedBy(4.dp)) {\n                FilterChip(\n                    selected = inspectMode == InspectionMode.GRADIOMETER,\n                    onClick = { inspectMode = InspectionMode.GRADIOMETER },\n                    label = { Text("📊 جراديومتر", fontSize = d.font, maxLines = 1) }\n                )\n                FilterChip(\n                    selected = inspectMode == InspectionMode.MAGNETOMETER,\n                    onClick = { inspectMode = InspectionMode.MAGNETOMETER },\n                    label = { Text("🧭 ماغنومتر", fontSize = d.font, maxLines = 1) }\n                )\n            }\n            FilledTonalButton(\n                onClick = { showSettings = true },\n                modifier = Modifier.height(d.btnH),\n                contentPadding = CompactButtonPadding\n            ) { Text("⚙️ الإعدادات", fontSize = d.font, maxLines = 1) }\n            TextButton(\n                onClick = onClose,\n                modifier = Modifier.height(d.btnH),\n                contentPadding = CompactButtonPadding\n            ) { Text("رجوع", fontSize = d.font, maxLines = 1) }\n        }\n\n'
_FI_HEADER_NEW = '            FilledTonalButton(\n                onClick = { showSettings = true },\n                modifier = Modifier.height(d.btnH),\n                contentPadding = CompactButtonPadding\n            ) { Text("⚙️ الإعدادات", fontSize = d.font, maxLines = 1) }\n            TextButton(\n                onClick = onClose,\n                modifier = Modifier.height(d.btnH),\n                contentPadding = CompactButtonPadding\n            ) { Text("رجوع", fontSize = d.font, maxLines = 1) }\n        }\n\n        // ---- اختيار الوضع: جراديومتر / ماغنومتر (في سطر مستقل حتى لا يضغط العنوان) ----\n        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {\n            FilterChip(\n                selected = inspectMode == InspectionMode.GRADIOMETER,\n                onClick = { inspectMode = InspectionMode.GRADIOMETER },\n                label = { Text("📊 جراديومتر", fontSize = d.font, maxLines = 1) }\n            )\n            FilterChip(\n                selected = inspectMode == InspectionMode.MAGNETOMETER,\n                onClick = { inspectMode = InspectionMode.MAGNETOMETER },\n                label = { Text("🧭 ماغنومتر", fontSize = d.font, maxLines = 1) }\n            )\n        }\n\n'
_zl_patch("app/src/main/java/io/mycompany/gradiometer/bluetooth/FinalInspectionScreen.kt",
          _FI_HEADER_OLD, _FI_HEADER_NEW, "Final inspection header: mode chips on their own row")
print(">> FIX: final inspection header no longer squeezes the title (map is visible again).")


# ==============================================================================
# FINAL INSPECTION: الشكل القديم — أزرار 2D/3D على الصفحة نفسها + خريطة أكبر
# - العنوان في سطر، وتحته أزرار (جراديومتر، ماغنومتر، 2D، 3D، الإعدادات، رجوع) في صف واحد يلتف تلقائياً.
# - سطر «حفظ النتائج / المحفوظات / حذف الصورة» أُزيل من الصفحة الرئيسية (لتكبير الخريطة) ونُقل إلى صفحة الإعدادات
#   (زر «حفظ النتائج» و«المحفوظات» كانا موجودين فيها أصلاً، وأُضيف إليها زر «حذف الصورة»).
# ==============================================================================
_FI2_OLD = '        // ---- العنوان + الإعدادات + رجوع ----\n        Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {\n            Text(\n                if (inspectMode == InspectionMode.GRADIOMETER)\n                    "الفحص النهائي — جراديومتر (S1 − S2)"\n                else\n                    "الفحص النهائي — ماغنومتر (S1)",\n                style = MaterialTheme.typography.titleMedium,\n                fontSize = d.title,\n                fontWeight = FontWeight.Bold,\n                modifier = Modifier.weight(1f)\n            )\n            FilledTonalButton(\n                onClick = { showSettings = true },\n                modifier = Modifier.height(d.btnH),\n                contentPadding = CompactButtonPadding\n            ) { Text("⚙️ الإعدادات", fontSize = d.font, maxLines = 1) }\n            TextButton(\n                onClick = onClose,\n                modifier = Modifier.height(d.btnH),\n                contentPadding = CompactButtonPadding\n            ) { Text("رجوع", fontSize = d.font, maxLines = 1) }\n        }\n\n        // ---- اختيار الوضع: جراديومتر / ماغنومتر (في سطر مستقل حتى لا يضغط العنوان) ----\n        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {\n            FilterChip(\n                selected = inspectMode == InspectionMode.GRADIOMETER,\n                onClick = { inspectMode = InspectionMode.GRADIOMETER },\n                label = { Text("📊 جراديومتر", fontSize = d.font, maxLines = 1) }\n            )\n            FilterChip(\n                selected = inspectMode == InspectionMode.MAGNETOMETER,\n                onClick = { inspectMode = InspectionMode.MAGNETOMETER },\n                label = { Text("🧭 ماغنومتر", fontSize = d.font, maxLines = 1) }\n            )\n        }\n\n        // ---- حفظ / استرجاع / حذف الصورة الثابتة ----\n        Row(\n            Modifier.fillMaxWidth(),\n            horizontalArrangement = Arrangement.spacedBy(6.dp),\n            verticalAlignment = Alignment.CenterVertically\n        ) {\n            SurveyArchiveBar(\n                activeVm,\n                if (inspectMode == InspectionMode.GRADIOMETER) "gradiometer" else "magnetometer",\n                Modifier.weight(2f)\n            )\n            OutlinedButton(\n                onClick = { confirmDelete = true },\n                enabled = !isDemo,\n                modifier = Modifier.weight(1f),\n                contentPadding = CompactButtonPadding\n            ) { Text("🗑 حذف الصورة", fontSize = d.font, maxLines = 1) }\n        }\n        if (confirmDelete) {\n            AlertDialog(\n                onDismissRequest = { confirmDelete = false },\n                title = { Text("حذف الصورة؟") },\n                text = { Text("ستُحذف الصورة الحالية من الفحص النهائي. لا يمكن استرجاعها إلا إن كنت قد حفظتها بزر «حفظ النتائج».") },\n                confirmButton = { TextButton(onClick = { activeVm.resetSession(); confirmDelete = false }) { Text("حذف") } },\n                dismissButton = { TextButton(onClick = { confirmDelete = false }) { Text("إلغاء") } }\n            )\n        }\n\n'
_FI2_NEW = '        // ---- العنوان ----\n        Text(\n            if (inspectMode == InspectionMode.GRADIOMETER)\n                "الفحص النهائي — جراديومتر (S1 − S2)"\n            else\n                "الفحص النهائي — ماغنومتر (S1)",\n            style = MaterialTheme.typography.titleMedium,\n            fontSize = d.title,\n            fontWeight = FontWeight.Bold,\n            modifier = Modifier.fillMaxWidth()\n        )\n\n        // ---- الأزرار على الصفحة نفسها: الوضع + 2D/3D + الإعدادات + رجوع ----\n        FlowRow(\n            Modifier.fillMaxWidth(),\n            horizontalArrangement = Arrangement.spacedBy(8.dp),\n            verticalArrangement = Arrangement.spacedBy(2.dp)\n        ) {\n            FilterChip(\n                selected = inspectMode == InspectionMode.GRADIOMETER,\n                onClick = { inspectMode = InspectionMode.GRADIOMETER },\n                label = { Text("📊 جراديومتر", fontSize = d.font, maxLines = 1) }\n            )\n            FilterChip(\n                selected = inspectMode == InspectionMode.MAGNETOMETER,\n                onClick = { inspectMode = InspectionMode.MAGNETOMETER },\n                label = { Text("🧭 ماغنومتر", fontSize = d.font, maxLines = 1) }\n            )\n            FilterChip(selected = !view3d, onClick = { view3d = false }, label = { Text("خريطة 2D", fontSize = d.font, maxLines = 1) })\n            FilterChip(selected = view3d, onClick = { view3d = true }, label = { Text("مجسّم 3D", fontSize = d.font, maxLines = 1) })\n            FilledTonalButton(\n                onClick = { showSettings = true },\n                modifier = Modifier.height(d.btnH),\n                contentPadding = CompactButtonPadding\n            ) { Text("⚙️ الإعدادات", fontSize = d.font, maxLines = 1) }\n            TextButton(\n                onClick = onClose,\n                modifier = Modifier.height(d.btnH),\n                contentPadding = CompactButtonPadding\n            ) { Text("رجوع", fontSize = d.font, maxLines = 1) }\n        }\n\n'
_zl_patch('app/src/main/java/io/mycompany/gradiometer/bluetooth/FinalInspectionScreen.kt', _FI2_OLD, _FI2_NEW, "Final inspection old look: header and buttons")
_zl_patch('app/src/main/java/io/mycompany/gradiometer/bluetooth/FinalInspectionScreen.kt',
          "    vm: GridScanViewModel,\n    sourceKind: String,\n    view3d: Boolean, onView3d: (Boolean) -> Unit,",
          "    vm: GridScanViewModel,\n    sourceKind: String,\n    canDelete: Boolean, onDelete: () -> Unit,\n    view3d: Boolean, onView3d: (Boolean) -> Unit,",
          "Final inspection settings: delete params")
_zl_patch('app/src/main/java/io/mycompany/gradiometer/bluetooth/FinalInspectionScreen.kt',
          '            sourceKind = if (inspectMode == InspectionMode.GRADIOMETER) "gradiometer" else "magnetometer",\n',
          '            sourceKind = if (inspectMode == InspectionMode.GRADIOMETER) "gradiometer" else "magnetometer",\n            canDelete = !isDemo, onDelete = { activeVm.resetSession() },\n',
          "Final inspection settings: delete call")
_zl_patch('app/src/main/java/io/mycompany/gradiometer/bluetooth/FinalInspectionScreen.kt',
          "            SurveyArchiveBar(vm, sourceKind, Modifier.fillMaxWidth())\n",
          "            SurveyArchiveBar(vm, sourceKind, Modifier.fillMaxWidth())\n"
          "            var confirmDeleteFi by remember { mutableStateOf(false) }\n"
          "            OutlinedButton(\n"
          "                onClick = { confirmDeleteFi = true },\n"
          "                enabled = canDelete,\n"
          "                modifier = Modifier.fillMaxWidth()\n"
          "            ) { Text(\"🗑 حذف الصورة\") }\n"
          "            if (confirmDeleteFi) {\n"
          "                AlertDialog(\n"
          "                    onDismissRequest = { confirmDeleteFi = false },\n"
          "                    title = { Text(\"حذف الصورة؟\") },\n"
          "                    text = { Text(\"ستُحذف الصورة الحالية من الفحص النهائي. لا يمكن استرجاعها إلا إن كنت قد حفظتها بزر «حفظ النتائج».\") },\n"
          "                    confirmButton = { TextButton(onClick = { onDelete(); confirmDeleteFi = false }) { Text(\"حذف\") } },\n"
          "                    dismissButton = { TextButton(onClick = { confirmDeleteFi = false }) { Text(\"إلغاء\") } }\n"
          "                )\n"
          "            }\n",
          "Final inspection settings: delete button")
print(">> FIX: final inspection old look restored (2D/3D buttons on page, bigger map).")


# ==============================================================================
# FINAL INSPECTION: أزرار «حفظ النتائج» و«المحفوظات» و«حذف الصورة» عادت بجانب 2D/3D (أزرار صغيرة تعمل)
# ==============================================================================
_SA_FILE = 'app/src/main/java/io/mycompany/gradiometer/bluetooth/SurveyArchive.kt'
_FI_FILE = 'app/src/main/java/io/mycompany/gradiometer/bluetooth/FinalInspectionScreen.kt'
if _SA_FILE in FILES:
    for _imp in ("import androidx.compose.foundation.layout.height\n", "import androidx.compose.foundation.layout.PaddingValues\n",
                 "import androidx.compose.ui.unit.sp\n"):
        if _imp not in FILES[_SA_FILE]:
            FILES[_SA_FILE] = FILES[_SA_FILE].replace("import androidx.compose.foundation.layout.fillMaxSize\n",
                                                      "import androidx.compose.foundation.layout.fillMaxSize\n" + _imp, 1)
_zl_patch(_SA_FILE,
          "fun SurveyArchiveBar(vm: GridScanViewModel, kind: String, modifier: Modifier = Modifier) {",
          "fun SurveyArchiveBar(vm: GridScanViewModel, kind: String, modifier: Modifier = Modifier, compact: Boolean = false) {",
          "Archive bar: compact param")
_zl_patch(_SA_FILE,
          """    Column(modifier.fillMaxWidth(), verticalArrangement = Arrangement.spacedBy(4.dp)) {
        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            FilledTonalButton(
                onClick = { showSave = true },
                enabled = hasData,
                modifier = Modifier.weight(1f)
            ) { Text("حفظ النتائج") }
            OutlinedButton(
                onClick = { showArchive = true },
                modifier = Modifier.weight(1f)
            ) { Text("المحفوظات") }
        }
""",
          """    Column(if (compact) modifier else modifier.fillMaxWidth(), verticalArrangement = Arrangement.spacedBy(4.dp)) {
        Row(
            if (compact) Modifier else Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.spacedBy(if (compact) 6.dp else 8.dp)
        ) {
            FilledTonalButton(
                onClick = { showSave = true },
                enabled = hasData,
                modifier = if (compact) Modifier.height(32.dp) else Modifier.weight(1f),
                contentPadding = if (compact) PaddingValues(horizontal = 10.dp, vertical = 0.dp) else androidx.compose.material3.ButtonDefaults.ContentPadding
            ) { if (compact) Text("حفظ النتائج", fontSize = 12.sp, maxLines = 1) else Text("حفظ النتائج") }
            OutlinedButton(
                onClick = { showArchive = true },
                modifier = if (compact) Modifier.height(32.dp) else Modifier.weight(1f),
                contentPadding = if (compact) PaddingValues(horizontal = 10.dp, vertical = 0.dp) else androidx.compose.material3.ButtonDefaults.ContentPadding
            ) { if (compact) Text("المحفوظات", fontSize = 12.sp, maxLines = 1) else Text("المحفوظات") }
        }
""",
          "Archive bar: compact layout")
_zl_patch(_FI_FILE,
          '            FilterChip(selected = view3d, onClick = { view3d = true }, label = { Text("مجسّم 3D", fontSize = d.font, maxLines = 1) })\n',
          '            FilterChip(selected = view3d, onClick = { view3d = true }, label = { Text("مجسّم 3D", fontSize = d.font, maxLines = 1) })\n'
          '            SurveyArchiveBar(activeVm, if (inspectMode == InspectionMode.GRADIOMETER) "gradiometer" else "magnetometer", compact = true)\n'
          '            OutlinedButton(\n'
          '                onClick = { confirmDelete = true },\n'
          '                enabled = !isDemo,\n'
          '                modifier = Modifier.height(32.dp),\n'
          '                contentPadding = CompactButtonPadding\n'
          '            ) { Text("🗑 حذف الصورة", fontSize = 12.sp, maxLines = 1) }\n',
          "Final inspection: save/archive/delete buttons next to 2D/3D")
_zl_patch(_FI_FILE,
          "        // ---- المنظر الرئيسي",
          '''        if (confirmDelete) {
            AlertDialog(
                onDismissRequest = { confirmDelete = false },
                title = { Text("حذف الصورة؟") },
                text = { Text("ستُحذف الصورة الحالية من الفحص النهائي. لا يمكن استرجاعها إلا إن كنت قد حفظتها بزر «حفظ النتائج».") },
                confirmButton = { TextButton(onClick = { activeVm.resetSession(); confirmDelete = false }) { Text("حذف") } },
                dismissButton = { TextButton(onClick = { confirmDelete = false }) { Text("إلغاء") } }
            )
        }

        // ---- المنظر الرئيسي''',
          "Final inspection: delete dialog")
print(">> FIX: final inspection save / archive / delete buttons back next to 2D/3D (small working buttons).")


# ==============================================================================
# FINAL INSPECTION: استعادة المجسّم المتوازن، التكبير/التصغير، ومربع بيانات الهدف، وإصلاح أرقام الملخص
# ==============================================================================
_zl_patch('app/src/main/java/io/mycompany/gradiometer/bluetooth/FinalInspectionScreen.kt',
          'var fiScale by remember { mutableFloatStateOf(1f) }\n    var fiPan by remember { mutableStateOf(Offset.Zero) }\n    var fiTap by remember(analysis)',
          'var fiScale by remember(inspectMode) { mutableFloatStateOf(1f) }\n    var fiPan by remember(inspectMode) { mutableStateOf(Offset.Zero) }\n    var fiTap by remember(inspectMode)',
          'FI: keep selected cell and zoom per mode')
_zl_patch('app/src/main/java/io/mycompany/gradiometer/bluetooth/FinalInspectionScreen.kt',
          '.pointerInput(analysis, rows, cols) {\n                                detectTapGestures { p ->\n                                    val pr = fiProj3D(analysis, cfg, mode3d, isolate / 100f, yaw, pitch, zoom, size.width.toFloat(), size.height.toFloat())\n                                    fiPick3D(pr, rows, cols, p)?.let { fiTap = it }\n                                }\n                            }',
          '.pointerInput(analysis, rows, cols, cfg, mode3d, isolate) {\n                                detectTapGestures(\n                                    onDoubleTap = { yaw = 35f; pitch = 40f; zoom = 1f },\n                                    onTap = { p ->\n                                        val pr = fiProj3D(analysis, cfg, mode3d, isolate / 100f, yaw, pitch, zoom, size.width.toFloat(), size.height.toFloat())\n                                        fiPick3D(pr, rows, cols, p)?.let { fiTap = it }\n                                    }\n                                )\n                            }',
          'FI: 3D tap and double tap')
_zl_patch('app/src/main/java/io/mycompany/gradiometer/bluetooth/FinalInspectionScreen.kt',
          '"اسحب للتدوير • بإصبعين للتكبير",',
          'if (AppLanguage.english) "Drag to rotate • pinch to zoom • double tap to reset" else "اسحب للتدوير • بإصبعين للتكبير • نقرتان للإعادة",',
          'FI: 3D hint')
_zl_patch('app/src/main/java/io/mycompany/gradiometer/bluetooth/FinalInspectionScreen.kt',
          '                            // نقرة بإصبع واحد على مكان الهدف المشكوك: يظهر مربع بياناته\n                            .pointerInput(analysis, rows, cols) {\n                                detectTapGestures { p ->\n                                    val s = fiScale\n                                    val cx = size.width / 2f\n                                    val cy = size.height / 2f\n                                    val px = (p.x - cx - fiPan.x) / s + cx\n                                    val py = (p.y - cy - fiPan.y) / s + cy\n                                    val c = (px / size.width * cols).toInt()\n                                    val dr = (py / size.height * rows).toInt()\n                                    if (px >= 0f && py >= 0f && c in 0 until cols && dr in 0 until rows) {\n                                        fiTap = (rows - 1 - dr) to c   // الخريطة مقلوبة رأسياً للعرض فقط\n                                        fiTapLower = p.y > size.height / 2f\n                                    }\n                                }\n                            }\n',
          '                            // نقرة: بيانات المربع • نقرتان: إعادة الحجم الأصلي\n                            .pointerInput(analysis, rows, cols) {\n                                detectTapGestures(\n                                    onDoubleTap = { fiScale = 1f; fiPan = Offset.Zero },\n                                    onTap = { p ->\n                                        val s = fiScale\n                                        val cx = size.width / 2f\n                                        val cy = size.height / 2f\n                                        val px = (p.x - cx - fiPan.x) / s + cx\n                                        val py = (p.y - cy - fiPan.y) / s + cy\n                                        val c = (px / size.width * cols).toInt()\n                                        val dr = (py / size.height * rows).toInt()\n                                        if (px >= 0f && py >= 0f && c in 0 until cols && dr in 0 until rows) {\n                                            fiTap = (rows - 1 - dr) to c   // الخريطة مقلوبة رأسياً للعرض فقط\n                                            fiTapLower = p.y > size.height / 2f\n                                        }\n                                    }\n                                )\n                            }\n',
          'FI: 2D tap and double tap')
_zl_patch('app/src/main/java/io/mycompany/gradiometer/bluetooth/FinalInspectionScreen.kt',
          'fiTap?.let { (r, c) -> (rows - 1 - r) to c }\n                            )',
          'fiTap?.let { (r, c) -> (rows - 1 - r) to c },\n                                zoom = fiScale\n                            )',
          'FI: constant marker size while zooming')
_zl_patch('app/src/main/java/io/mycompany/gradiometer/bluetooth/FinalInspectionScreen.kt',
          '                    fiTap?.let { (r, c) ->\n                        if (r in 0 until rows && c in 0 until cols) {\n                            FiTapBox(\n                                a = analysis, cfg = cfg, d = depth, row = r, col = c,\n                                onClose = { fiTap = null },\n                                modifier = Modifier\n                                    .align(if (fiTapLower)',
          '                    if (fiTap?.let { (r, c) -> r < rows && c < cols } != true) {\n                        Surface(\n                            shape = RoundedCornerShape(10.dp),\n                            color = MaterialTheme.colorScheme.surface.copy(alpha = 0.9f),\n                            modifier = Modifier.align(Alignment.BottomCenter).padding(8.dp)\n                        ) {\n                            Text(\n                                if (AppLanguage.english) "Tap a cell for target data • pinch to zoom • double tap to reset"\n                                else "المس مربعاً لعرض بيانات الهدف • بإصبعين للتكبير • نقرتان للإعادة",\n                                style = MaterialTheme.typography.bodySmall,\n                                textAlign = TextAlign.Center,\n                                modifier = Modifier.padding(horizontal = 12.dp, vertical = 8.dp)\n                            )\n                        }\n                    }\n                    fiTap?.let { (r, c) ->\n                        if (r in 0 until rows && c in 0 until cols) {\n                            FiTapBox(\n                                a = analysis, cfg = cfg, d = depth, row = r, col = c,\n                                onClose = { fiTap = null },\n                                modifier = Modifier\n                                    .align(if (fiTapLower)',
          'FI: usage hint on 2D map')
_zl_patch('app/src/main/java/io/mycompany/gradiometer/bluetooth/FinalInspectionScreen.kt',
          '    val cols = a.matrix[0].size\n    fun xM(c: Float) = c / (cols - 1).coerceAtLeast(1) * cfg.lineLengthM\n    fun yM(r: Float) = r * cfg.lineSpacingM\n    val v = a.matrix[row][col]\n    val dev = v - a.ref\n    val pd = a.peakValue - a.ref\n    // نفس معيار المركز المقدَّر: نفس إشارة الذروة وبانحراف لا يقل عن نصفها\n    val inTarget = v.isFinite() && dev * pd > 0f && abs(dev) >= 0.5f * abs(pd)\n    val x = xM(col.toFloat())\n    val y = yM(row.toFloat())\n    val dx = x - xM(a.peakCol.toFloat())\n    val dy = y - yM(a.peakRow.toFloat())\n    val ok = d?.takeIf { it.depthM.isFinite() }\n    Card(\n        modifier.clickable(onClick = onClose),\n        colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.primaryContainer.copy(alpha = 0.95f))\n    ) {\n        Column(Modifier.padding(horizontal = 10.dp, vertical = 6.dp), verticalArrangement = Arrangement.spacedBy(2.dp)) {\n            Text(\n                stringResource(if (inTarget) R.string.fi_tap_title_target else R.string.fi_tap_title_outside),\n                style = MaterialTheme.typography.labelLarge,\n                fontWeight = FontWeight.Bold\n            )\n            Text(stringResource(R.string.fi_tap_position, row + 1, col + 1), style = MaterialTheme.typography.bodySmall)\n            Text(stringResource(R.string.fi_tap_coords, x, y), style = MaterialTheme.typography.bodySmall, fontFamily = FontFamily.Monospace)\n            if (v.isFinite()) {\n                Text(stringResource(R.string.fi_tap_value, v, dev), style = MaterialTheme.typography.bodySmall, fontFamily = FontFamily.Monospace)\n            }\n            if (inTarget) {\n                if (ok != null) {\n                    Text(\n                        stringResource(R.string.fi_tap_depth, ok.depthM),\n                        style = MaterialTheme.typography.bodyMedium,\n                        fontWeight = FontWeight.Bold,\n                        fontFamily = FontFamily.Monospace\n                    )\n                    Text(stringResource(R.string.fi_tap_depth_range, ok.minDepthM, ok.maxDepthM), style = MaterialTheme.typography.bodySmall, fontFamily = FontFamily.Monospace)\n                } else {\n                    Text(stringResource(R.string.fi_tap_depth_na), style = MaterialTheme.typography.bodySmall)\n                }\n            } else {\n                Text(stringResource(R.string.fi_tap_distance, sqrt(dx * dx + dy * dy)), style = MaterialTheme.typography.bodySmall, fontFamily = FontFamily.Monospace)\n            }\n        }\n    }\n}\n\n',
          '    val cols = a.matrix[0].size\n    val en = AppLanguage.english\n    val v = a.matrix[row][col]\n    val dev = v - a.ref\n    val pd = a.peakValue - a.ref\n    // نفس معيار المركز المقدَّر: نفس إشارة الذروة وبانحراف لا يقل عن نصفها\n    val inTarget = v.isFinite() && dev * pd > 0f && abs(dev) >= 0.5f * abs(pd)\n    val x = col.toFloat() / (cols - 1).coerceAtLeast(1) * cfg.lineLengthM\n    val y = row * cfg.lineSpacingM\n    val ok = d?.takeIf { it.depthM.isFinite() }\n    val value = if (v.isFinite()) v.fx(1) else "—"\n    val lines = listOf(\n        if (en) "Cell: line ${row + 1} • point ${col + 1}  (x=${x.fx(1)} m, y=${y.fx(1)} m)"\n        else "المربع: خط ${row + 1} • نقطة ${col + 1}  (x=${x.fx(1)} م ، y=${y.fx(1)} م)",\n        if (en) "Value: $value" else "القيمة: $value",\n        if (inTarget) { if (en) "🎯 This cell is inside the target" else "🎯 هذا المربع ضمن الهدف" }\n        else { if (en) "This cell is outside the target" else "هذا المربع خارج الهدف" },\n        if (ok != null) {\n            if (en) "Estimated depth: ${ok.depthM.fx()} m (range ${ok.minDepthM.fx()} – ${ok.maxDepthM.fx()} m)"\n            else "العمق المقدَّر: ${ok.depthM.fx()} م (المدى ${ok.minDepthM.fx()} – ${ok.maxDepthM.fx()} م)"\n        } else { if (en) "Estimated depth: not available" else "العمق المقدَّر: غير متاح" },\n        if (en) "Target peak: line ${a.peakRow + 1} • point ${a.peakCol + 1}, value ${a.peakValue.fx(1)}"\n        else "ذروة الهدف: خط ${a.peakRow + 1} • نقطة ${a.peakCol + 1} ، القيمة ${a.peakValue.fx(1)}"\n    )\n    Card(\n        modifier.clickable(onClick = onClose),\n        colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface.copy(alpha = 0.92f))\n    ) {\n        Column(Modifier.padding(horizontal = 12.dp, vertical = 8.dp)) {\n            lines.forEach { Text(it, style = MaterialTheme.typography.bodyMedium) }\n            if (ok == null) d?.warnings?.firstOrNull()?.let {\n                Text(depthWarningText(it), style = MaterialTheme.typography.bodySmall)\n            }\n        }\n    }\n}\n\n',
          'FI: old-style target data box')
_zl_patch('app/src/main/java/io/mycompany/gradiometer/bluetooth/FinalInspectionScreen.kt',
          'stringResource(R.string.final_depth_value, ok.depthM)',
          '"${ok.depthM.fx()} ${if (AppLanguage.english) "m" else "م"}"',
          'FI summary numbers: depth')
_zl_patch('app/src/main/java/io/mycompany/gradiometer/bluetooth/FinalInspectionScreen.kt',
          'stringResource(R.string.final_depth_range, ok.minDepthM, ok.maxDepthM)',
          '"${ok.minDepthM.fx(1)} … ${ok.maxDepthM.fx(1)} ${if (AppLanguage.english) "m" else "م"}"',
          'FI summary numbers: range')
_zl_patch('app/src/main/java/io/mycompany/gradiometer/bluetooth/FinalInspectionScreen.kt',
          'stringResource(R.string.final_xy, xM(a.peakCol.toFloat()), yM(a.peakRow.toFloat()))',
          '"x ${xM(a.peakCol.toFloat()).fx()}\\ny ${yM(a.peakRow.toFloat()).fx()}"',
          'FI summary numbers: peak xy')
_zl_patch('app/src/main/java/io/mycompany/gradiometer/bluetooth/FinalInspectionScreen.kt',
          'stringResource(R.string.final_xy, xM(a.centroidCol), yM(a.centroidRow))',
          '"x ${xM(a.centroidCol).fx()}\\ny ${yM(a.centroidRow).fx()}"',
          'FI summary numbers: centre xy')
_zl_patch('app/src/main/java/io/mycompany/gradiometer/bluetooth/FinalInspectionScreen.kt',
          'stringResource(R.string.final_centroid_position, a.centroidRow + 1f, a.centroidCol + 1f)',
          'if (AppLanguage.english) "Line ${(a.centroidRow + 1f).fx(1)} • Point ${(a.centroidCol + 1f).fx(1)}" else "خط ${(a.centroidRow + 1f).fx(1)} • نقطة ${(a.centroidCol + 1f).fx(1)}"',
          'FI summary numbers: centre cell')
_zl_patch('app/src/main/java/io/mycompany/gradiometer/bluetooth/FinalInspectionScreen.kt',
          'import io.mycompany.gradiometer.R\n',
          'import io.mycompany.gradiometer.R\nimport io.mycompany.gradiometer.i18n.AppLanguage\n',
          'FI: import AppLanguage')
_zl_patch('app/src/main/java/io/mycompany/gradiometer/bluetooth/FinalInspectionScreen.kt',
          '    val cellX = cfg.lineLengthM / (cols - 1).coerceAtLeast(1)\n    val cellY = cfg.lineSpacingM\n    val extX',
          '    val (cellX, cellY) = sceneCellSize(cfg, rows, cols)\n    val extX',
          'FI: 3D picking uses same proportions')
_zl_patch('app/src/main/java/io/mycompany/gradiometer/bluetooth/Interactive3D.kt',
          '    val cellX = cfg.lineLengthM / (cols - 1).coerceAtLeast(1)\n    val cellY = cfg.lineSpacingM\n',
          '    val (cellX, cellY) = sceneCellSize(cfg, rows, cols)\n',
          '3D: balanced block')
_zl_patch('app/src/main/java/io/mycompany/gradiometer/bluetooth/Interactive3D.kt',
          'private const val DEG2RAD = 0.017453292f\n',
          'private const val DEG2RAD = 0.017453292f\n\n/** أبعاد الخلية في المجسّم (للعرض فقط): لا يزيد أحد ضلعي قطعة الأرض على 1.35 من الآخر، فلا تظهر شريطاً رفيعاً. */\ninternal fun sceneCellSize(cfg: GridConfig, rows: Int, cols: Int): Pair<Float, Float> {\n    var x = (cfg.lineLengthM / (cols - 1).coerceAtLeast(1)).coerceAtLeast(1e-3f)\n    var y = cfg.lineSpacingM.coerceAtLeast(1e-3f)\n    val w = x * cols\n    val h = y * rows\n    if (w > 1.35f * h) y *= w / (1.35f * h)\n    else if (h > 1.35f * w) x *= h / (1.35f * w)\n    return x to y\n}\n',
          '3D: proportions helper')
_zl_patch('app/src/main/java/io/mycompany/gradiometer/bluetooth/GridScanScreen.kt',
          '    selected: Pair<Int, Int>?\n) {\n    val cw',
          '    selected: Pair<Int, Int>?,\n    zoom: Float = 1f\n) {\n    val cw',
          'Heatmap: zoom parameter')
_zl_patch('app/src/main/java/io/mycompany/gradiometer/bluetooth/GridScanScreen.kt',
          '    // المربع المحدد\n    selected?.let { (r, c) ->\n        drawRect(Color.Black, Offset(c * cw, r * ch), Size(cw, ch), style = Stroke(5f))\n        drawRect(Color.White, Offset(c * cw, r * ch), Size(cw, ch), style = Stroke(2.5f))\n    }\n\n    if (a != null) {\n        // الذروة: حلقة\n        val pc = Offset((a.peakCol + 0.5f) * cw, (a.peakRow + 0.5f) * ch)\n        val rad = minOf(cw, ch) * 0.8f\n        drawCircle(Color.Black, rad, pc, style = Stroke(5f))\n        drawCircle(Color.White, rad, pc, style = Stroke(2.5f))\n\n        // المركز: علامة +\n        val cc = Offset((a.centroidCol + 0.5f) * cw, (a.centroidRow + 0.5f) * ch)\n        val arm = minOf(cw, ch) * 1.2f\n        for ((col, w) in listOf(Color.Black to 6f, Color.White to 3f)) {\n            drawLine(col, Offset(cc.x - arm, cc.y), Offset(cc.x + arm, cc.y), w)\n            drawLine(col, Offset(cc.x, cc.y - arm), Offset(cc.x, cc.y + arm), w)\n        }\n    }\n}\n\n',
          '    // المربع المحدد\n    selected?.let { (r, c) ->\n        drawRect(Color.Black, Offset(c * cw, r * ch), Size(cw, ch), style = Stroke(5f / zoom))\n        drawRect(Color.White, Offset(c * cw, r * ch), Size(cw, ch), style = Stroke(2.5f / zoom))\n    }\n\n    if (a != null) {\n        // الذروة: حلقة\n        val pc = Offset((a.peakCol + 0.5f) * cw, (a.peakRow + 0.5f) * ch)\n        val rad = minOf(minOf(cw, ch) * 0.8f, 12.dp.toPx()) / zoom\n        drawCircle(Color.Black, rad, pc, style = Stroke(5f / zoom))\n        drawCircle(Color.White, rad, pc, style = Stroke(2.5f / zoom))\n\n        // المركز: علامة +\n        val cc = Offset((a.centroidCol + 0.5f) * cw, (a.centroidRow + 0.5f) * ch)\n        val arm = minOf(minOf(cw, ch) * 1.2f, 17.dp.toPx()) / zoom\n        for ((col, w) in listOf(Color.Black to 6f, Color.White to 3f)) {\n            drawLine(col, Offset(cc.x - arm, cc.y), Offset(cc.x + arm, cc.y), w / zoom)\n            drawLine(col, Offset(cc.x, cc.y - arm), Offset(cc.x, cc.y + arm), w / zoom)\n        }\n    }\n}\n\n',
          'Heatmap: moderate markers')
print(">> FINAL INSPECTION restore applied (3D proportions, zoom, target data box, summary numbers).")


# ==============================================================================
# صفحتا التجميع: خريطة شبكية بأرقام، حدود الهدف، تدوير/قلب/تكبير/تصغير، 3D، العمق وأبعاد الإشارة
# ==============================================================================
FILES['app/src/main/java/io/mycompany/gradiometer/bluetooth/SurveyMapMath.kt'] = r'''package io.mycompany.gradiometer.bluetooth

import kotlin.math.abs
import kotlin.math.max
import kotlin.math.min

/** حسابات خريطة التجميع (بلا أي اعتماد على Android): التدوير/القلب، امتداد الهدف، حدوده، وتقدير الضجيج. */

/** اتجاه العرض: تدوير بأرباع دورة مع عقارب الساعة، بعد القلب الأفقي/الرأسي. للعرض فقط. */
internal class MapOrientation(
    val rows: Int, val cols: Int,
    val turns: Int, val flipH: Boolean, val flipV: Boolean
) {
    private val t = ((turns % 4) + 4) % 4
    val viewRows: Int = if (t % 2 == 0) rows else cols
    val viewCols: Int = if (t % 2 == 0) cols else rows

    /** خلية البيانات (صف، عمود) ← موضعها على الشاشة */
    fun toView(r: Int, c: Int): Pair<Int, Int> {
        val fr = if (flipV) rows - 1 - r else r
        val fc = if (flipH) cols - 1 - c else c
        return when (t) {
            0 -> fr to fc
            1 -> fc to rows - 1 - fr
            2 -> rows - 1 - fr to cols - 1 - fc
            else -> cols - 1 - fc to fr
        }
    }

    /** موضع على الشاشة ← خلية البيانات */
    fun toData(vr: Int, vc: Int): Pair<Int, Int> {
        val (fr, fc) = when (t) {
            0 -> vr to vc
            1 -> rows - 1 - vc to vr
            2 -> rows - 1 - vr to cols - 1 - vc
            else -> vc to cols - 1 - vr
        }
        return (if (flipV) rows - 1 - fr else fr) to (if (flipH) cols - 1 - fc else fc)
    }

    fun view(matrix: List<FloatArray>): List<FloatArray> = List(viewRows) { vr ->
        FloatArray(viewCols) { vc ->
            val (r, c) = toData(vr, vc)
            matrix[r][c]
        }
    }
}

/**
 * امتداد الشذوذ عند نصف الذروة حول خلية الذروة.
 * الإحداثيات بوحدة الخلايا (مركز الخلية = رقم صحيح). هذا امتداد الإشارة وليس حجم الجسم.
 */
internal class TargetFootprint(
    val cells: Set<Int>,                       // r * cols + c
    val minCol: Float, val maxCol: Float,
    val minRow: Float, val maxRow: Float,
    val truncated: Boolean                     // يصل إلى حافة الشبكة أو إلى خلايا غير مقاسة
)

internal fun targetFootprint(a: FieldAnalysis): TargetFootprint? {
    val rows = a.matrix.size
    val cols = if (rows > 0) a.matrix[0].size else 0
    if (rows == 0 || cols == 0) return null
    val pd = a.peakValue - a.ref
    if (!pd.isFinite() || pd == 0f) return null
    fun level(r: Int, c: Int): Float = (a.matrix[r][c] - a.ref) / pd   // 1 عند الذروة
    val cells = LinkedHashSet<Int>()
    val queue = ArrayDeque<Int>()
    val start = a.peakRow * cols + a.peakCol
    cells.add(start); queue.add(start)
    var minC = a.peakCol.toFloat(); var maxC = minC
    var minR = a.peakRow.toFloat(); var maxR = minR
    var truncated = false
    while (queue.isNotEmpty()) {
        val k = queue.removeFirst()
        val r = k / cols
        val c = k % cols
        for (dr in -1..1) for (dc in -1..1) {
            if (dr == 0 && dc == 0) continue
            val nr = r + dr
            val nc = c + dc
            val straight = dr == 0 || dc == 0
            if (nr !in 0 until rows || nc !in 0 until cols) {
                if (straight) truncated = true
                continue
            }
            val l = level(nr, nc)
            if (l.isFinite() && l >= 0.5f) {
                if (cells.add(nr * cols + nc)) queue.add(nr * cols + nc)
            } else if (straight && !l.isFinite()) truncated = true
        }
        // موضع عبور نصف الذروة بين هذه الخلية وجارتها (استيفاء خطي)
        val here = level(r, c)
        fun edge(nr: Int, nc: Int): Float {
            if (nr !in 0 until rows || nc !in 0 until cols) return 0f
            val l = level(nr, nc)
            if (!l.isFinite() || l >= 0.5f) return 0f
            return ((here - 0.5f) / (here - l)).coerceIn(0f, 1f)
        }
        minC = min(minC, c - edge(r, c - 1)); maxC = max(maxC, c + edge(r, c + 1))
        minR = min(minR, r - edge(r - 1, c)); maxR = max(maxR, r + edge(r + 1, c))
    }
    return TargetFootprint(cells, minC, maxC, minR, maxR, truncated)
}

/**
 * ضجيج القياس: وسيط الفرق بين كل خلية ومتوسط جاراتها (لا يتأثر كثيراً بالأهداف العريضة).
 * NaN إن كانت الخلايا المقاسة قليلة.
 */
internal fun localNoise(m: List<FloatArray>): Float {
    val res = ArrayList<Float>()
    for (r in m.indices) for (c in m[r].indices) {
        val v = m[r][c]
        if (!v.isFinite()) continue
        var s = 0f
        var n = 0
        for ((nr, nc) in listOf(r - 1 to c, r + 1 to c, r to c - 1, r to c + 1)) {
            val x = m.getOrNull(nr)?.getOrNull(nc) ?: continue
            if (x.isFinite()) { s += x; n++ }
        }
        if (n >= 2) res.add(abs(v - s / n))
    }
    if (res.size < 8) return Float.NaN
    res.sort()
    return res[res.size / 2] * 1.4826f
}

/** الإشارة ضعيفة: الذروة أقل من 5 أضعاف الضجيج المحلي، فلا يُعرض هدف ولا عمق. */
internal fun isWeakSignal(a: FieldAnalysis): Boolean {
    val peak = abs(a.peakValue - a.ref)
    if (!(peak > 0f)) return true
    val noise = localNoise(a.matrix)
    return noise.isFinite() && peak < 5f * noise
}

/** قطعة من خط حدود الهدف بإحداثيات خلايا العرض (x = عمود، y = صف). */
internal class Segment(val x0: Float, val y0: Float, val x1: Float, val y1: Float)

/** حدود الهدف (marching squares) عند المستوى 0.5 للمنطقة المتصلة بالذروة فقط، بإحداثيات العرض. */
internal fun targetOutline(a: FieldAnalysis, fp: TargetFootprint, o: MapOrientation): List<Segment> {
    val pd = a.peakValue - a.ref
    // شبكة مبطَّنة بحلقة قيمتها 0 عند حافة الأرض حتى يُغلق الخط عند الأطراف
    val h = o.viewRows + 2
    val w = o.viewCols + 2
    val g = Array(h) { FloatArray(w) }
    for (vr in 0 until o.viewRows) for (vc in 0 until o.viewCols) {
        val (r, c) = o.toData(vr, vc)
        val l = (a.matrix[r][c] - a.ref) / pd
        g[vr + 1][vc + 1] = when {
            !l.isFinite() -> 0f
            l >= 0.5f && (r * o.cols + c) !in fp.cells -> 0f
            else -> l
        }
    }
    fun px(j: Int) = (j - 1f).coerceIn(-0.5f, o.viewCols - 0.5f)
    fun py(i: Int) = (i - 1f).coerceIn(-0.5f, o.viewRows - 0.5f)
    val out = ArrayList<Segment>()
    for (i in 0 until h - 1) for (j in 0 until w - 1) {
        val corners = listOf(i to j, i to j + 1, i + 1 to j + 1, i + 1 to j)
        val pts = ArrayList<Pair<Float, Float>>(4)
        for (k in 0 until 4) {
            val (ai, aj) = corners[k]
            val (bi, bj) = corners[(k + 1) % 4]
            val va = g[ai][aj]
            val vb = g[bi][bj]
            if ((va >= 0.5f) != (vb >= 0.5f)) {
                val t = (0.5f - va) / (vb - va)
                pts.add((px(aj) + (px(bj) - px(aj)) * t) to (py(ai) + (py(bi) - py(ai)) * t))
            }
        }
        for (k in 0 until pts.size - 1 step 2) {
            out.add(Segment(pts[k].first, pts[k].second, pts[k + 1].first, pts[k + 1].second))
        }
    }
    return out
}
'''
FILES['app/src/main/java/io/mycompany/gradiometer/bluetooth/SurveyMap.kt'] = r'''package io.mycompany.gradiometer.bluetooth

import android.graphics.Bitmap
import android.graphics.Paint
import android.graphics.Typeface
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.gestures.detectTapGestures
import androidx.compose.foundation.gestures.detectTransformGestures
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberUpdatedState
import androidx.compose.runtime.saveable.Saver
import androidx.compose.runtime.saveable.listSaver
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clipToBounds
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.FilterQuality
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.drawscope.drawIntoCanvas
import androidx.compose.ui.graphics.nativeCanvas
import androidx.compose.ui.graphics.toArgb
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.IntOffset
import androidx.compose.ui.unit.IntSize
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import io.mycompany.gradiometer.i18n.AppLanguage
import io.mycompany.gradiometer.i18n.Text
import java.util.Locale
import kotlin.math.abs
import kotlin.math.max
import kotlin.math.min
import kotlin.math.sqrt

/** حالة عرض خريطة التجميع (تُحفظ عند فتح الإعدادات والرجوع). */
internal class SurveyMapState(
    initTurns: Int = 0, initFlipH: Boolean = false, initFlipV: Boolean = false, initLabels: Int = 1
) {
    var turns by mutableStateOf(initTurns)
    var flipH by mutableStateOf(initFlipH)
    var flipV by mutableStateOf(initFlipV)
    var labels by mutableStateOf(initLabels)          // 1 = أرقام داخل المربعات، 0 = بدون
    var zoom by mutableStateOf(1f)
    var pan by mutableStateOf(Offset.Zero)
    var yaw by mutableStateOf(35f)
    var pitch by mutableStateOf(40f)
    var zoom3d by mutableStateOf(1f)

    fun reset() {
        turns = 0; flipH = false; flipV = false; zoom = 1f; pan = Offset.Zero
        yaw = 35f; pitch = 40f; zoom3d = 1f
    }

    companion object {
        val Save: Saver<SurveyMapState, Any> = listSaver(
            save = { listOf(it.turns, if (it.flipH) 1 else 0, if (it.flipV) 1 else 0, it.labels) },
            restore = { SurveyMapState(it[0], it[1] == 1, it[2] == 1, it[3]) }
        )
    }
}

@Composable
internal fun rememberSurveyMapState(): SurveyMapState =
    rememberSaveable(saver = SurveyMapState.Save) { SurveyMapState() }

private fun tr(ar: String, en: String) = if (AppLanguage.english) en else ar
private fun Float.f(digits: Int) = String.format(Locale.US, "%.${digits}f", this)
private fun cellText(v: Float) = if (abs(v) >= 100f) v.f(0) else v.f(1)

/** مستطيل الشبكة على الشاشة: يحافظ على نسبة تقريبية للأبعاد الحقيقية ثم يطبّق التكبير والتحريك. */
private fun gridRect(w: Float, h: Float, aspect: Float, zoom: Float, pan: Offset): Pair<Offset, Size> {
    var gw = w * 0.96f
    var gh = gw / aspect
    if (gh > h * 0.96f) { gh = h * 0.96f; gw = gh * aspect }
    val size = Size(gw * zoom, gh * zoom)
    return Offset((w - size.width) / 2f + pan.x, (h - size.height) / 2f + pan.y) to size
}

private fun clampPan(p: Offset, w: Float, h: Float, aspect: Float, zoom: Float): Offset {
    val s = gridRect(w, h, aspect, zoom, Offset.Zero).second
    val mx = max(0f, (s.width - w) / 2f)
    val my = max(0f, (s.height - h) / 2f)
    return Offset(p.x.coerceIn(-mx, mx), p.y.coerceIn(-my, my))
}

/** صورة ملونة منعّمة (استيفاء ثنائي الخطية بين مراكز الخلايا)؛ الخلايا غير المقاسة داكنة. */
private fun smoothBitmap(m: List<FloatArray>, sc: ColorScale, smooth: Boolean): ImageBitmap {
    val rows = m.size
    val cols = m[0].size
    val k = if (smooth) sqrt(160000f / (rows * cols)).toInt().coerceIn(2, 20) else 1
    val w = cols * k
    val h = rows * k
    val empty = Color(0xFF14213D).toArgb()
    val px = IntArray(w * h)
    for (y in 0 until h) for (x in 0 until w) {
        val own = m[y / k][x / k]
        if (!own.isFinite()) { px[y * w + x] = empty; continue }
        val fx = ((x + 0.5f) / k - 0.5f).coerceIn(0f, cols - 1f)
        val fy = ((y + 0.5f) / k - 0.5f).coerceIn(0f, rows - 1f)
        val c0 = fx.toInt(); val r0 = fy.toInt()
        val c1 = min(c0 + 1, cols - 1); val r1 = min(r0 + 1, rows - 1)
        val tx = fx - c0; val ty = fy - r0
        fun at(r: Int, c: Int) = m[r][c].let { if (it.isFinite()) it else own }
        val top = at(r0, c0) * (1 - tx) + at(r0, c1) * tx
        val bottom = at(r1, c0) * (1 - tx) + at(r1, c1) * tx
        val v = if (smooth) top * (1 - ty) + bottom * ty else own
        px[y * w + x] = sc.color(v).toArgb()
    }
    val bmp = Bitmap.createBitmap(w, h, Bitmap.Config.ARGB_8888)
    bmp.setPixels(px, 0, w, 0, 0, w, h)
    return bmp.asImageBitmap()
}

/**
 * خريطة صفحتي التجميع: شبكة بخطوط بيضاء وأرقام داخل المربعات، حدود الهدف، تدوير/قلب/تكبير/تصغير،
 * عرض 3D قابل للتدوير، وشريط ببيانات الهدف (العمق التقريبي وأبعاد الشذوذ الظاهرية).
 */
@Composable
internal fun SurveyMapPanel(
    state: SurveyMapState,
    analysis: FieldAnalysis?, scale: ColorScale?, depth: DepthEstimate?,
    ui: GridScanUiState,
    view3d: Boolean, onView3d: (Boolean) -> Unit,
    smooth: Boolean,
    selected: Pair<Int, Int>?, onSelect: (Pair<Int, Int>) -> Unit,
    note: String?,
    onDetails: () -> Unit,
    modifier: Modifier = Modifier
) {
    val cfg = ui.config
    // أبعاد البيانات المعروضة (قد تختلف عن الإعدادات عند فتح مسح محفوظ)
    val rows = analysis?.matrix?.size ?: if (ui.s1.isNotEmpty()) ui.s1.size else cfg.lines
    val cols = analysis?.matrix?.get(0)?.size ?: if (ui.s1.isNotEmpty()) ui.s1[0].size else cfg.pointsPerLine
    val weak = remember(analysis) { analysis == null || isWeakSignal(analysis) }
    val target = remember(analysis, weak) { if (analysis == null || weak) null else targetFootprint(analysis) }
    val okDepth = depth?.takeIf { target != null && it.depthM.isFinite() && it.depthM > 0f }

    Column(modifier, verticalArrangement = Arrangement.spacedBy(3.dp)) {
        // ---- أزرار الخريطة (سطر واحد قابل للسحب) ----
        Row(
            Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()),
            horizontalArrangement = Arrangement.spacedBy(4.dp)
        ) {
            MapButton(if (view3d) "2D" else "3D") { onView3d(!view3d) }
            MapButton("➖") {
                if (view3d) state.zoom3d = (state.zoom3d / 1.3f).coerceIn(0.4f, 8f)
                else { state.zoom = (state.zoom / 1.3f).coerceIn(0.4f, 8f); state.pan = Offset.Zero }
            }
            MapButton("➕") {
                if (view3d) state.zoom3d = (state.zoom3d * 1.3f).coerceIn(0.4f, 8f)
                else state.zoom = (state.zoom * 1.3f).coerceIn(0.4f, 8f)
            }
            if (!view3d) {
                MapButton(tr("⟳ تدوير", "⟳ Rotate")) { state.turns = (state.turns + 1) % 4; state.pan = Offset.Zero }
                MapButton(tr("⇆ قلب أفقي", "⇆ Flip H")) { state.flipH = !state.flipH }
                MapButton(tr("⇅ قلب رأسي", "⇅ Flip V")) { state.flipV = !state.flipV }
                MapButton(if (state.labels == 1) tr("إخفاء الأرقام", "Hide numbers") else tr("إظهار الأرقام", "Show numbers")) {
                    state.labels = 1 - state.labels
                }
            }
            MapButton(tr("إعادة", "Reset")) { state.reset() }
        }

        Box(
            Modifier.weight(1f).fillMaxWidth().background(Color(0xFF070B18)).clipToBounds()
        ) {
            if (view3d) {
                Canvas(
                    Modifier.fillMaxSize().pointerInput(state) {
                        detectTransformGestures { _, pan, zoomChange, _ ->
                            state.yaw += pan.x * 0.4f
                            state.pitch = (state.pitch - pan.y * 0.3f).coerceIn(0f, 90f)
                            state.zoom3d = (state.zoom3d * zoomChange).coerceIn(0.4f, 8f)
                        }
                    }
                ) {
                    if (analysis != null && scale != null) {
                        drawScene3D(analysis, scale, cfg, View3DMode.Surface, 0f, state.yaw, state.pitch, state.zoom3d)
                    }
                }
            } else {
                val o = remember(rows, cols, state.turns, state.flipH, state.flipV) {
                    MapOrientation(rows, cols, state.turns, state.flipH, state.flipV)
                }
                // نسبة العرض إلى الارتفاع من الأبعاد الحقيقية، محصورة حتى تبقى المربعات مقروءة
                val widthM = cfg.lineLengthM / (cols - 1).coerceAtLeast(1) * cols
                val heightM = cfg.lineSpacingM * rows
                val raw = (widthM / heightM.coerceAtLeast(1e-3f)).takeIf { it.isFinite() && it > 0f } ?: 1f
                val aspect = (if (state.turns % 2 == 0) raw else 1f / raw).coerceIn(0.6f, 1.6f)
                val view = remember(analysis, o) { analysis?.let { o.view(it.matrix) } }
                val bitmap = remember(view, scale, smooth) {
                    if (view != null && scale != null) smoothBitmap(view, scale, smooth) else null
                }
                val outline = remember(analysis, target, o) {
                    if (analysis != null && target != null) targetOutline(analysis, target, o) else emptyList()
                }
                val select by rememberUpdatedState(onSelect)
                val paint = remember {
                    Paint(Paint.ANTI_ALIAS_FLAG).apply {
                        textAlign = Paint.Align.CENTER
                        typeface = Typeface.DEFAULT_BOLD
                    }
                }
                Canvas(
                    Modifier
                        .fillMaxSize()
                        .pointerInput(aspect) {
                            detectTransformGestures { centroid, pan, zoomChange, _ ->
                                val old = state.zoom
                                val ns = (old * zoomChange).coerceIn(0.4f, 8f)
                                val k = ns / old
                                val rel = centroid - Offset(size.width / 2f, size.height / 2f)
                                val moved = rel - (rel - state.pan) * k + pan
                                state.zoom = ns
                                state.pan = clampPan(moved, size.width.toFloat(), size.height.toFloat(), aspect, ns)
                            }
                        }
                        .pointerInput(o, aspect) {
                            detectTapGestures(
                                onDoubleTap = { state.zoom = 1f; state.pan = Offset.Zero },
                                onTap = { p ->
                                    val (org, s) = gridRect(size.width.toFloat(), size.height.toFloat(), aspect, state.zoom, state.pan)
                                    val x = (p.x - org.x) / s.width
                                    val y = (p.y - org.y) / s.height
                                    if (x >= 0f && x < 1f && y >= 0f && y < 1f) {
                                        select(o.toData((y * o.viewRows).toInt(), (x * o.viewCols).toInt()))
                                    }
                                }
                            )
                        }
                ) {
                    val (org, s) = gridRect(size.width, size.height, aspect, state.zoom, state.pan)
                    val cw = s.width / o.viewCols
                    val ch = s.height / o.viewRows
                    fun cellOrigin(vr: Int, vc: Int) = Offset(org.x + vc * cw, org.y + vr * ch)

                    drawRect(Color(0xFF14213D), org, s)
                    if (bitmap != null) {
                        drawImage(
                            image = bitmap,
                            srcOffset = IntOffset.Zero,
                            srcSize = IntSize(bitmap.width, bitmap.height),
                            dstOffset = IntOffset(org.x.toInt(), org.y.toInt()),
                            dstSize = IntSize(s.width.toInt(), s.height.toInt()),
                            filterQuality = if (smooth) FilterQuality.Medium else FilterQuality.None
                        )
                    }
                    // خطوط الشبكة
                    val line = Color.White.copy(alpha = 0.75f)
                    for (i in 0..o.viewRows) drawLine(line, Offset(org.x, org.y + i * ch), Offset(org.x + s.width, org.y + i * ch), 1.5f)
                    for (j in 0..o.viewCols) drawLine(line, Offset(org.x + j * cw, org.y), Offset(org.x + j * cw, org.y + s.height), 1.5f)

                    // الخط الجاري مسحه
                    if (ui.phase == ScanPhase.ReadyForLine || ui.phase == ScanPhase.Recording) {
                        if (ui.currentLine in 0 until rows) {
                            val a0 = o.toView(ui.currentLine, 0)
                            val a1 = o.toView(ui.currentLine, cols - 1)
                            val p0 = cellOrigin(min(a0.first, a1.first), min(a0.second, a1.second))
                            val p1 = cellOrigin(max(a0.first, a1.first) + 1, max(a0.second, a1.second) + 1)
                            drawRect(
                                if (ui.phase == ScanPhase.Recording) Color(0xFFFFEB3B) else Color.White,
                                p0, Size(p1.x - p0.x, p1.y - p0.y), style = Stroke(3.dp.toPx())
                            )
                        }
                    }

                    // حدود شكل الهدف
                    for ((color, width) in listOf(Color.Black to 4.dp.toPx(), Color.White to 1.5.dp.toPx())) {
                        for (g in outline) {
                            drawLine(
                                color,
                                Offset(org.x + (g.x0 + 0.5f) * cw, org.y + (g.y0 + 0.5f) * ch),
                                Offset(org.x + (g.x1 + 0.5f) * cw, org.y + (g.y1 + 0.5f) * ch),
                                width
                            )
                        }
                    }

                    // الأرقام داخل المربعات (تظهر عندما يتسع المربع؛ كبّر الخريطة لإظهارها)
                    if (view != null) {
                        val peak = analysis?.takeIf { target != null }?.let { o.toView(it.peakRow, it.peakCol) }
                        drawIntoCanvas { canvas ->
                            for (vr in 0 until o.viewRows) for (vc in 0 until o.viewCols) {
                                val v = view[vr][vc]
                                if (!v.isFinite()) continue
                                val p = cellOrigin(vr, vc)
                                if (p.x + cw < 0f || p.y + ch < 0f || p.x > size.width || p.y > size.height) continue
                                val isPeak = peak != null && peak.first == vr && peak.second == vc
                                if (state.labels != 1 && !isPeak) continue
                                val depthText = if (isPeak && okDepth != null) "${okDepth.depthM.f(2)}m" else null
                                val text = if (state.labels == 1) cellText(v) else depthText ?: continue
                                var textSize = min(cw / (max(text.length, 4) * 0.68f), ch * 0.36f).coerceAtMost(14.sp.toPx())
                                // عمق الهدف يبقى مقروءاً حتى لو كانت المربعات صغيرة
                                if (isPeak && depthText != null) textSize = max(textSize, 11.sp.toPx())
                                else if (textSize < 7.sp.toPx()) continue
                                paint.textSize = textSize
                                val cx = p.x + cw / 2f
                                val both = state.labels == 1 && depthText != null
                                val base = p.y + ch / 2f + textSize * (if (both) -0.15f else 0.35f)
                                fun put(t: String, y: Float, color: Int) {
                                    paint.style = Paint.Style.STROKE
                                    paint.strokeWidth = textSize * 0.22f
                                    paint.color = android.graphics.Color.BLACK
                                    canvas.nativeCanvas.drawText(t, cx, y, paint)
                                    paint.style = Paint.Style.FILL
                                    paint.color = color
                                    canvas.nativeCanvas.drawText(t, cx, y, paint)
                                }
                                put(text, base, if (state.labels == 1) android.graphics.Color.WHITE else android.graphics.Color.YELLOW)
                                if (both) put(depthText!!, base + textSize * 1.1f, android.graphics.Color.YELLOW)
                            }
                        }
                    }

                    // المربع المحدد
                    selected?.let { (r, c) ->
                        if (r in 0 until rows && c in 0 until cols) {
                            val (vr, vc) = o.toView(r, c)
                            drawRect(Color.Black, cellOrigin(vr, vc), Size(cw, ch), style = Stroke(3.dp.toPx()))
                            drawRect(Color(0xFFFFEB3B), cellOrigin(vr, vc), Size(cw, ch), style = Stroke(1.5.dp.toPx()))
                        }
                    }
                }
            }
            if (note != null) {
                Text(
                    note,
                    style = MaterialTheme.typography.bodySmall,
                    color = Color.White,
                    modifier = Modifier
                        .align(androidx.compose.ui.Alignment.BottomCenter)
                        .padding(4.dp)
                        .background(Color.Black.copy(alpha = 0.7f))
                        .padding(horizontal = 8.dp, vertical = 3.dp)
                )
            }
        }

        // ---- بيانات الهدف (النقر يفتح الإعدادات: شكل الهدف وارتفاع الحساس) ----
        if (analysis != null) {
            Column(
                Modifier
                    .fillMaxWidth()
                    .background(MaterialTheme.colorScheme.primaryContainer)
                    .clickable(onClick = onDetails)
                    .padding(horizontal = 8.dp, vertical = 3.dp)
            ) {
                val dx = cfg.lineLengthM / (cols - 1).coerceAtLeast(1)
                val dy = cfg.lineSpacingM
                if (target == null) {
                    Text(
                        tr("⚠ لا يوجد هدف واضح: الإشارة ضعيفة أو البيانات قليلة", "⚠ No clear target: weak signal or too little data"),
                        style = MaterialTheme.typography.bodySmall, fontWeight = FontWeight.Bold
                    )
                } else {
                    val depthText = if (okDepth != null) {
                        val lo = max(0f, okDepth.minDepthM)
                        "${okDepth.depthM.f(2)} ${tr("م", "m")} (${lo.f(2)}–${okDepth.maxDepthM.f(2)})"
                    } else tr("غير متاح", "n/a")
                    Text(
                        tr("🎯 العمق التقريبي: $depthText", "🎯 Approx. depth: $depthText"),
                        style = MaterialTheme.typography.bodyMedium, fontWeight = FontWeight.Bold
                    )
                    val alongM = (target.maxCol - target.minCol) * dx
                    val acrossM = (target.maxRow - target.minRow) * dy
                    val more = if (target.truncated) "≥ " else ""
                    Text(
                        tr(
                            "أبعاد الإشارة: على الخط $more${alongM.f(2)} م × بين الخطوط $more${acrossM.f(2)} م (ليست حجم الجسم)",
                            "Signal size: along line $more${alongM.f(2)} m × across $more${acrossM.f(2)} m (not object size)"
                        ),
                        style = MaterialTheme.typography.bodySmall
                    )
                    val warning = when {
                        okDepth != null && max(dx, dy) > okDepth.distanceM -> tr(
                            "⚠ المسافة بين القياسات (${max(dx, dy).f(2)} م) كبيرة: العمق غير موثوق، قلّلها وأعد المسح",
                            "⚠ Measurement spacing (${max(dx, dy).f(2)} m) is too coarse: depth unreliable, rescan finer"
                        )
                        depth != null && depth.warnings.isNotEmpty() -> "⚠ " + depthWarningText(depth.warnings.first())
                        else -> null
                    }
                    if (warning != null) Text(warning, style = MaterialTheme.typography.bodySmall, maxLines = 2)
                }
            }
        }
    }
}

@Composable
private fun MapButton(label: String, onClick: () -> Unit) {
    OutlinedButton(
        onClick = onClick,
        modifier = Modifier.height(30.dp),
        contentPadding = PaddingValues(horizontal = 10.dp, vertical = 0.dp)
    ) { Text(label, fontSize = 12.sp, maxLines = 1) }
}
'''
_zl_patch('app/src/main/java/io/mycompany/gradiometer/bluetooth/GridScanScreen.kt',
          '        // ---- الخريطة: كل المساحة المتبقية ----\n        val cfg = ui.config\n        val rows = if (ui.s1.isNotEmpty()) ui.s1.size else cfg.lines\n        val cols = if (ui.s1.isNotEmpty()) ui.s1[0].size else cfg.pointsPerLine\n\n        Box(\n            Modifier\n                .weight(1f)\n                .fillMaxWidth()\n                .clip(RoundedCornerShape(12.dp))\n                .background(MaterialTheme.colorScheme.surfaceVariant.copy(alpha = 0.3f)),\n            contentAlignment = Alignment.Center\n        ) {\n            if (view3d) {\n                Canvas(Modifier.fillMaxSize()) { drawBars3D(analysis, scale, rows, cols) }\n            } else {\n                Canvas(\n                    Modifier\n                        .fillMaxSize()\n                        .pointerInput(rows, cols) {\n                            detectTapGestures { p ->\n                                val c = (p.x / size.width * cols).toInt().coerceIn(0, cols - 1)\n                                val r = (p.y / size.height * rows).toInt().coerceIn(0, rows - 1)\n                                selected = r to c\n                            }\n                        }\n                ) {\n                    drawHeatmap2D(analysis, scale, heatBitmap, rows, cols, ui, selected)\n                }\n            }\n\n            // ---- تقدير العمق على الشاشة الرئيسية (النقر يفتح الإعدادات لتعديل شكل الهدف وارتفاع الحساس) ----\n            val dep = depth\n            if (analysis != null && dep != null) {\n                val ok = dep.depthM.isFinite()\n                val peakTxt = stringResource(R.string.grid_peak_position, analysis.peakRow + 1, analysis.peakCol + 1)\n                val depthTxt = if (ok) {\n                    stringResource(R.string.grid_depth_summary, dep.depthM, dep.minDepthM, dep.maxDepthM, peakTxt) +\n                            if (dep.warnings.isNotEmpty()) " ⚠" else ""\n                } else {\n                    stringResource(R.string.grid_depth_error, dep.warnings.firstOrNull()?.let { depthWarningText(it) }.orEmpty())\n                }\n                Text(\n                    depthTxt,\n                    fontSize = d.font,\n                    fontWeight = FontWeight.SemiBold,\n                    color = if (ok) MaterialTheme.colorScheme.onPrimaryContainer else MaterialTheme.colorScheme.error,\n                    modifier = Modifier\n                        .align(Alignment.TopCenter)\n                        .padding(6.dp)\n                        .clip(RoundedCornerShape(8.dp))\n                        .clickable { showSettings = true }\n                        .background(MaterialTheme.colorScheme.primaryContainer.copy(alpha = 0.92f))\n                        .padding(horizontal = 8.dp, vertical = 4.dp)\n                )\n            }\n\n            val sel = selected\n            val note: String? = when {\n                sel != null && !view3d -> {\n                    val r = sel.first\n                    val c = sel.second\n                    val base = stringResource(R.string.grid_line_point, r + 1, c + 1)\n\n                    if (fixedSource == null) {\n                        // وضع الجراديومتر: عرض القيمتين والفرق\n                        val s1Val = ui.s1.getOrNull(r)?.getOrNull(c) ?: Float.NaN\n                        val s2Val = ui.s2.getOrNull(r)?.getOrNull(c) ?: Float.NaN\n                        if (s1Val.isFinite()) {\n                            if (s2Val.isFinite()) {\n                                stringResource(R.string.grid_cell_both, base, s1Val, s2Val, s1Val - s2Val)\n                            } else {\n                                stringResource(R.string.grid_cell_one, base, s1Val)\n                            }\n                        } else {\n                            stringResource(R.string.grid_cell_unmeasured, base)\n                        }\n                    } else {\n                        // وضع الماغنومتر: عرض قيمة الحساس السفلي فقط\n                        val valS = if (fixedSource == FieldSource.S1)\n                            ui.s1.getOrNull(r)?.getOrNull(c) ?: Float.NaN\n                        else\n                            ui.s2.getOrNull(r)?.getOrNull(c) ?: Float.NaN\n\n                        if (valS.isFinite()) stringResource(R.string.grid_cell_single, base, valS, UNIT_LABEL) else stringResource(R.string.grid_cell_unmeasured, base)\n                    }\n                }\n                scale == null ->\n                    if (ui.phase == ScanPhase.Idle) "ابدأ جلسة لعرض الخريطة" else "لا توجد بيانات مكتملة بعد"\n                else -> null\n            }\n            if (note != null) {\n                Text(\n                    note,\n                    style = MaterialTheme.typography.bodySmall,\n                    fontWeight = FontWeight.Medium,\n                    modifier = Modifier\n                        .align(Alignment.BottomCenter)\n                        .padding(6.dp)\n                        .background(MaterialTheme.colorScheme.surface.copy(alpha = 0.75f), RoundedCornerShape(6.dp))\n                        .padding(horizontal = 8.dp, vertical = 4.dp)\n                )\n            }\n        }\n\n',
          '        // ---- الخريطة: كل المساحة المتبقية ----\n        val sel = selected\n        val note: String? = when {\n            sel != null && !view3d -> {\n                val r = sel.first\n                val c = sel.second\n                val base = stringResource(R.string.grid_line_point, r + 1, c + 1)\n\n                if (fixedSource == null) {\n                    // وضع الجراديومتر: عرض القيمتين والفرق\n                    val s1Val = ui.s1.getOrNull(r)?.getOrNull(c) ?: Float.NaN\n                    val s2Val = ui.s2.getOrNull(r)?.getOrNull(c) ?: Float.NaN\n                    if (s1Val.isFinite()) {\n                        if (s2Val.isFinite()) {\n                            stringResource(R.string.grid_cell_both, base, s1Val, s2Val, s1Val - s2Val)\n                        } else {\n                            stringResource(R.string.grid_cell_one, base, s1Val)\n                        }\n                    } else {\n                        stringResource(R.string.grid_cell_unmeasured, base)\n                    }\n                } else {\n                    // وضع الماغنومتر: عرض قيمة الحساس السفلي فقط\n                    val valS = if (fixedSource == FieldSource.S1)\n                        ui.s1.getOrNull(r)?.getOrNull(c) ?: Float.NaN\n                    else\n                        ui.s2.getOrNull(r)?.getOrNull(c) ?: Float.NaN\n\n                    if (valS.isFinite()) stringResource(R.string.grid_cell_single, base, valS, UNIT_LABEL) else stringResource(R.string.grid_cell_unmeasured, base)\n                }\n            }\n            scale == null ->\n                if (ui.phase == ScanPhase.Idle) "ابدأ جلسة لعرض الخريطة" else "لا توجد بيانات مكتملة بعد"\n            else -> null\n        }\n\n        SurveyMapPanel(\n            state = mapState,\n            analysis = analysis, scale = scale, depth = depth,\n            ui = ui,\n            view3d = view3d, onView3d = { view3d = it },\n            smooth = smooth,\n            selected = selected, onSelect = { selected = it },\n            note = note,\n            onDetails = { showSettings = true },\n            modifier = Modifier.weight(1f).fillMaxWidth()\n        )\n\n',
          'Collection map: new grid map with target data')
_zl_patch('app/src/main/java/io/mycompany/gradiometer/bluetooth/GridScanScreen.kt',
          '    var view3d by rememberSaveable { mutableStateOf(false) }\n    var selected by remember(ui.s1)',
          '    var view3d by rememberSaveable { mutableStateOf(false) }\n    val mapState = rememberSurveyMapState()\n    var selected by remember(ui.s1)',
          'Collection map: view state')
_zl_patch('app/src/main/java/io/mycompany/gradiometer/bluetooth/GridScanScreen.kt',
          '    val heatBitmap = remember(analysis, scale, smooth, view3d) {\n        if (analysis != null && scale != null && smooth && !view3d) buildHeatBitmap(analysis, scale) else null\n    }\n\n',
          '    // (صورة الخريطة تُبنى داخل SurveyMapPanel)\n\n',
          'Collection map: drop old bitmap')
print(">> COLLECTION MAP: new survey map applied.")


# ==============================================================================
# زر حفظ صورة الخريطة في صفحتي التجميع
# ==============================================================================
FILES['app/src/main/java/io/mycompany/gradiometer/bluetooth/SaveMapPicture.kt'] = r'''package io.mycompany.gradiometer.bluetooth

import android.Manifest
import android.content.ContentValues
import android.content.Context
import android.content.pm.PackageManager
import android.graphics.Bitmap
import android.graphics.Canvas
import android.graphics.Paint
import android.graphics.Typeface
import android.media.MediaScannerConnection
import android.os.Build
import android.os.Environment
import android.provider.MediaStore
import android.widget.Toast
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.rememberUpdatedState
import androidx.compose.runtime.setValue
import androidx.compose.ui.graphics.asAndroidBitmap
import androidx.compose.ui.graphics.layer.GraphicsLayer
import androidx.compose.ui.platform.LocalContext
import io.mycompany.gradiometer.i18n.AppLanguage
import java.io.File
import java.io.FileOutputStream
import java.io.IOException
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale
import kotlin.coroutines.cancellation.CancellationException
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext

private const val FOLDER = "Gradiometer"

/** يضيف سطراً أعلى الصورة: اسم الصفحة وتاريخ الحفظ. */
private fun withHeader(shot: Bitmap, title: String, date: String): Bitmap {
    val text = (shot.width / 24f).coerceIn(18f, 48f)
    val header = (text * 3.2f).toInt()
    val out = Bitmap.createBitmap(shot.width, shot.height + header, Bitmap.Config.ARGB_8888)
    val canvas = Canvas(out)
    canvas.drawColor(android.graphics.Color.rgb(7, 11, 24))
    val paint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        color = android.graphics.Color.WHITE
        textAlign = Paint.Align.CENTER
        typeface = Typeface.DEFAULT_BOLD
        textSize = text
    }
    canvas.drawText(title, out.width / 2f, text * 1.35f, paint)
    paint.textSize = text * 0.8f
    canvas.drawText(date, out.width / 2f, text * 2.6f, paint)
    canvas.drawBitmap(shot, 0f, header.toFloat(), null)
    return out
}

/** يحفظ الصورة PNG في Pictures/Gradiometer حتى تظهر في معرض الهاتف. يرمي استثناءً عند الفشل. */
private fun writePicture(context: Context, bitmap: Bitmap, name: String) {
    fun compress(out: java.io.OutputStream) {
        if (!bitmap.compress(Bitmap.CompressFormat.PNG, 100, out)) throw IOException("compress failed")
    }
    if (Build.VERSION.SDK_INT >= 29) {
        val resolver = context.contentResolver
        val values = ContentValues().apply {
            put(MediaStore.Images.Media.DISPLAY_NAME, name)
            put(MediaStore.Images.Media.MIME_TYPE, "image/png")
            put(MediaStore.Images.Media.RELATIVE_PATH, Environment.DIRECTORY_PICTURES + "/" + FOLDER)
            put(MediaStore.Images.Media.IS_PENDING, 1)
        }
        val uri = resolver.insert(MediaStore.Images.Media.EXTERNAL_CONTENT_URI, values)
            ?: throw IOException("insert failed")
        try {
            (resolver.openOutputStream(uri) ?: throw IOException("open failed")).use { compress(it) }
            val done = ContentValues().apply { put(MediaStore.Images.Media.IS_PENDING, 0) }
            resolver.update(uri, done, null, null)
        } catch (e: Exception) {
            resolver.delete(uri, null, null) // لا نترك صورة ناقصة في المعرض
            throw e
        }
    } else {
        @Suppress("DEPRECATION")
        val dir = File(Environment.getExternalStoragePublicDirectory(Environment.DIRECTORY_PICTURES), FOLDER)
        if (!dir.isDirectory && !dir.mkdirs()) throw IOException("mkdirs failed")
        val file = File(dir, name)
        FileOutputStream(file).use { compress(it) }
        MediaScannerConnection.scanFile(context.applicationContext, arrayOf(file.absolutePath), arrayOf("image/png"), null)
    }
}

/**
 * يعيد دالة تحفظ محتوى [layer] (الخريطة كما تظهر على الشاشة مع بيانات الهدف) صورةً في المعرض.
 * على أندرويد 9 وما قبله يطلب إذن التخزين أول مرة.
 */
@Composable
internal fun rememberMapPictureSaver(layer: GraphicsLayer, title: String, kind: String): () -> Unit {
    val context = LocalContext.current
    val scope = rememberCoroutineScope()
    var busy by remember { mutableStateOf(false) }
    val currentTitle by rememberUpdatedState(title)
    val currentKind by rememberUpdatedState(kind)

    fun toast(ar: String, en: String) =
        Toast.makeText(context, if (AppLanguage.english) en else ar, Toast.LENGTH_LONG).show()

    fun capture() {
        if (busy) return
        busy = true
        scope.launch {
            try {
                val shot = layer.toImageBitmap().asAndroidBitmap().copy(Bitmap.Config.ARGB_8888, false)
                val now = Date()
                val date = SimpleDateFormat("yyyy-MM-dd HH:mm", Locale.US).format(now)
                val name = currentKind + "_" + SimpleDateFormat("yyyyMMdd_HHmmss_SSS", Locale.US).format(now) + ".png"
                withContext(Dispatchers.IO) { writePicture(context, withHeader(shot, currentTitle, date), name) }
                toast("تم حفظ الصورة في المعرض (Pictures/$FOLDER)", "Picture saved to gallery (Pictures/$FOLDER)")
            } catch (e: CancellationException) {
                throw e
            } catch (e: Exception) {
                toast("تعذّر حفظ الصورة", "Could not save the picture")
            } finally {
                busy = false
            }
        }
    }

    val permission = rememberLauncherForActivityResult(ActivityResultContracts.RequestPermission()) { granted ->
        if (granted) capture()
        else toast("لا يمكن حفظ الصورة بدون إذن التخزين", "Storage permission is needed to save the picture")
    }

    return {
        if (Build.VERSION.SDK_INT < 29 &&
            context.checkSelfPermission(Manifest.permission.WRITE_EXTERNAL_STORAGE) != PackageManager.PERMISSION_GRANTED
        ) {
            permission.launch(Manifest.permission.WRITE_EXTERNAL_STORAGE)
        } else {
            capture()
        }
    }
}
'''
_zl_patch('app/src/main/AndroidManifest.xml',
          '    <uses-permission android:name="android.permission.POST_NOTIFICATIONS" />\n',
          '    <uses-permission android:name="android.permission.POST_NOTIFICATIONS" />\n    <!-- حفظ صورة الخريطة في المعرض على أندرويد 9 وما قبله -->\n    <uses-permission android:name="android.permission.WRITE_EXTERNAL_STORAGE" android:maxSdkVersion="28" />\n',
          'Save picture: storage permission (old Android)')
_zl_patch('app/src/main/java/io/mycompany/gradiometer/bluetooth/SurveyMap.kt',
          'import androidx.compose.ui.draw.clipToBounds\n',
          'import androidx.compose.ui.draw.clipToBounds\nimport androidx.compose.ui.draw.drawWithContent\nimport androidx.compose.ui.graphics.layer.drawLayer\nimport androidx.compose.ui.graphics.rememberGraphicsLayer\n',
          'Save picture: imports')
_zl_patch('app/src/main/java/io/mycompany/gradiometer/bluetooth/SurveyMap.kt',
          '    onDetails: () -> Unit,\n    modifier: Modifier = Modifier\n) {',
          '    onDetails: () -> Unit,\n    pictureTitle: String, pictureKind: String,\n    modifier: Modifier = Modifier\n) {',
          'Save picture: parameters')
_zl_patch('app/src/main/java/io/mycompany/gradiometer/bluetooth/SurveyMap.kt',
          '    Column(modifier, verticalArrangement = Arrangement.spacedBy(3.dp)) {\n',
          '    // تُسجَّل الخريطة وبيانات الهدف في طبقة رسم حتى تُحفظ صورةً كما تظهر\n    val pictureLayer = rememberGraphicsLayer()\n    val savePicture = rememberMapPictureSaver(pictureLayer, pictureTitle, pictureKind)\n\n    Column(modifier, verticalArrangement = Arrangement.spacedBy(3.dp)) {\n',
          'Save picture: layer')
_zl_patch('app/src/main/java/io/mycompany/gradiometer/bluetooth/SurveyMap.kt',
          '            MapButton(if (view3d) "2D" else "3D") { onView3d(!view3d) }\n',
          '            MapButton(if (view3d) "2D" else "3D") { onView3d(!view3d) }\n            MapButton(tr("💾 حفظ الصورة", "💾 Save picture"), enabled = analysis != null, onClick = savePicture)\n',
          'Save picture: button')
_zl_patch('app/src/main/java/io/mycompany/gradiometer/bluetooth/SurveyMap.kt',
          '        Box(\n            Modifier.weight(1f).fillMaxWidth().background(Color(0xFF070B18)).clipToBounds()\n        ) {',
          '        Column(\n            Modifier.weight(1f).fillMaxWidth().drawWithContent {\n                pictureLayer.record { this@drawWithContent.drawContent() }\n                drawLayer(pictureLayer)\n            },\n            verticalArrangement = Arrangement.spacedBy(3.dp)\n        ) {\n        Box(\n            Modifier.weight(1f).fillMaxWidth().background(Color(0xFF070B18)).clipToBounds()\n        ) {',
          'Save picture: capture area start')
_zl_patch('app/src/main/java/io/mycompany/gradiometer/bluetooth/SurveyMap.kt',
          '                    if (warning != null) Text(warning, style = MaterialTheme.typography.bodySmall, maxLines = 2)\n                }\n            }\n        }\n',
          '                    if (warning != null) Text(warning, style = MaterialTheme.typography.bodySmall, maxLines = 2)\n                }\n            }\n        }\n        } // نهاية منطقة الصورة المحفوظة\n',
          'Save picture: capture area end')
_zl_patch('app/src/main/java/io/mycompany/gradiometer/bluetooth/SurveyMap.kt',
          'private fun MapButton(label: String, onClick: () -> Unit) {\n    OutlinedButton(\n        onClick = onClick,\n',
          'private fun MapButton(label: String, enabled: Boolean = true, onClick: () -> Unit) {\n    OutlinedButton(\n        onClick = onClick,\n        enabled = enabled,\n',
          'Save picture: button state')
_zl_patch('app/src/main/java/io/mycompany/gradiometer/bluetooth/GridScanScreen.kt',
          '            onDetails = { showSettings = true },\n',
          '            onDetails = { showSettings = true },\n            pictureTitle = if (fixedSource == null) {\n                if (io.mycompany.gradiometer.i18n.AppLanguage.english) "Gradiometer scan" else "مسح الجراديومتر"\n            } else {\n                if (io.mycompany.gradiometer.i18n.AppLanguage.english) "Magnetometer scan" else "مسح الماغنومتر"\n            },\n            pictureKind = if (fixedSource == null) "gradiometer" else "magnetometer",\n',
          'Save picture: page title')
print(">> SAVE PICTURE: button added to both data collection pages.")


# ==============================================================================
# زر «الهدف فقط»: إلغاء الألوان مع إبقاء لون الهدف (الفحص النهائي وصفحتا التجميع)
# ==============================================================================
_zl_patch('app/src/main/java/io/mycompany/gradiometer/bluetooth/SurveyMapMath.kt',
          '/** حدود الهدف (marching squares) عند المستوى 0.5 للمنطقة المتصلة بالذروة فقط، بإحداثيات العرض. */\ninternal fun targetOutline(a: FieldAnalysis, fp: TargetFootprint, o: MapOrientation): List<Segment> {\n    val pd = a.peakValue - a.ref\n',
          '/** حدود الهدف (marching squares) عند المستوى 0.5 للمنطقة المتصلة بالذروة فقط، بإحداثيات العرض. */\ninternal fun targetOutline(a: FieldAnalysis, fp: TargetFootprint, o: MapOrientation): List<Segment> {\n    val pd = a.peakValue - a.ref\n    return contour(o, 0.5f) { r, c ->\n        val l = (a.matrix[r][c] - a.ref) / pd\n        if (l >= 0.5f && (r * o.cols + c) !in fp.cells) 0f else l\n    }\n}\n\n/**\n * حدود «الهدف فقط»: كل منطقة يبلغ انحرافها (موجباً أو سالباً) النسبة [level] من انحراف الذروة،\n * فيظهر فصّا الهدف ثنائي القطب معاً.\n */\ninternal fun isolationOutline(a: FieldAnalysis, level: Float, o: MapOrientation): List<Segment> {\n    val pd = abs(a.peakValue - a.ref)\n    // كل إشارة تُرسم وحدها حتى لا يندمج الفص الموجب بالسالب\n    return listOf(1f, -1f).flatMap { sign -> contour(o, level) { r, c -> sign * (a.matrix[r][c] - a.ref) / pd } }\n}\n\n/** خط التساوي عند [level] لقيم الخلايا [value] (إحداثيات البيانات) بإحداثيات العرض. */\nprivate fun contour(o: MapOrientation, level: Float, value: (Int, Int) -> Float): List<Segment> {\n',
          'Target only: outline helpers')
_zl_patch('app/src/main/java/io/mycompany/gradiometer/bluetooth/SurveyMapMath.kt',
          '        val l = (a.matrix[r][c] - a.ref) / pd\n        g[vr + 1][vc + 1] = when {\n            !l.isFinite() -> 0f\n            l >= 0.5f && (r * o.cols + c) !in fp.cells -> 0f\n            else -> l\n        }\n',
          '        val l = value(r, c)\n        g[vr + 1][vc + 1] = if (l.isFinite()) l else 0f\n',
          'Target only: generic grid')
_zl_patch('app/src/main/java/io/mycompany/gradiometer/bluetooth/SurveyMapMath.kt',
          '            if ((va >= 0.5f) != (vb >= 0.5f)) {\n                val t = (0.5f - va) / (vb - va)',
          '            if ((va >= level) != (vb >= level)) {\n                val t = (level - va) / (vb - va)',
          'Target only: generic level')
_zl_patch('app/src/main/java/io/mycompany/gradiometer/bluetooth/SurveyMap.kt',
          'initTurns: Int = 0, initFlipH: Boolean = false, initFlipV: Boolean = false, initLabels: Int = 1\n',
          'initTurns: Int = 0, initFlipH: Boolean = false, initFlipV: Boolean = false, initLabels: Int = 1,\n    initTargetOnly: Boolean = false, initLevel: Int = 50\n',
          'Target only: state parameters')
_zl_patch('app/src/main/java/io/mycompany/gradiometer/bluetooth/SurveyMap.kt',
          '    var zoom by mutableStateOf(1f)\n',
          '    var targetOnly by mutableStateOf(initTargetOnly)\n    var level by mutableStateOf(initLevel)       // % من انحراف الذروة\n    var zoom by mutableStateOf(1f)\n',
          'Target only: state fields')
_zl_patch('app/src/main/java/io/mycompany/gradiometer/bluetooth/SurveyMap.kt',
          '            save = { listOf(it.turns, if (it.flipH) 1 else 0, if (it.flipV) 1 else 0, it.labels) },\n            restore = { SurveyMapState(it[0], it[1] == 1, it[2] == 1, it[3]) }\n',
          '            save = { listOf(it.turns, if (it.flipH) 1 else 0, if (it.flipV) 1 else 0, it.labels, if (it.targetOnly) 1 else 0, it.level) },\n            restore = { SurveyMapState(it[0], it[1] == 1, it[2] == 1, it[3], it[4] == 1, it[5]) }\n',
          'Target only: state saver')
_zl_patch('app/src/main/java/io/mycompany/gradiometer/bluetooth/SurveyMap.kt',
          'private fun smoothBitmap(m: List<FloatArray>, sc: ColorScale, smooth: Boolean): ImageBitmap {',
          'internal fun smoothBitmap(\n    m: List<FloatArray>, sc: ColorScale, smooth: Boolean,\n    ref: Float = 0f, minDeviation: Float = 0f   // > 0: يُلوَّن ما يبلغ هذا الانحراف فقط والباقي لون محايد\n): ImageBitmap {',
          'Target only: bitmap mask parameters')
_zl_patch('app/src/main/java/io/mycompany/gradiometer/bluetooth/SurveyMap.kt',
          '        px[y * w + x] = sc.color(v).toArgb()\n',
          '        px[y * w + x] = if (minDeviation > 0f && abs(v - ref) < minDeviation) NEUTRAL else sc.color(v).toArgb()\n',
          'Target only: bitmap mask')
_zl_patch('app/src/main/java/io/mycompany/gradiometer/bluetooth/SurveyMap.kt',
          '/** صورة ملونة منعّمة',
          'private val NEUTRAL = Color(0xFF1C2230).toArgb()\n\n/** صورة ملونة منعّمة',
          'Target only: neutral colour')
_zl_patch('app/src/main/java/io/mycompany/gradiometer/bluetooth/SurveyMap.kt',
          '    Column(modifier, verticalArrangement = Arrangement.spacedBy(3.dp)) {\n',
          '    // «الهدف فقط»: لا يعمل إلا مع وجود هدف واضح\n    val isolating = state.targetOnly && target != null && analysis != null\n    val cut = if (isolating) state.level / 100f * abs(analysis!!.peakValue - analysis.ref) else 0f\n\n    Column(modifier, verticalArrangement = Arrangement.spacedBy(3.dp)) {\n',
          'Target only: isolation values')
_zl_patch('app/src/main/java/io/mycompany/gradiometer/bluetooth/SurveyMap.kt',
          '            MapButton(tr("💾 حفظ الصورة", "💾 Save picture"), enabled = analysis != null, onClick = savePicture)\n',
          '            MapButton(if (state.targetOnly) tr("🌈 كل الألوان", "🌈 All colours") else tr("🎯 الهدف فقط", "🎯 Target only")) {\n                state.targetOnly = !state.targetOnly\n            }\n            if (state.targetOnly) {\n                MapButton(tr("شكل أضيق", "Narrower"), enabled = state.level < 90) { state.level = (state.level + 10).coerceAtMost(90) }\n                MapButton(tr("شكل أوسع", "Wider"), enabled = state.level > 20) { state.level = (state.level - 10).coerceAtLeast(20) }\n                MapButton("${state.level}%", enabled = false) {}\n            }\n            MapButton(tr("💾 حفظ الصورة", "💾 Save picture"), enabled = analysis != null, onClick = savePicture)\n',
          'Target only: collection buttons')
_zl_patch('app/src/main/java/io/mycompany/gradiometer/bluetooth/SurveyMap.kt',
          'drawScene3D(analysis, scale, cfg, View3DMode.Surface, 0f, state.yaw, state.pitch, state.zoom3d)',
          'drawScene3D(analysis, scale, cfg, View3DMode.Surface, if (isolating) state.level / 100f else 0f, state.yaw, state.pitch, state.zoom3d)',
          'Target only: collection 3D')
_zl_patch('app/src/main/java/io/mycompany/gradiometer/bluetooth/SurveyMap.kt',
          '                val bitmap = remember(view, scale, smooth) {\n                    if (view != null && scale != null) smoothBitmap(view, scale, smooth) else null\n                }\n                val outline = remember(analysis, target, o) {\n                    if (analysis != null && target != null) targetOutline(analysis, target, o) else emptyList()\n                }\n',
          '                val bitmap = remember(view, scale, smooth, cut) {\n                    if (view != null && scale != null) smoothBitmap(view, scale, smooth, analysis?.ref ?: 0f, cut) else null\n                }\n                val outline = remember(analysis, target, o, isolating, state.level) {\n                    when {\n                        analysis == null || target == null -> emptyList()\n                        isolating -> isolationOutline(analysis, state.level / 100f, o)\n                        else -> targetOutline(analysis, target, o)\n                    }\n                }\n',
          'Target only: collection bitmap and outline')
_zl_patch('app/src/main/java/io/mycompany/gradiometer/bluetooth/SurveyMap.kt',
          'val line = Color.White.copy(alpha = 0.75f)',
          'val line = Color.White.copy(alpha = if (isolating) 0.25f else 0.75f)',
          'Target only: faint grid')
_zl_patch('app/src/main/java/io/mycompany/gradiometer/bluetooth/SurveyMap.kt',
          '                                if (state.labels != 1 && !isPeak) continue\n',
          '                                if (state.labels != 1 && !isPeak) continue\n                                if (isolating && !isPeak && abs(v - (analysis?.ref ?: 0f)) < cut) continue\n',
          'Target only: numbers on target only')
_zl_patch('app/src/main/java/io/mycompany/gradiometer/bluetooth/Interactive3D.kt',
          'val flat = thr > 0f && z00 == 0f && z01 == 0f && z11 == 0f && z10 == 0f',
          'val flat = thr > 0f && abs((v00 + v01 + v11 + v10) / 4f - a.ref) < thr * maxAbs',
          'Target only: 3D neutral outside target')
_zl_patch('app/src/main/java/io/mycompany/gradiometer/bluetooth/FinalInspectionScreen.kt',
          '    var density by rememberSaveable { mutableIntStateOf(1) }\n    val d = densityOf(density)\n',
          '    var density by rememberSaveable { mutableIntStateOf(1) }\n    val d = densityOf(density)\n    var targetOnly by rememberSaveable { mutableStateOf(false) }\n    var targetLevel by rememberSaveable { mutableIntStateOf(50) }   // % من انحراف الذروة\n',
          'Target only: final state')
_zl_patch('app/src/main/java/io/mycompany/gradiometer/bluetooth/FinalInspectionScreen.kt',
          '    val bitmap = remember(displayAnalysis, colorScale, view3d) {\n        if (displayAnalysis != null && colorScale != null && !view3d) buildHeatBitmap(displayAnalysis, colorScale) else null\n    }\n',
          '    val weakSignal = remember(analysis) { analysis == null || isWeakSignal(analysis) }\n    val isolating = targetOnly && !weakSignal\n    // عزل المجسّم: الأكبر من زر «الهدف فقط» ومنزلق العزل في الإعدادات\n    val iso3d = max(isolate / 100f, if (isolating) targetLevel / 100f else 0f)\n    val bitmap = remember(displayAnalysis, colorScale, view3d, isolating, targetLevel) {\n        if (displayAnalysis == null || colorScale == null || view3d) null\n        else if (isolating) {\n            val cut = targetLevel / 100f * abs(displayAnalysis.peakValue - displayAnalysis.ref)\n            smoothBitmap(displayAnalysis.matrix, colorScale, true, displayAnalysis.ref, cut)\n        } else buildHeatBitmap(displayAnalysis, colorScale)\n    }\n',
          'Target only: final bitmap')
_zl_patch('app/src/main/java/io/mycompany/gradiometer/bluetooth/FinalInspectionScreen.kt',
          '            FilterChip(selected = view3d, onClick = { view3d = true }, label = { Text("مجسّم 3D", fontSize = d.font, maxLines = 1) })\n',
          '            FilterChip(selected = view3d, onClick = { view3d = true }, label = { Text("مجسّم 3D", fontSize = d.font, maxLines = 1) })\n            FilterChip(\n                selected = targetOnly,\n                onClick = { targetOnly = !targetOnly },\n                label = { Text(if (AppLanguage.english) "🎯 Target only" else "🎯 الهدف فقط", fontSize = d.font, maxLines = 1) }\n            )\n            if (targetOnly) {\n                FilterChip(\n                    selected = false, enabled = targetLevel < 90,\n                    onClick = { targetLevel = (targetLevel + 10).coerceAtMost(90) },\n                    label = { Text(if (AppLanguage.english) "Narrower" else "شكل أضيق", fontSize = d.font, maxLines = 1) }\n                )\n                FilterChip(\n                    selected = false, enabled = targetLevel > 20,\n                    onClick = { targetLevel = (targetLevel - 10).coerceAtLeast(20) },\n                    label = { Text(if (AppLanguage.english) "Wider ($targetLevel%)" else "شكل أوسع ($targetLevel%)", fontSize = d.font, maxLines = 1) }\n                )\n            }\n',
          'Target only: final buttons')
_zl_patch('app/src/main/java/io/mycompany/gradiometer/bluetooth/FinalInspectionScreen.kt',
          '.pointerInput(analysis, rows, cols, cfg, mode3d, isolate) {',
          '.pointerInput(analysis, rows, cols, cfg, mode3d, iso3d) {',
          'Target only: final 3D tap key')
_zl_patch('app/src/main/java/io/mycompany/gradiometer/bluetooth/FinalInspectionScreen.kt',
          'val pr = fiProj3D(analysis, cfg, mode3d, isolate / 100f,',
          'val pr = fiProj3D(analysis, cfg, mode3d, iso3d,',
          'Target only: final 3D tap')
_zl_patch('app/src/main/java/io/mycompany/gradiometer/bluetooth/FinalInspectionScreen.kt',
          'drawScene3D(analysis, colorScale, cfg, mode3d, isolate / 100f,',
          'drawScene3D(analysis, colorScale, cfg, mode3d, iso3d,',
          'Target only: final 3D draw')
_zl_patch('app/src/main/java/io/mycompany/gradiometer/bluetooth/FinalInspectionScreen.kt',
          'val pt = fiProj3D(analysis, cfg, mode3d, isolate / 100f,',
          'val pt = fiProj3D(analysis, cfg, mode3d, iso3d,',
          'Target only: final 3D marker')
_zl_patch('app/src/main/java/io/mycompany/gradiometer/bluetooth/FinalInspectionScreen.kt',
          '                                displayAnalysis, colorScale, bitmap, rows, cols, GridScanUiState(),\n',
          '                                if (isolating) null else displayAnalysis,   // بلا علامات فوق شكل الهدف\n                                colorScale, bitmap, rows, cols, GridScanUiState(),\n',
          'Target only: final hide markers')
_zl_patch('app/src/main/java/io/mycompany/gradiometer/bluetooth/FinalInspectionScreen.kt',
          '        if (colorScale != null) ColorBar(colorScale)\n',
          '        if (targetOnly && weakSignal && analysis != null) {\n            Text(\n                if (AppLanguage.english) "⚠ No clear target to isolate: weak signal or too little data"\n                else "⚠ لا يوجد هدف واضح لعزله: الإشارة ضعيفة أو البيانات قليلة",\n                style = MaterialTheme.typography.bodySmall,\n                color = MaterialTheme.colorScheme.error\n            )\n        }\n\n        if (colorScale != null) ColorBar(colorScale)\n',
          'Target only: final weak note')
print(">> TARGET ONLY: buttons added to final inspection and both data collection pages.")


# ============================================================
# رفع صور المجتمع: Supabase أولاً، وعند الفشل Firebase Storage
# ============================================================
# رابط خادمك على Render (دون / في الآخر). اتركه فارغاً ليُستعمل Firebase فقط.
# مفاتيح Supabase تبقى في Render فقط ولا تدخل التطبيق.
UPLOAD_SERVER_URL = "https://voiceassistantfinal-1.onrender.com"     # خادم Render (بدون / في الآخر)


def _sb_replace(path, old, new):
    if FILES[path].count(old) != 1:
        raise SystemExit("Supabase patch: anchor not found once in " + path + ": " + old[:60])
    FILES[path] = FILES[path].replace(old, new)


_SB_DIR = "app/src/main/java/io/mycompany/gradiometer/community/"
_SB_REPO = _SB_DIR + "FirestoreCommunityRepository.kt"

FILES[_SB_DIR + "SupabaseStorage.kt"] = r'''package io.mycompany.gradiometer.community

import java.io.IOException
import java.net.HttpURLConnection
import java.net.URL
import org.json.JSONObject

/** رفع إلى Supabase عبر خادمنا، دون تسجيل دخول ودون مفاتيح في التطبيق. تُستدعى من خيط IO. */
internal object SupabaseStorage {
    private const val SERVER = "__SERVER__"

    val isConfigured: Boolean get() = SERVER.startsWith("https://")

    fun owns(url: String): Boolean = url.contains("/storage/v1/object/public/") && url.contains("/posts/")

    private fun post(route: String, type: String, body: ByteArray): String {
        val conn = URL(SERVER.trimEnd('/') + route).openConnection() as HttpURLConnection
        try {
            conn.requestMethod = "POST"
            conn.connectTimeout = 15_000
            conn.readTimeout = 60_000 // الخادم المجاني قد يتأخر عند الاستيقاظ
            conn.doOutput = true
            conn.setRequestProperty("Content-Type", type)
            conn.setFixedLengthStreamingMode(body.size)
            conn.outputStream.use { it.write(body) }
            val code = conn.responseCode
            if (code !in 200..299) throw IOException("Server upload failed: HTTP $code")
            return conn.inputStream.bufferedReader().use { it.readText() }
        } finally {
            conn.disconnect()
        }
    }

    /** يرجع الرابط العام للصورة، أو يرمي استثناءً عند الفشل. */
    fun uploadJpeg(bytes: ByteArray): String =
        JSONObject(post("/api/community/image", "image/jpeg", bytes)).getString("url")

    fun delete(url: String) {
        val path = "posts/" + url.substringAfterLast("/posts/")
        post("/api/community/image/delete", "application/json", JSONObject().put("path", path).toString().toByteArray())
    }
}
'''.replace("__SERVER__", UPLOAD_SERVER_URL)

_sb_replace(_SB_REPO, '''        val ref = storage.reference.child("circuit_images/$me/$postId.jpg")
''', '''        // 1) Supabase أولاً
        if (SupabaseStorage.isConfigured) {
            try {
                return withContext(Dispatchers.IO) { SupabaseStorage.uploadJpeg(bytes) }
            } catch (e: Exception) {
                if (e is kotlinx.coroutines.CancellationException) throw e
                Log.w(TAG, "Supabase upload failed, falling back to Firebase", e)
            }
        }

        // 2) Firebase Storage احتياطياً
        val ref = storage.reference.child("circuit_images/$me/$postId.jpg")
''')

# حذف صورة Supabase يتم عبر الخادم (بعد حذف المنشور)
_sb_replace(_SB_REPO, '''        if (url != null && url.startsWith("http")) {
''', '''        if (url != null && SupabaseStorage.owns(url)) {
            try {
                withContext(Dispatchers.IO) { SupabaseStorage.delete(url) }
            } catch (e: Exception) {
                Log.w(TAG, "image delete", e) // الخادم ينظف الصور اليتيمة لاحقاً
            }
        } else if (url != null && url.startsWith("http")) {
''')

print(">> SUPABASE: images upload to Supabase first, Firebase Storage as fallback.")


# ============================================================
# صفحة الخريطة + GPS (المرحلة الأولى)
# ============================================================
_MAP_MAIN = "app/src/main/java/io/mycompany/gradiometer/MainActivity.kt"


def _map_replace(path, old, new):
    if FILES[path].count(old) != 1:
        raise SystemExit("Map patch: anchor not found once in " + path + ": " + old[:60])
    FILES[path] = FILES[path].replace(old, new)


FILES["app/src/main/java/io/mycompany/gradiometer/map/MapScreen.kt"] = r'''package io.mycompany.gradiometer.map

import android.Manifest
import android.annotation.SuppressLint
import android.app.Application
import android.content.Context
import android.content.pm.PackageManager
import android.location.Location
import android.location.LocationListener
import android.location.LocationManager
import android.os.Bundle
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.layout.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalView
import androidx.compose.ui.unit.dp
import androidx.compose.ui.viewinterop.AndroidView
import androidx.core.content.ContextCompat
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewmodel.compose.viewModel
import io.mycompany.gradiometer.i18n.AppLanguage
import org.json.JSONArray
import org.json.JSONObject
import org.maplibre.android.MapLibre
import org.maplibre.android.annotations.MarkerOptions
import org.maplibre.android.annotations.PolylineOptions
import org.maplibre.android.camera.CameraUpdateFactory
import org.maplibre.android.geometry.LatLng
import org.maplibre.android.maps.MapLibreMap
import org.maplibre.android.maps.MapView
import org.maplibre.android.maps.Style

private fun t(ar: String, en: String) = if (AppLanguage.english) en else ar

data class Waypoint(val kind: String, val lat: Double, val lon: Double, val time: Long)

private val KINDS = listOf("land" to ("مورد أرضي" to "Land"), "fish" to ("موقع صيد" to "Fishing"), "nav" to ("نقطة ملاحة" to "Nav"))
private fun kindName(k: String) = KINDS.firstOrNull { it.first == k }?.second?.let { t(it.first, it.second) } ?: k

class MapViewModel(app: Application) : AndroidViewModel(app) {
    private val prefs = app.getSharedPreferences("map_data", Context.MODE_PRIVATE)
    private val manager = app.getSystemService(Context.LOCATION_SERVICE) as LocationManager
    var location by mutableStateOf<Location?>(null); private set
    var recording by mutableStateOf(false); private set
    var points by mutableStateOf(loadPoints()); private set
    var track by mutableStateOf(loadTrack()); private set
    var target by mutableStateOf<Waypoint?>(null)
    private var listening = false

    private val listener = object : LocationListener {
        override fun onLocationChanged(l: Location) {
            location = l
            // نتجاهل القراءات الضعيفة والحركة الأقل من 5 أمتار
            if (!recording || l.accuracy > 30f) return
            val last = track.lastOrNull()
            if (last == null || distance(last.first, last.second, l.latitude, l.longitude) >= 5f) {
                track = track + (l.latitude to l.longitude)
                if (track.size % 20 == 0) saveTrack()
            }
        }
        override fun onProviderEnabled(provider: String) {}
        override fun onProviderDisabled(provider: String) {}
        @Deprecated("Deprecated in Java")
        override fun onStatusChanged(provider: String?, status: Int, extras: Bundle?) {}
    }

    @SuppressLint("MissingPermission")
    fun start() {
        if (listening) return
        for (p in listOf(LocationManager.GPS_PROVIDER, LocationManager.NETWORK_PROVIDER)) {
            // GPS يحتاج الإذن الدقيق؛ مع التقريبي فقط نكتفي بالشبكة
            runCatching {
                if (manager.allProviders.contains(p)) {
                    manager.requestLocationUpdates(p, 2000L, 0f, listener)
                    listening = true
                }
            }
        }
    }

    fun toggleRecording() {
        if (recording) saveTrack() else track = emptyList()
        recording = !recording
    }

    fun add(kind: String, lat: Double, lon: Double) {
        points = points + Waypoint(kind, lat, lon, System.currentTimeMillis()); savePoints()
    }

    fun remove(w: Waypoint) {
        points = points - w; if (target == w) target = null; savePoints()
    }

    private fun savePoints() {
        val a = JSONArray()
        points.forEach { a.put(JSONObject().put("k", it.kind).put("a", it.lat).put("o", it.lon).put("t", it.time)) }
        prefs.edit().putString("points", a.toString()).apply()
    }

    private fun saveTrack() {
        val a = JSONArray()
        track.forEach { a.put(JSONArray().put(it.first).put(it.second)) }
        prefs.edit().putString("track", a.toString()).apply()
    }

    private fun loadPoints(): List<Waypoint> = runCatching {
        val a = JSONArray(prefs.getString("points", "[]"))
        List(a.length()) { a.getJSONObject(it).let { o -> Waypoint(o.getString("k"), o.getDouble("a"), o.getDouble("o"), o.getLong("t")) } }
    }.getOrDefault(emptyList())

    private fun loadTrack(): List<Pair<Double, Double>> = runCatching {
        val a = JSONArray(prefs.getString("track", "[]"))
        List(a.length()) { a.getJSONArray(it).let { p -> p.getDouble(0) to p.getDouble(1) } }
    }.getOrDefault(emptyList())

    override fun onCleared() {
        if (recording) saveTrack()
        manager.removeUpdates(listener)
    }
}

private fun distance(aLat: Double, aLon: Double, bLat: Double, bLon: Double): Float =
    FloatArray(1).also { Location.distanceBetween(aLat, aLon, bLat, bLon, it) }[0]

private fun raster(url: String, credit: String) =
    """{"type":"raster","tiles":["$url"],"tileSize":256,"maxzoom":18,"attribution":"$credit"}"""

private val STYLE = """{"version":8,"sources":{
"osm":${raster("https://tile.openstreetmap.org/{z}/{x}/{y}.png", "© OpenStreetMap contributors")},
"sea":${raster("https://tiles.openseamap.org/seamark/{z}/{x}/{y}.png", "© OpenSeaMap")}},
"layers":[{"id":"osm","type":"raster","source":"osm"},{"id":"sea","type":"raster","source":"sea"}]}"""

@Composable
fun MapScreen(modifier: Modifier = Modifier, vm: MapViewModel = viewModel()) {
    val ctx = LocalContext.current
    val permissions = arrayOf(Manifest.permission.ACCESS_FINE_LOCATION, Manifest.permission.ACCESS_COARSE_LOCATION)
    val ask = rememberLauncherForActivityResult(ActivityResultContracts.RequestMultiplePermissions()) { r ->
        if (r.values.any { it }) vm.start()
    }
    LaunchedEffect(Unit) {
        if (permissions.any { ContextCompat.checkSelfPermission(ctx, it) == PackageManager.PERMISSION_GRANTED }) vm.start()
        else ask.launch(permissions)
    }
    // تبقى الشاشة مضاءة أثناء تسجيل المسار
    val view = LocalView.current
    DisposableEffect(vm.recording) {
        view.keepScreenOn = vm.recording
        onDispose { view.keepScreenOn = false }
    }

    var map by remember { mutableStateOf<MapLibreMap?>(null) }
    var pressed by remember { mutableStateOf<LatLng?>(null) }
    var listOpen by remember { mutableStateOf(false) }
    var centered by remember { mutableStateOf(false) }
    val mapView = remember {
        MapLibre.getInstance(ctx)
        MapView(ctx).apply {
            onCreate(null)
            getMapAsync { m ->
                m.setStyle(Style.Builder().fromJson(STYLE))
                m.addOnMapLongClickListener { pressed = it; true }
                map = m
            }
        }
    }
    DisposableEffect(mapView) {
        mapView.onStart(); mapView.onResume()
        onDispose { mapView.onPause(); mapView.onStop(); mapView.onDestroy() }
    }

    val here = vm.location
    LaunchedEffect(map, here, vm.points, vm.track, vm.target) {
        val m = map ?: return@LaunchedEffect
        m.clear()
        vm.points.forEach { m.addMarker(MarkerOptions().position(LatLng(it.lat, it.lon)).title(kindName(it.kind))) }
        if (vm.track.size > 1) m.addPolyline(PolylineOptions().addAll(vm.track.map { LatLng(it.first, it.second) }).color(android.graphics.Color.RED).width(4f))
        if (here != null) {
            val me = LatLng(here.latitude, here.longitude)
            m.addMarker(MarkerOptions().position(me).title(t("موقعي", "Me")))
            vm.target?.let { m.addPolyline(PolylineOptions().add(me, LatLng(it.lat, it.lon)).color(android.graphics.Color.BLUE).width(3f)) }
            if (!centered) { m.moveCamera(CameraUpdateFactory.newLatLngZoom(me, 14.0)); centered = true }
        }
    }

    Column(modifier.fillMaxSize()) {
        Column(Modifier.padding(horizontal = 12.dp, vertical = 4.dp)) {
            Text(
                if (here == null) t("بانتظار GPS…", "Waiting for GPS…")
                else "%.5f, %.5f  ±%.0f m\n%.1f kn  •  %.0f°".format(here.latitude, here.longitude, here.accuracy, here.speed * 1.94384f, here.bearing)
            )
            val goal = vm.target
            if (goal != null && here != null) {
                val r = FloatArray(2)
                Location.distanceBetween(here.latitude, here.longitude, goal.lat, goal.lon, r)
                Text(t("الهدف: ", "Target: ") + "%.2f NM (%.0f m)  •  %.0f°".format(r[0] / 1852f, r[0], (r[1] + 360f) % 360f))
            }
        }
        AndroidView(factory = { mapView }, modifier = Modifier.weight(1f).fillMaxWidth())
        Text("© OpenStreetMap contributors, OpenSeaMap", style = MaterialTheme.typography.labelSmall)
        Row(Modifier.fillMaxWidth().padding(8.dp), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            Button(onClick = { here?.let { pressed = LatLng(it.latitude, it.longitude) } }, enabled = here != null) { Text(t("حفظ موقعي", "Save here")) }
            Button(onClick = { vm.toggleRecording() }) { Text(if (vm.recording) t("إيقاف", "Stop") else t("تسجيل مسار", "Record")) }
            OutlinedButton(onClick = { listOpen = true }) { Text(t("النقاط", "Points")) }
        }
    }

    pressed?.let { p ->
        AlertDialog(
            onDismissRequest = { pressed = null },
            title = { Text(t("حفظ النقطة كـ", "Save point as")) },
            text = {
                Column { KINDS.forEach { (k, _) -> TextButton(onClick = { vm.add(k, p.latitude, p.longitude); pressed = null }) { Text(kindName(k)) } } }
            },
            confirmButton = { TextButton(onClick = { pressed = null }) { Text(t("إلغاء", "Cancel")) } }
        )
    }

    if (listOpen) AlertDialog(
        onDismissRequest = { listOpen = false },
        title = { Text(t("النقاط المحفوظة", "Saved points")) },
        text = {
            androidx.compose.foundation.lazy.LazyColumn {
                items(vm.points.size) { i ->
                    val w = vm.points[i]
                    Column {
                        Text("${kindName(w.kind)}  %.4f, %.4f".format(w.lat, w.lon))
                        Row {
                            TextButton(onClick = {
                                vm.target = w; listOpen = false
                                map?.animateCamera(CameraUpdateFactory.newLatLng(LatLng(w.lat, w.lon)))
                            }) { Text(t("اذهب إليها", "Go to")) }
                            TextButton(onClick = { vm.remove(w) }) { Text(t("حذف", "Delete")) }
                        }
                    }
                }
            }
        },
        confirmButton = { TextButton(onClick = { listOpen = false }) { Text(t("إغلاق", "Close")) } }
    )
}
'''

_map_replace("app/build.gradle.kts", '    testImplementation("junit:junit:4.13.2")',
             '    implementation("org.maplibre.gl:android-sdk:11.8.0")\n    testImplementation("junit:junit:4.13.2")')
_map_replace("app/src/main/AndroidManifest.xml",
             '<uses-permission android:name="android.permission.ACCESS_FINE_LOCATION" android:maxSdkVersion="30" />',
             '<uses-permission android:name="android.permission.ACCESS_FINE_LOCATION" />\n    <uses-permission android:name="android.permission.ACCESS_COARSE_LOCATION" />')
_map_replace(_MAP_MAIN, '    "اللغة\\nعربي ⇄ English"\n)', '    "اللغة\\nعربي ⇄ English",\n    "الخريطة\\nMap • GPS"\n)')
_map_replace(_MAP_MAIN, "                            6 -> LanguageScreen(",
             "                            7 -> io.mycompany.gradiometer.map.MapScreen(modifier = Modifier.weight(1f))\n                            6 -> LanguageScreen(")

print(">> MAP: new map page with GPS, saved points and track recording.")


# ============================================================
# الخريطة (المرحلة الثانية): ربط قراءات الجراديومتر بموقعها
# ============================================================
_MS = "app/src/main/java/io/mycompany/gradiometer/map/MapScreen.kt"

_map_replace(_MS, 'import org.maplibre.android.maps.Style\n', '''import org.maplibre.android.maps.Style
import org.maplibre.android.style.expressions.Expression
import org.maplibre.android.style.layers.CircleLayer
import org.maplibre.android.style.layers.HeatmapLayer
import org.maplibre.android.style.layers.PropertyFactory
import org.maplibre.android.style.sources.GeoJsonSource
import io.mycompany.gradiometer.bluetooth.GradiometerReading
''')

_map_replace(_MS, '    var target by mutableStateOf<Waypoint?>(null)\n', '''    var target by mutableStateOf<Waypoint?>(null)

    // المسح المغناطيسي: كل عنصر [خط العرض، خط الطول، القيمة]
    var surveying by mutableStateOf(false); private set
    var samples by mutableStateOf(loadSamples()); private set
    private var lastTime = 0L

    fun toggleSurvey() {
        if (surveying) saveSamples()
        surveying = !surveying
    }

    fun clearSurvey() { samples = emptyList(); saveSamples() }

    fun onReading(r: GradiometerReading) {
        val l = location ?: return
        if (!surveying || r.timestampMs == lastTime || r.values.isEmpty()) return
        // موقع حديث ودقيق فقط، ونقطة كل متر على الأقل
        val ageMs = (android.os.SystemClock.elapsedRealtimeNanos() - l.elapsedRealtimeNanos) / 1_000_000
        if (ageMs > 5_000 || l.accuracy > 15f || samples.size >= 3000) return
        val last = samples.lastOrNull()
        if (last != null && distance(last[0], last[1], l.latitude, l.longitude) < 1f) return
        val v = if (r.values.size >= 2) r.values[0] - r.values[1] else r.values[0]
        if (!v.isFinite()) return
        lastTime = r.timestampMs
        samples = samples + doubleArrayOf(l.latitude, l.longitude, v)
        if (samples.size % 10 == 0) saveSamples()
    }

    private fun saveSamples() {
        val a = JSONArray()
        samples.forEach { a.put(JSONArray().put(it[0]).put(it[1]).put(it[2])) }
        prefs.edit().putString("survey", a.toString()).apply()
    }

    private fun loadSamples(): List<DoubleArray> = runCatching {
        val a = JSONArray(prefs.getString("survey", "[]"))
        List(a.length()) { a.getJSONArray(it).let { p -> doubleArrayOf(p.getDouble(0), p.getDouble(1), p.getDouble(2)) } }
    }.getOrDefault(emptyList())
''')

_map_replace(_MS, '        if (recording) saveTrack()\n        manager', '        if (recording) saveTrack()\n        if (surveying) saveSamples()\n        manager')

# ألوان نسبية حول الوسيط: أزرق أقل، أخضر قريب، أحمر أعلى
_map_replace(_MS, '@Composable\nfun MapScreen(modifier: Modifier = Modifier, vm: MapViewModel = viewModel()) {', '''private fun surveyGeoJson(samples: List<DoubleArray>): String {
    val sorted = samples.map { it[2] }.sorted()
    val median = if (sorted.isEmpty()) 0.0 else sorted[sorted.size / 2]
    val span = sorted.maxOfOrNull { kotlin.math.abs(it - median) }?.takeIf { it > 0 } ?: 1.0
    val features = JSONArray()
    samples.forEach {
        val d = (it[2] - median) / span
        val color = if (d > 0.33) "#e53935" else if (d < -0.33) "#1e88e5" else "#43a047"
        features.put(JSONObject().put("type", "Feature")
            .put("geometry", JSONObject().put("type", "Point").put("coordinates", JSONArray().put(it[1]).put(it[0])))
            .put("properties", JSONObject().put("c", color)))
    }
    return JSONObject().put("type", "FeatureCollection").put("features", features).toString()
}

@Composable
fun MapScreen(modifier: Modifier = Modifier, reading: GradiometerReading? = null, vm: MapViewModel = viewModel()) {
    LaunchedEffect(reading) { reading?.let { vm.onReading(it) } }
    var surveySource by remember { mutableStateOf<GeoJsonSource?>(null) }
    LaunchedEffect(surveySource, vm.samples) { surveySource?.setGeoJson(surveyGeoJson(vm.samples)) }''')

_map_replace(_MS, 'm.setStyle(Style.Builder().fromJson(STYLE))\n', '''m.setStyle(Style.Builder().fromJson(STYLE)) { style ->
                    val source = GeoJsonSource("survey")
                    style.addSource(source)
                    style.addLayer(CircleLayer("survey-dots", "survey").withProperties(
                        PropertyFactory.circleColor(Expression.toColor(Expression.get("c"))),
                        PropertyFactory.circleRadius(6f)
                    ))
                    surveySource = source
                }
''')

_map_replace(_MS, '    DisposableEffect(vm.recording) {\n        view.keepScreenOn = vm.recording\n',
             '    DisposableEffect(vm.recording, vm.surveying) {\n        view.keepScreenOn = vm.recording || vm.surveying\n')

_map_replace(_MS, '        AndroidView(factory', '''        Row(Modifier.fillMaxWidth().padding(horizontal = 8.dp), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            Button(onClick = { vm.toggleSurvey() }) {
                Text(if (vm.surveying) t("إيقاف المسح", "Stop survey") else t("مسح مغناطيسي", "Magnetic survey"))
            }
            Text("${vm.samples.size} " + t("نقطة", "pts") + if (vm.surveying && reading == null) t(" • اتصل بالجهاز", " • connect device") else "")
            if (!vm.surveying && vm.samples.isNotEmpty()) TextButton(onClick = { vm.clearSurvey() }) { Text(t("مسح البيانات", "Clear")) }
        }
        AndroidView(factory''')

_map_replace(_MAP_MAIN, 'map.MapScreen(modifier = Modifier.weight(1f))',
             'map.MapScreen(modifier = Modifier.weight(1f), reading = ui.recent.lastOrNull())')

print(">> MAP: gradiometer readings are now placed on the map.")


# ============================================================
# الخريطة (المرحلة الثالثة): طبقة مواقع المعادن المعروفة (USGS MRDS)
# ============================================================
_map_replace(_MS, 'import org.maplibre.android.style.layers.CircleLayer\n', '''import org.maplibre.android.style.layers.CircleLayer
import org.maplibre.android.style.layers.Property
import org.maplibre.android.style.layers.RasterLayer
import org.maplibre.android.style.sources.RasterSource
import org.maplibre.android.style.sources.TileSet
''')

_map_replace(_MS, '    LaunchedEffect(surveySource, vm.samples)', '''    var mineralsLayer by remember { mutableStateOf<RasterLayer?>(null) }
    var showMinerals by remember { mutableStateOf(false) }
    LaunchedEffect(mineralsLayer, showMinerals) {
        mineralsLayer?.setProperties(PropertyFactory.visibility(if (showMinerals) Property.VISIBLE else Property.NONE))
    }
    LaunchedEffect(surveySource, vm.samples)''')

# تضاف قبل طبقة المسح حتى تبقى نقاط المسح فوقها
_map_replace(_MS, '                    val source = GeoJsonSource("survey")\n', '''                    val tiles = TileSet("2.2.0",
                        "https://mrdata.usgs.gov/services/mrds?SERVICE=WMS&VERSION=1.1.1&REQUEST=GetMap" +
                            "&LAYERS=mrds&STYLES=&SRS=EPSG:3857&BBOX={bbox-epsg-3857}" +
                            "&WIDTH=256&HEIGHT=256&FORMAT=image/png&TRANSPARENT=TRUE")
                    tiles.setMinZoom(6f)
                    style.addSource(RasterSource("minerals", tiles, 256))
                    val minerals = RasterLayer("minerals", "minerals")
                    minerals.setProperties(PropertyFactory.visibility(Property.NONE))
                    style.addLayer(minerals)
                    mineralsLayer = minerals
                    val source = GeoJsonSource("survey")
''')

_map_replace(_MS, '        AndroidView(factory', '''        Row(Modifier.padding(horizontal = 8.dp), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            FilterChip(selected = showMinerals, onClick = { showMinerals = !showMinerals },
                label = { Text(t("معادن معروفة", "Known minerals")) })
            if (showMinerals) Text(t("USGS MRDS — بيانات قديمة، قرّب الخريطة", "USGS MRDS — old data, zoom in"),
                style = MaterialTheme.typography.labelSmall)
        }
        AndroidView(factory''')

print(">> MAP: known minerals layer (USGS MRDS) added.")


# ============================================================
# الخريطة: نقل القراءات تلقائياً ما دام GPS الهاتف مفتوحاً
# ============================================================
_map_replace(_MS, '    var surveying by mutableStateOf(false); private set\n',
             '''    var surveying by mutableStateOf(prefs.getBoolean("auto_survey", true)); private set
    var gpsOn by mutableStateOf(gpsEnabled()); private set
    private fun gpsEnabled() = runCatching { manager.isProviderEnabled(LocationManager.GPS_PROVIDER) }.getOrDefault(false)
''')
_map_replace(_MS, '        surveying = !surveying\n',
             '        surveying = !surveying\n        prefs.edit().putBoolean("auto_survey", surveying).apply()\n')

_map_replace(_MS, '        override fun onProviderEnabled(provider: String) {}\n        override fun onProviderDisabled(provider: String) {}\n', '''        override fun onProviderEnabled(provider: String) {
            if (provider == LocationManager.GPS_PROVIDER) gpsOn = true
        }
        override fun onProviderDisabled(provider: String) {
            if (provider == LocationManager.GPS_PROVIDER) {
                gpsOn = false; location = null
                saveSamples(); if (recording) saveTrack()
            }
        }
''')
_map_replace(_MS, '    fun start() {\n', '    fun start() {\n        gpsOn = gpsEnabled()\n')

# لا نقل ولا تسجيل مسار إلا بموقع من GPS نفسه
_map_replace(_MS, 'if (!recording || l.accuracy > 30f) return',
             'if (!recording || l.provider != LocationManager.GPS_PROVIDER || l.accuracy > 30f) return')
_map_replace(_MS, 'if (!surveying || r.timestampMs == lastTime || r.values.isEmpty()) return',
             'if (!surveying || !gpsEnabled() || l.provider != LocationManager.GPS_PROVIDER || r.timestampMs == lastTime || r.values.isEmpty()) return')

# الاستقبال صار في MainActivity حتى يعمل من أي تبويب
_map_replace(_MS, '    LaunchedEffect(reading) { reading?.let { vm.onReading(it) } }\n', '')
_map_replace(_MS, 'view.keepScreenOn = vm.recording || vm.surveying\n',
             'view.keepScreenOn = vm.recording || (vm.surveying && vm.gpsOn && reading != null)\n')
_map_replace(_MS, 't("إيقاف المسح", "Stop survey") else t("مسح مغناطيسي", "Magnetic survey")',
             't("إيقاف النقل", "Stop transfer") else t("تشغيل النقل", "Start transfer")')

_map_replace(_MS, '        Row(Modifier.fillMaxWidth().padding(horizontal = 8.dp), horizontalArrangement', '''        if (!vm.gpsOn) {
            TextButton(onClick = {
                ctx.startActivity(android.content.Intent(android.provider.Settings.ACTION_LOCATION_SOURCE_SETTINGS))
            }) { Text(t("GPS مغلق: اضغط لفتحه حتى تُنقل القراءات", "GPS is off: tap to turn it on"), color = MaterialTheme.colorScheme.error) }
        }
        Row(Modifier.fillMaxWidth().padding(horizontal = 8.dp), horizontalArrangement''')

_map_replace(_MAP_MAIN, 'val ui by btVm.ui.collectAsStateWithLifecycle()\n', '''val ui by btVm.ui.collectAsStateWithLifecycle()
                    // نقل القراءات إلى الخريطة من أي تبويب ما دام GPS مفتوحاً
                    val mapVm: io.mycompany.gradiometer.map.MapViewModel = androidx.lifecycle.viewmodel.compose.viewModel()
                    val mapContext = androidx.compose.ui.platform.LocalContext.current
                    val mapReading = ui.recent.lastOrNull()
                    androidx.compose.runtime.LaunchedEffect(mapReading) {
                        if (mapReading != null && androidx.core.content.ContextCompat.checkSelfPermission(
                                mapContext, android.Manifest.permission.ACCESS_FINE_LOCATION
                            ) == android.content.pm.PackageManager.PERMISSION_GRANTED
                        ) {
                            mapVm.start()
                            mapVm.onReading(mapReading)
                        }
                    }
''')

print(">> MAP: readings are transferred automatically while phone GPS is on.")


# ============================================================
# الخريطة: مسارات السفن ومناطق نشاط الصيد (EMODnet، رخصة CC BY 4.0)
# ============================================================
_map_replace(_MS, 'import androidx.compose.foundation.layout.*\n', '''import androidx.compose.foundation.layout.*
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.rememberScrollState
''')

_map_replace(_MS, '    LaunchedEffect(surveySource, vm.samples)', '''    var shipsLayer by remember { mutableStateOf<RasterLayer?>(null) }
    var fishingLayer by remember { mutableStateOf<RasterLayer?>(null) }
    var showShips by remember { mutableStateOf(false) }
    var showFishing by remember { mutableStateOf(false) }
    LaunchedEffect(shipsLayer, showShips) {
        shipsLayer?.setProperties(PropertyFactory.visibility(if (showShips) Property.VISIBLE else Property.NONE))
    }
    LaunchedEffect(fishingLayer, showFishing) {
        fishingLayer?.setProperties(PropertyFactory.visibility(if (showFishing) Property.VISIBLE else Property.NONE))
    }
    LaunchedEffect(surveySource, vm.samples)''')

# الطبقتان تحت علامات OpenSeaMap حتى تبقى المنارات والعلامات البحرية ظاهرة
_map_replace(_MS, '                    mineralsLayer = minerals\n', '''                    mineralsLayer = minerals
                    fun density(id: String, layer: String): RasterLayer {
                        val set = TileSet("2.2.0",
                            "https://ows.emodnet-humanactivities.eu/wms?SERVICE=WMS&VERSION=1.1.1&REQUEST=GetMap" +
                                "&LAYERS=$layer&STYLES=&SRS=EPSG:3857&BBOX={bbox-epsg-3857}" +
                                "&WIDTH=256&HEIGHT=256&FORMAT=image/png&TRANSPARENT=TRUE")
                        set.setMaxZoom(12f)
                        style.addSource(RasterSource(id, set, 256))
                        val raster = RasterLayer(id, id)
                        raster.setProperties(
                            PropertyFactory.visibility(Property.NONE),
                            PropertyFactory.rasterOpacity(0.7f))
                        style.addLayerBelow(raster, "sea")
                        return raster
                    }
                    shipsLayer = density("ships", "vesseldensity_allavg")
                    fishingLayer = density("fishing", "vesseldensity_01avg")
''')

_map_replace(_MS, '        AndroidView(factory', '''        Row(Modifier.horizontalScroll(rememberScrollState()).padding(horizontal = 8.dp),
            horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            FilterChip(selected = showShips, onClick = { showShips = !showShips },
                label = { Text(t("مسارات السفن", "Ship traffic")) })
            FilterChip(selected = showFishing, onClick = { showFishing = !showFishing },
                label = { Text(t("مناطق الصيد", "Fishing activity")) })
        }
        if (showShips || showFishing) Text(
            t("كثافة سنوية من إشارات AIS، ليست مواقع حية. القوارب الصغيرة بلا AIS لا تظهر.",
                "Yearly AIS density, not live positions. Small boats without AIS are not shown."),
            modifier = Modifier.padding(horizontal = 12.dp), style = MaterialTheme.typography.labelSmall)
        AndroidView(factory''')

_map_replace(_MS, 'Text("© OpenStreetMap contributors, OpenSeaMap"', 'Text("© OpenStreetMap contributors, OpenSeaMap, Wikidata, Pleiades (CC BY 3.0), EMODnet Human Activities (CC BY 4.0)"')

print(">> MAP: ship traffic and fishing activity layers added.")


# ============================================================
# الخريطة: المواقع الأثرية والمناجم المعروفة (OpenStreetMap عبر Overpass)
# ============================================================
_map_replace(_MS, 'import androidx.lifecycle.viewmodel.compose.viewModel\n', '''import androidx.lifecycle.viewmodel.compose.viewModel
import androidx.lifecycle.viewModelScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
''')

_map_replace(_MS, '    var target by mutableStateOf<Waypoint?>(null)\n', r'''    var target by mutableStateOf<Waypoint?>(null)

    // مواقع معروفة من OpenStreetMap، مفتاح كل طبقة: arch أو mines
    var places by mutableStateOf(mapOf<String, String>()); private set
    var placesStatus by mutableStateOf(""); private set
    var placesLoading by mutableStateOf(false); private set

    fun placesMessage(text: String) { placesStatus = text }

    fun loadPlaces(kinds: List<String>, south: Double, west: Double, north: Double, east: Double) {
        if (placesLoading || kinds.isEmpty()) return
        placesLoading = true
        placesStatus = t("جارٍ البحث…", "Searching…")
        viewModelScope.launch {
            val box = "($south,$west,$north,$east);"
            val results = kinds.associateWith { kind ->
                withContext(Dispatchers.IO) { runCatching { fetchPlaces(kind, box) } }
            }
            var next = places
            val notes = results.map { (kind, result) ->
                val label = if (kind == "arch") t("أثرية", "archaeological") else t("مناجم وموارد", "mines")
                result.fold(
                    onSuccess = { next = next + (kind to it.first); "$label: ${it.second}" },
                    onFailure = { "$label: " + t("تعذر التحميل، حاول لاحقاً", "failed, try later") })
            }
            places = next
            placesStatus = notes.joinToString("  •  ")
            placesLoading = false
        }
    }

    // المواقع الأثرية من ثلاثة مصادر: OpenStreetMap وWikidata وPleiades (فشل أحدها لا يوقف الباقي)
    private fun fetchPlaces(kind: String, box: String): Pair<String, Int> {
        if (kind != "arch") return fetchOsmPlaces(kind, box)
        val (s, w, n, e) = box.trim('(', ')', ';').split(",").map { it.toDouble() }
        val results = listOf(
            runCatching { JSONObject(fetchOsmPlaces(kind, box).first).getJSONArray("features") },
            runCatching { fetchWikidata(s, w, n, e) },
            runCatching { fetchPleiades(s, w, n, e) })
        if (results.all { it.isFailure }) throw java.io.IOException("all sources failed")
        val seen = HashSet<String>()
        val merged = JSONArray()
        results.mapNotNull { it.getOrNull() }.forEach { list ->
            for (i in 0 until list.length()) {
                val f = list.getJSONObject(i)
                val c = f.getJSONObject("geometry").getJSONArray("coordinates")
                // نفس الموقع من مصدرين (ضمن نحو 100 متر) يظهر مرة واحدة
                if (seen.add("%.3f,%.3f".format(java.util.Locale.US, c.getDouble(0), c.getDouble(1)))) merged.put(f)
            }
        }
        return JSONObject().put("type", "FeatureCollection").put("features", merged).toString() to merged.length()
    }

    private fun point(lon: Double, lat: Double, title: String) = JSONObject().put("type", "Feature")
        .put("geometry", JSONObject().put("type", "Point").put("coordinates", JSONArray().put(lon).put(lat)))
        .put("properties", JSONObject().put("n", title))

    private fun getJson(url: String): JSONObject {
        val conn = java.net.URL(url).openConnection() as java.net.HttpURLConnection
        try {
            conn.connectTimeout = 15_000
            conn.readTimeout = 60_000
            conn.setRequestProperty("User-Agent", "Gradiometer-Android/1.2")
            conn.setRequestProperty("Accept", "application/json")
            if (conn.responseCode != 200) throw java.io.IOException("HTTP ${conn.responseCode}")
            return JSONObject(conn.inputStream.bufferedReader().use { it.readText() })
        } finally {
            conn.disconnect()
        }
    }

    private fun fetchWikidata(s: Double, w: Double, n: Double, e: Double): JSONArray {
        val lang = if (AppLanguage.english) "en,fr,ar" else "ar,en,fr"
        val query = "SELECT ?item ?itemLabel ?loc WHERE { SERVICE wikibase:box { ?item wdt:P625 ?loc. " +
            "bd:serviceParam wikibase:cornerSouthWest \"Point($w $s)\"^^geo:wktLiteral. " +
            "bd:serviceParam wikibase:cornerNorthEast \"Point($e $n)\"^^geo:wktLiteral. } " +
            "?item wdt:P31/wdt:P279* wd:Q839954. " +
            "SERVICE wikibase:label { bd:serviceParam wikibase:language \"$lang\". } } LIMIT 500"
        val rows = getJson("https://query.wikidata.org/sparql?format=json&query=" + java.net.URLEncoder.encode(query, "UTF-8"))
            .getJSONObject("results").getJSONArray("bindings")
        val out = JSONArray()
        for (i in 0 until rows.length()) {
            val r = rows.getJSONObject(i)
            val xy = r.getJSONObject("loc").getString("value").substringAfter("(").substringBefore(")").split(" ")
            out.put(point(xy[0].toDouble(), xy[1].toDouble(), r.getJSONObject("itemLabel").getString("value") + " (Wikidata)"))
        }
        return out
    }

    private fun fetchPleiades(s: Double, w: Double, n: Double, e: Double): JSONArray {
        val rows = getJson(io.mycompany.gradiometer.billing.BillingConfig.SERVER_BASE +
            "/api/places/pleiades?s=$s&w=$w&n=$n&e=$e").getJSONArray("places")
        val out = JSONArray()
        for (i in 0 until rows.length()) {
            val r = rows.getJSONObject(i)
            out.put(point(r.getDouble("lon"), r.getDouble("lat"), r.getString("n") + " (Pleiades)"))
        }
        return out
    }

    private fun fetchOsmPlaces(kind: String, box: String): Pair<String, Int> {
        val filters = if (kind == "arch") listOf("[\"historic\"=\"archaeological_site\"]")
            else listOf("[\"man_made\"~\"^(mineshaft|adit|petroleum_well)$\"]", "[\"landuse\"=\"quarry\"]",
                "[\"historic\"=\"mine\"]", "[\"industrial\"=\"mine\"]")
        val query = "[out:json][timeout:25];(" + filters.joinToString("") { "nwr$it$box" } + ");out center 500;"
        val conn = java.net.URL("https://overpass-api.de/api/interpreter").openConnection() as java.net.HttpURLConnection
        try {
            conn.requestMethod = "POST"
            conn.connectTimeout = 15_000
            conn.readTimeout = 40_000
            conn.doOutput = true
            conn.setRequestProperty("User-Agent", "Gradiometer-Android")
            conn.outputStream.use { it.write(("data=" + java.net.URLEncoder.encode(query, "UTF-8")).toByteArray()) }
            if (conn.responseCode != 200) throw java.io.IOException("HTTP ${conn.responseCode}")
            val elements = JSONObject(conn.inputStream.bufferedReader().use { it.readText() }).getJSONArray("elements")
            val features = JSONArray()
            for (i in 0 until elements.length()) {
                val e = elements.getJSONObject(i)
                val p = e.optJSONObject("center") ?: e
                if (!p.has("lat") || !p.has("lon")) continue
                val tags = e.optJSONObject("tags") ?: JSONObject()
                val type = listOf("resource", "man_made", "landuse", "industrial", "historic")
                    .map { tags.optString(it) }.firstOrNull { it.isNotEmpty() } ?: ""
                val name = tags.optString(if (AppLanguage.english) "name:en" else "name:ar").ifEmpty { tags.optString("name") }
                val title = name.ifEmpty { t("بدون اسم", "Unnamed") } + if (kind == "mines") " ($type)" else ""
                features.put(JSONObject().put("type", "Feature")
                    .put("geometry", JSONObject().put("type", "Point")
                        .put("coordinates", JSONArray().put(p.getDouble("lon")).put(p.getDouble("lat"))))
                    .put("properties", JSONObject().put("n", title)))
            }
            return JSONObject().put("type", "FeatureCollection").put("features", features).toString() to features.length()
        } finally {
            conn.disconnect()
        }
    }
''')

_map_replace(_MS, '    LaunchedEffect(surveySource, vm.samples)', '''    var placeSources by remember { mutableStateOf(mapOf<String, GeoJsonSource>()) }
    var showArch by remember { mutableStateOf(false) }
    var showMines by remember { mutableStateOf(false) }
    var picked by remember { mutableStateOf<Pair<String, LatLng>?>(null) }
    LaunchedEffect(placeSources, vm.places, showArch, showMines) {
        val empty = JSONObject().put("type", "FeatureCollection").put("features", JSONArray()).toString()
        placeSources.forEach { (kind, source) ->
            val visible = if (kind == "arch") showArch else showMines
            source.setGeoJson(if (visible) vm.places[kind] ?: empty else empty)
        }
    }
    LaunchedEffect(surveySource, vm.samples)''')

_map_replace(_MS, '                    surveySource = source\n', '''                    surveySource = source
                    placeSources = listOf("arch" to "#8e24aa", "mines" to "#ff8f00").associate { (kind, color) ->
                        val s = GeoJsonSource(kind)
                        style.addSource(s)
                        style.addLayer(CircleLayer("$kind-dots", kind).withProperties(
                            PropertyFactory.circleColor(color),
                            PropertyFactory.circleRadius(7f),
                            PropertyFactory.circleStrokeColor("#ffffff"),
                            PropertyFactory.circleStrokeWidth(1.5f)
                        ))
                        kind to s
                    }
''')

_map_replace(_MS, '                m.addOnMapLongClickListener { pressed = it; true }\n', '''                m.addOnMapLongClickListener { pressed = it; true }
                m.addOnMapClickListener { point ->
                    val hit = m.queryRenderedFeatures(m.projection.toScreenLocation(point), "arch-dots", "mines-dots").firstOrNull()
                    if (hit != null) picked = hit.getStringProperty("n") to point
                    hit != null
                }
''')

_map_replace(_MS, '        AndroidView(factory', '''        fun searchPlaces(kinds: List<String>) {
            val m = map ?: return
            if (m.cameraPosition.zoom < 8.0) {
                vm.placesMessage(t("قرّب الخريطة ثم اضغط «ابحث هنا»", "Zoom in, then tap Search here"))
                return
            }
            val a = m.projection.fromScreenLocation(android.graphics.PointF(0f, 0f))
            val b = m.projection.fromScreenLocation(android.graphics.PointF(mapView.width.toFloat(), mapView.height.toFloat()))
            vm.loadPlaces(kinds, minOf(a.latitude, b.latitude), minOf(a.longitude, b.longitude),
                maxOf(a.latitude, b.latitude), maxOf(a.longitude, b.longitude))
        }
        Row(Modifier.horizontalScroll(rememberScrollState()).padding(horizontal = 8.dp),
            horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            FilterChip(selected = showArch, onClick = { showArch = !showArch; if (showArch) searchPlaces(listOf("arch")) },
                label = { Text(t("مواقع أثرية", "Archaeology")) })
            FilterChip(selected = showMines, onClick = { showMines = !showMines; if (showMines) searchPlaces(listOf("mines")) },
                label = { Text(t("مناجم وموارد", "Mines & resources")) })
            if (showArch || showMines) TextButton(
                onClick = { searchPlaces(listOfNotNull("arch".takeIf { showArch }, "mines".takeIf { showMines })) },
                enabled = !vm.placesLoading) { Text(t("ابحث هنا", "Search here")) }
        }
        if (showArch || showMines) Text(vm.placesStatus, modifier = Modifier.padding(horizontal = 12.dp),
            style = MaterialTheme.typography.labelSmall)
        if (showArch) Text(
            t("المواقع الأثرية محمية قانوناً: المسح أو الحفر فيها يحتاج ترخيصاً.",
                "Archaeological sites are protected by law: surveying or digging needs a permit."),
            modifier = Modifier.padding(horizontal = 12.dp), style = MaterialTheme.typography.labelSmall)
        AndroidView(factory''')

_map_replace(_MS, '    pressed?.let { p ->\n', '''    picked?.let { (title, at) ->
        AlertDialog(
            onDismissRequest = { picked = null },
            title = { Text(title) },
            text = { Text("%.5f, %.5f".format(at.latitude, at.longitude)) },
            confirmButton = { TextButton(onClick = { picked = null }) { Text(t("إغلاق", "Close")) } }
        )
    }

    pressed?.let { p ->
''')

print(">> MAP: archaeological sites and mines layers (OpenStreetMap) added.")


# ============================================================
# الخريطة: كرة أرضية ثلاثية الأبعاد بتضاريس (MapLibre GL JS داخل WebView)
# ============================================================
FILES["app/src/main/assets/globe.html"] = r'''<!doctype html>
<html>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1">
<style>
html,body,#map{margin:0;width:100%;height:100%;background:#050a18}
#msg{position:absolute;left:0;right:0;top:38%;padding:0 18px;text-align:center;color:#fff;font:15px/1.5 sans-serif;z-index:5;white-space:pre-wrap}
.maplibregl-popup-content{color:#111}
#status{position:absolute;left:8px;right:56px;bottom:8px;display:none;background:rgba(0,0,0,.65);color:#fff;font:12px/1.4 sans-serif;padding:6px 8px;border-radius:6px;z-index:6}
#status a{color:#7fd8ff}
</style>
</head>
<body>
<div id="map"></div><div id="msg">Loading 3D...</div><div id="status"></div>
<script>
var data = __DATA__;
var VER = '5.6.0';
var msg = document.getElementById('msg');
function say(t) { msg.textContent = t || ''; msg.style.display = t ? 'block' : 'none'; }
function fail(why) { say(data.error + (why ? '\n[' + why + ']' : '')); }
window.onerror = function (m) { fail(String(m)); };

// Sources tried in order: local asset (optional), jsDelivr, unpkg.
var SRC = [
  'https://localhost/maplibre-gl.js',
  'https://cdn.jsdelivr.net/npm/maplibre-gl@' + VER + '/dist/maplibre-gl.js',
  'https://unpkg.com/maplibre-gl@' + VER + '/dist/maplibre-gl.js'
];
function loadScript(i) {
  if (window.maplibregl) return init();
  if (i >= SRC.length) return fail('library not loaded');
  var done = false;
  var s = document.createElement('script');
  function next() { if (done) return; done = true; s.remove(); loadScript(i + 1); }
  var timer = setTimeout(next, 12000);
  s.onload = function () {
    if (done) return; done = true; clearTimeout(timer);
    var l = document.createElement('link');
    l.rel = 'stylesheet';
    l.href = SRC[i].replace(/\.js$/, '.css');
    document.head.appendChild(l);
    init();
  };
  s.onerror = function () { clearTimeout(timer); next(); };
  s.src = SRC[i];
  document.head.appendChild(s);
}

function hasWebGL2() {
  try { return !!document.createElement('canvas').getContext('webgl2'); } catch (e) { return false; }
}

var MODES = [
  { globe: true, terrain: true },
  { globe: true, terrain: false },
  { globe: false, terrain: false }
];
var level = 0, map = null, loaded = false, trawlWanted = false;

function styleFor(m) {
  var st = {
    version: 8,
    sources: {
      sat: { type: 'raster', tileSize: 256, maxzoom: 9,
        tiles: ['https://tiles.maps.eox.at/wmts/1.0.0/s2cloudless_3857/default/g/{z}/{y}/{x}.jpg'],
        attribution: 'Sentinel-2 cloudless - https://s2maps.eu by EOX IT Services GmbH' }
    },
    layers: [
      { id: 'bg', type: 'background', paint: { 'background-color': '#0b2a4a' } },
      { id: 'sat', type: 'raster', source: 'sat' }
    ]
  };
  if (m.globe) {
    st.projection = { type: 'globe' };
    st.sky = { 'atmosphere-blend': ['interpolate', ['linear'], ['zoom'], 0, 1, 6, 0] };
  }
  if (m.terrain) {
    st.sources.dem = { type: 'raster-dem', encoding: 'terrarium', tileSize: 256, maxzoom: 14,
      tiles: ['https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png'],
      attribution: 'Terrain Tiles (Mapzen, AWS Open Data)' };
    st.terrain = { source: 'dem', exaggeration: 1.5 };
  }
  return st;
}

function downgrade(why) {
  if (loaded) return;
  if (level < MODES.length - 1) { level++; start(); } else { fail(why); }
}

function addData() {
  function dots(id, geojson, color, radius) {
    if (!geojson) return;
    map.addSource(id, { type: 'geojson', data: geojson });
    map.addLayer({ id: id, type: 'circle', source: id, paint: {
      'circle-color': color, 'circle-radius': radius,
      'circle-stroke-color': '#ffffff', 'circle-stroke-width': 1 } });
    map.on('click', id, function (e) {
      var name = e.features[0].properties.n;
      if (name) new maplibregl.Popup().setLngLat(e.lngLat).setText(name).addTo(map);
    });
  }
  dots('survey', data.survey, ['get', 'c'], 5);
  dots('arch', data.arch, '#8e24aa', 7);
  dots('mines', data.mines, '#ff8f00', 7);
  dots('points', data.points, '#00e5ff', 7);
}


// ---- Trawler fishing effort (Global Fishing Watch 4Wings, gear type 'trawlers') ----
// Requests go through the Android app, which adds the user's own token; the token is never in this page.
function T(ar, en) { return data.ar ? ar : en; }
function pad(n) { return n < 10 ? '0' + n : '' + n; }
function iso(d) { return d.getUTCFullYear() + '-' + pad(d.getUTCMonth() + 1) + '-' + pad(d.getUTCDate()); }
function note(html, ms) {
  var s = document.getElementById('status');
  s.innerHTML = html || ''; s.style.display = html ? 'block' : 'none';
  if (html && ms) setTimeout(function () { if (s.innerHTML === html) note(''); }, ms);
}
function removeTrawl() {
  if (!map) return;
  try {
    if (map.getLayer('trawl')) map.removeLayer('trawl');
    if (map.getSource('trawl')) map.removeSource('trawl');
  } catch (e) {}
}
var GFW = '<a href="https://globalfishingwatch.org">Powered by Global Fishing Watch</a>';
function setTrawl(on) {
  trawlWanted = !!on;
  removeTrawl();
  if (!on) { note(''); return; }
  if (!map || !loaded) return; // applied when the map finishes loading
  if (!data.gfwSession) { note(T('طبقة مراكب الجر غير متاحة على هذا الجهاز', 'Trawler layer unavailable on this device')); return; }
  note(T('جارٍ تحميل بيانات مراكب الجر...', 'Loading trawler data...'));
  fetch(data.gfwSession)
    .then(function (r) { if (!r.ok) throw new Error(String(r.status)); return r.json(); })
    .then(function (j) {
      if (!trawlWanted || !j.tiles) return;
      map.addSource('trawl', { type: 'raster', tiles: [j.tiles], tileSize: 256, maxzoom: 12, attribution: GFW });
      map.addLayer({ id: 'trawl', type: 'raster', source: 'trawl', paint: { 'raster-opacity': 0.9 } },
        map.getLayer('survey') ? 'survey' : undefined);
      note(T('مراكب الجر (آخر ~4 أشهر). قرّب الخريطة لترى خطوط الجر. ', 'Trawlers (last ~4 months). Zoom in to see trawl lines. ') + GFW, 9000);
    })
    .catch(function (e) {
      var c = String(e && e.message || e);
      var why = c === '503' ? T('الطبقة غير مفعّلة على الخادم', 'not enabled on the server')
        : c === '429' ? T('طلبات كثيرة، حاول لاحقاً', 'too many requests, try later') : c;
      note(T('تعذر تحميل مراكب الجر: ', 'Trawler data failed: ') + why);
    });
}

function start() {
  if (map) { try { map.remove(); } catch (e) {} map = null; }
  var m = MODES[level];
  say('Loading 3D... (' + (m.globe ? 'globe' : 'flat') + (m.terrain ? ' + terrain' : '') + ')');
  try {
    map = new maplibregl.Map({
      container: 'map', center: data.center, zoom: m.globe ? 2 : 3, maxPitch: 75,
      style: styleFor(m)
    });
    map.addControl(new maplibregl.NavigationControl({ visualizePitch: true }));
    map.on('load', function () {
      loaded = true; say('');
      try { addData(); } catch (e) { console.log('data layers: ' + e); }
      if (trawlWanted) setTrawl(true);
    });
    map.on('error', function (e) {
      var t = (e && e.error && e.error.message) ? e.error.message : String(e);
      console.log('maplibre error: ' + t);
      if (!loaded && /terrain|projection|globe|sky|webgl|context/i.test(t)) downgrade(t);
    });
    setTimeout(function () {
      if (!loaded && map && level === 0) downgrade('timeout');
    }, 20000);
  } catch (e) { downgrade(String(e && e.message || e)); }
}

function init() {
  if (!hasWebGL2()) return fail('WebGL2 unavailable - update Android System WebView / Chrome');
  start();
}

setTimeout(function () { if (!loaded && !window.maplibregl) fail('slow or blocked network'); }, 40000);
loadScript(0);
</script>
</body>
</html>
'''

_map_replace(_MS, 'private fun t(ar: String, en: String)', '''@SuppressLint("SetJavaScriptEnabled")
@androidx.compose.runtime.Composable
private fun GlobeDialog(vm: MapViewModel, center: LatLng?, onClose: () -> Unit) {
    val ctx = LocalContext.current
    var trawlOn by remember { mutableStateOf(false) }
    val holder = remember { arrayOfNulls<android.webkit.WebView>(1) }
    val data = remember {
        val features = JSONArray()
        vm.points.forEach {
            features.put(JSONObject().put("type", "Feature")
                .put("geometry", JSONObject().put("type", "Point").put("coordinates", JSONArray().put(it.lon).put(it.lat)))
                .put("properties", JSONObject().put("n", kindName(it.kind))))
        }
        val o = JSONObject()
            .put("center", JSONArray().put(center?.longitude ?: 10.0).put(center?.latitude ?: 34.0))
            .put("points", JSONObject().put("type", "FeatureCollection").put("features", features))
            .put("ar", !AppLanguage.english)
            .put("gfwSession", gfwSessionUrl(ctx))
            .put("survey", JSONObject(surveyGeoJson(vm.samples)))
            .put("error", t("تعذر تشغيل العرض ثلاثي الأبعاد: تحقق من الإنترنت", "3D view failed: check your connection"))
        vm.places.forEach { (kind, geojson) -> o.put(kind, JSONObject(geojson)) }
        // منع أي اسم من إغلاق وسم السكربت
        o.toString().replace("<", "\\\\u003c")
    }
    androidx.compose.ui.window.Dialog(
        onDismissRequest = onClose,
        properties = androidx.compose.ui.window.DialogProperties(usePlatformDefaultWidth = false)
    ) {
        Surface(Modifier.fillMaxSize()) {
            Column {
                Row(
                    Modifier.fillMaxWidth().padding(horizontal = 8.dp),
                    verticalAlignment = androidx.compose.ui.Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(8.dp)
                ) {
                    TextButton(onClick = onClose) { Text(t("إغلاق", "Close")) }
                    Spacer(Modifier.weight(1f))
                    Text(t("مراكب الجر", "Trawlers"))
                    Switch(checked = trawlOn, onCheckedChange = { on ->
                        trawlOn = on
                        holder[0]?.evaluateJavascript("setTrawl(" + on + ")", null)
                    })
                }
                AndroidView(
                    modifier = Modifier.weight(1f).fillMaxWidth(),
                    factory = { context ->
                        android.webkit.WebView(context).apply {
                            holder[0] = this
                            // بدون هذا يكون ارتفاع الصفحة صفراً داخل Compose فتظهر الشاشة سوداء
                            layoutParams = android.view.ViewGroup.LayoutParams(
                                android.view.ViewGroup.LayoutParams.MATCH_PARENT,
                                android.view.ViewGroup.LayoutParams.MATCH_PARENT)
                            settings.javaScriptEnabled = true
                            settings.domStorageEnabled = true
                            settings.allowFileAccess = false
                            settings.allowContentAccess = false
                            setBackgroundColor(0xFF050A18.toInt())
                            webChromeClient = object : android.webkit.WebChromeClient() {
                                override fun onConsoleMessage(m: android.webkit.ConsoleMessage): Boolean {
                                    android.util.Log.w("Globe", m.message() + " @" + m.lineNumber())
                                    return true
                                }
                            }
                            webViewClient = object : android.webkit.WebViewClient() {
                                override fun shouldInterceptRequest(
                                    view: android.webkit.WebView,
                                    request: android.webkit.WebResourceRequest
                                ): android.webkit.WebResourceResponse? {
                                    val u = request.url
                                    val p = u.path ?: ""
                                    if (u.host == "localhost" && (p == "/maplibre-gl.js" || p == "/maplibre-gl.css")) {
                                        return try {
                                            val name = p.removePrefix("/")
                                            val mime = if (name.endsWith(".js")) "application/javascript" else "text/css"
                                            android.webkit.WebResourceResponse(mime, "utf-8", context.assets.open(name))
                                        } catch (e: Exception) {
                                            null
                                        }
                                    }
                                    return null
                                }
                            }
                            val html = context.assets.open("globe.html").bufferedReader().use { it.readText() }
                            loadDataWithBaseURL("https://localhost/", html.replace("__DATA__", data), "text/html", "utf-8", null)
                        }
                    },
                    onRelease = { holder[0] = null; it.destroy() }
                )
            }
        }
    }
}

/** Session URL on our server (the Global Fishing Watch token lives only there). Empty when the device id is unavailable. */
@SuppressLint("HardwareIds")
private fun gfwSessionUrl(ctx: Context): String {
    val id = android.provider.Settings.Secure.getString(ctx.contentResolver, android.provider.Settings.Secure.ANDROID_ID)
    if (id.isNullOrBlank()) return ""
    return io.mycompany.gradiometer.billing.BillingConfig.SERVER_BASE + "/api/gfw/session?deviceId=" +
        java.net.URLEncoder.encode(id, "UTF-8") + "&pkg=" +
        java.net.URLEncoder.encode(io.mycompany.gradiometer.billing.BillingConfig.PACKAGE_NAME, "UTF-8")
}

private fun t(ar: String, en: String)''')

_map_replace(_MS, '    LaunchedEffect(surveySource, vm.samples)', '''    var globeOpen by remember { mutableStateOf(false) }
    LaunchedEffect(surveySource, vm.samples)''')

_map_replace(_MS, '            OutlinedButton(onClick = { listOpen = true })', '''            OutlinedButton(onClick = { globeOpen = true }) { Text("3D") }
            OutlinedButton(onClick = { listOpen = true })''')

_map_replace(_MS, '    pressed?.let { p ->\n', '''    if (globeOpen) GlobeDialog(vm, map?.cameraPosition?.target) { globeOpen = false }

    pressed?.let { p ->
''')

# صف الأزرار السفلي يُمرَّر أفقياً حتى لا تنضغط الأزرار على الشاشات الضيقة
_map_replace(_MS, 'Row(Modifier.fillMaxWidth().padding(8.dp), horizontalArrangement',
             'Row(Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()).padding(8.dp), horizontalArrangement')

print(">> MAP: 3D globe with terrain added.")

# ============================================================
# جرّات الصيد: حفظ المسارات كخطوط زرقاء، السير عليها مع تنبيه، واستيراد/تصدير GPX
# ============================================================
FILES["app/src/main/java/io/mycompany/gradiometer/map/TrawlTracks.kt"] = r'''package io.mycompany.gradiometer.map

import android.content.Context
import android.location.Location
import android.media.AudioManager
import android.media.ToneGenerator
import android.net.Uri
import android.util.Xml
import android.widget.Toast
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.compose.ui.platform.LocalContext
import io.mycompany.gradiometer.i18n.AppLanguage
import org.json.JSONArray
import org.json.JSONObject
import org.xmlpull.v1.XmlPullParser
import java.io.File

data class Haul(val name: String, val points: List<Pair<Double, Double>>)

private fun tr(ar: String, en: String) = if (AppLanguage.english) en else ar

private const val OFF_LINE_METERS = 50f

class TrawlBook(context: Context) {
    private val file = File(context.filesDir, "hauls.json")
    var hauls by mutableStateOf(load()); private set
    var follow by mutableStateOf<Haul?>(null)
    var offLine by mutableStateOf<Float?>(null); private set
    private var lastBeep = 0L
    private val tone by lazy { runCatching { ToneGenerator(AudioManager.STREAM_ALARM, 90) }.getOrNull() }

    fun add(points: List<Pair<Double, Double>>, name: String? = null) {
        if (points.size < 2) return
        val date = java.text.SimpleDateFormat("yyyy-MM-dd HH:mm:ss", java.util.Locale.US).format(java.util.Date())
        hauls = hauls + Haul(name ?: (tr("جرّة ", "Haul ") + date), points)
        save()
    }

    fun remove(h: Haul) {
        hauls = hauls - h
        if (follow == h) stopFollowing()
        save()
    }

    fun stopFollowing() { follow = null; offLine = null }

    /** بُعد القارب عن الخط المتبع، مع صفارة عند تجاوز الحد. */
    fun onLocation(l: Location) {
        val line = follow?.points ?: run { offLine = null; return }
        val d = distanceToLine(l.latitude, l.longitude, line)
        offLine = d
        val now = System.currentTimeMillis()
        if (d > OFF_LINE_METERS && l.accuracy <= 30f && now - lastBeep > 5000) {
            lastBeep = now
            tone?.startTone(ToneGenerator.TONE_PROP_BEEP2, 500)
        }
    }

    private fun distanceToLine(lat: Double, lon: Double, line: List<Pair<Double, Double>>): Float {
        val mx = 111_320.0 * Math.cos(Math.toRadians(lat))
        val my = 110_540.0
        var best = Double.MAX_VALUE
        for (i in 1 until line.size) {
            val ax = (line[i - 1].second - lon) * mx
            val ay = (line[i - 1].first - lat) * my
            val dx = (line[i].second - lon) * mx - ax
            val dy = (line[i].first - lat) * my - ay
            val len = dx * dx + dy * dy
            val k = if (len == 0.0) 0.0 else (-(ax * dx + ay * dy) / len).coerceIn(0.0, 1.0)
            best = minOf(best, Math.hypot(ax + k * dx, ay + k * dy))
        }
        return best.toFloat()
    }

    private fun load(): List<Haul> = runCatching {
        val a = JSONArray(file.readText())
        List(a.length()) { i ->
            val o = a.getJSONObject(i)
            val p = o.getJSONArray("p")
            Haul(o.getString("n"), List(p.length()) { p.getJSONArray(it).let { q -> q.getDouble(0) to q.getDouble(1) } })
        }
    }.getOrDefault(emptyList())

    private fun save() {
        val a = JSONArray()
        hauls.forEach { h ->
            val p = JSONArray()
            h.points.forEach { p.put(JSONArray().put(it.first).put(it.second)) }
            a.put(JSONObject().put("n", h.name).put("p", p))
        }
        runCatching { file.writeText(a.toString()) }
    }

    fun exportGpx(context: Context, uri: Uri): Boolean = runCatching {
        context.contentResolver.openOutputStream(uri, "wt")!!.bufferedWriter().use { w ->
            w.write("<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n<gpx version=\"1.1\" creator=\"Gradiometer\" xmlns=\"http://www.topografix.com/GPX/1/1\">\n")
            hauls.forEach { h ->
                val name = h.name.replace("&", "&amp;").replace("<", "&lt;")
                w.write("<trk><name>$name</name><trkseg>\n")
                h.points.forEach { w.write("<trkpt lat=\"${it.first}\" lon=\"${it.second}\"/>\n") }
                w.write("</trkseg></trk>\n")
            }
            w.write("</gpx>\n")
        }
    }.isSuccess

    fun importGpx(context: Context, uri: Uri): Int = runCatching {
        var count = 0
        context.contentResolver.openInputStream(uri)!!.use { input ->
            val x = Xml.newPullParser()
            x.setInput(input, null)
            var name: String? = null
            var points = mutableListOf<Pair<Double, Double>>()
            var event = x.eventType
            while (event != XmlPullParser.END_DOCUMENT) {
                if (event == XmlPullParser.START_TAG) {
                    when (x.name) {
                        "trk", "rte" -> { name = null; points = mutableListOf() }
                        "name" -> if (name == null) name = x.nextText()
                        "trkpt", "rtept" -> {
                            val lat = x.getAttributeValue(null, "lat")?.toDoubleOrNull()
                            val lon = x.getAttributeValue(null, "lon")?.toDoubleOrNull()
                            if (lat != null && lon != null) points.add(lat to lon)
                        }
                    }
                } else if (event == XmlPullParser.END_TAG && (x.name == "trk" || x.name == "rte") && points.size > 1) {
                    add(points.toList(), name)
                    count++
                }
                event = x.next()
            }
        }
        count
    }.getOrDefault(0)
}

@Composable
fun HaulsDialog(book: TrawlBook, onShow: (Haul) -> Unit, onClose: () -> Unit) {
    val ctx = LocalContext.current
    fun toast(text: String) = Toast.makeText(ctx, text, Toast.LENGTH_SHORT).show()
    val export = rememberLauncherForActivityResult(ActivityResultContracts.CreateDocument("application/gpx+xml")) { uri ->
        if (uri != null) toast(if (book.exportGpx(ctx, uri)) tr("تم التصدير", "Exported") else tr("فشل التصدير", "Export failed"))
    }
    val import = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocument()) { uri ->
        if (uri != null) toast(tr("الجرّات المستوردة: ", "Imported hauls: ") + book.importGpx(ctx, uri))
    }
    AlertDialog(
        onDismissRequest = onClose,
        title = { Text(tr("الجرّات المحفوظة", "Saved hauls")) },
        text = {
            Column(androidx.compose.ui.Modifier.verticalScroll(rememberScrollState())) {
                Row {
                    TextButton(onClick = { import.launch(arrayOf("*/*")) }) { Text(tr("استيراد GPX", "Import GPX")) }
                    TextButton(onClick = { export.launch("hauls.gpx") }, enabled = book.hauls.isNotEmpty()) { Text(tr("تصدير GPX", "Export GPX")) }
                }
                if (book.hauls.isEmpty()) Text(tr("لا توجد جرّات بعد. اضغط «بدء الجرّ» عند إلقاء الشباك.", "No hauls yet. Tap Start haul when you shoot the net."))
                book.hauls.asReversed().forEach { h ->
                    Text(h.name)
                    Row {
                        TextButton(onClick = { book.follow = h; onShow(h); onClose() }) { Text(tr("سِر عليها", "Follow")) }
                        TextButton(onClick = { book.remove(h) }) { Text(tr("حذف", "Delete")) }
                    }
                }
            }
        },
        confirmButton = { TextButton(onClick = onClose) { Text(tr("إغلاق", "Close")) } }
    )
}
'''

_map_replace(_MS, '    var target by mutableStateOf<Waypoint?>(null)\n', '    var target by mutableStateOf<Waypoint?>(null)\n    val trawl = TrawlBook(app)\n')
_map_replace(_MS, '            location = l\n', '            location = l\n            if (l.provider == LocationManager.GPS_PROVIDER) trawl.onLocation(l)\n')
_map_replace(_MS, '        if (recording) saveTrack() else track = emptyList()\n',
             '        if (recording) { trawl.add(track); track = emptyList(); saveTrack() } else track = emptyList()\n')
_map_replace(_MS, 'LaunchedEffect(map, here, vm.points, vm.track, vm.target) {', 'LaunchedEffect(map, here, vm.points, vm.track, vm.target, vm.trawl.hauls, vm.trawl.follow) {')
_map_replace(_MS, '.color(android.graphics.Color.RED).width(4f))\n',
'''.color(android.graphics.Color.CYAN).width(5f))
        vm.trawl.hauls.forEach { h ->
            val followed = h == vm.trawl.follow
            m.addPolyline(PolylineOptions().addAll(h.points.map { LatLng(it.first, it.second) })
                .color(if (followed) android.graphics.Color.YELLOW else android.graphics.Color.rgb(30, 110, 255))
                .width(if (followed) 7f else 3f))
        }
''')
_map_replace(_MS, '            val goal = vm.target\n',
'''            val off = vm.trawl.offLine
            if (vm.trawl.follow != null) Row(verticalAlignment = androidx.compose.ui.Alignment.CenterVertically) {
                Text(if (off == null) t("اتبع الخط الأصفر", "Follow the yellow line")
                     else t("البعد عن الخط: ", "Off line: ") + "%.0f m".format(off))
                TextButton(onClick = { vm.trawl.stopFollowing() }) { Text(t("إنهاء", "Stop following")) }
            }
            val goal = vm.target
''')
_map_replace(_MS, 't("إيقاف", "Stop") else t("تسجيل مسار", "Record")', 't("رفع الشباك", "End haul") else t("بدء الجرّ", "Start haul")')
_map_replace(_MS, '            OutlinedButton(onClick = { globeOpen = true }) { Text("3D") }\n',
'''            OutlinedButton(onClick = { haulsOpen = true }) { Text(t("الجرّات", "Hauls")) }
            OutlinedButton(onClick = { globeOpen = true }) { Text("3D") }
''')
_map_replace(_MS, '    if (globeOpen) GlobeDialog(',
'''    if (haulsOpen) HaulsDialog(vm.trawl, onShow = { h ->
        h.points.firstOrNull()?.let { map?.moveCamera(CameraUpdateFactory.newLatLngZoom(LatLng(it.first, it.second), 13.0)) }
    }) { haulsOpen = false }

    if (globeOpen) GlobeDialog(''')
_map_replace(_MS, '    var globeOpen by remember { mutableStateOf(false) }\n',
             '    var globeOpen by remember { mutableStateOf(false) }\n    var haulsOpen by remember { mutableStateOf(false) }\n')

print(">> MAP: trawl hauls (save, follow, GPX) added.")



# ============================================================
# الخريطة: جمع كل الطبقات في زر واحد
# ============================================================
_start = FILES[_MS].index('        Row(Modifier.padding(horizontal = 8.dp), horizontalArrangement = Arrangement.spacedBy(8.dp)) {\n            FilterChip(selected = showMinerals')
_end = FILES[_MS].index('        AndroidView(factory')
_old = FILES[_MS][_start:_end]
_search = _old[_old.index('        fun searchPlaces('):_old.index('        Row(', _old.index('        fun searchPlaces('))]

FILES[_MS] = FILES[_MS][:_start] + _search + '''        var layersOpen by remember { mutableStateOf(false) }
        val active = listOf(showMinerals, showShips, showFishing, showArch, showMines).count { it }
        Row(Modifier.fillMaxWidth().padding(horizontal = 8.dp), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            OutlinedButton(onClick = { layersOpen = true }) {
                Text(t("الطبقات", "Layers") + if (active > 0) " ($active)" else "")
            }
            if (showArch || showMines) TextButton(
                onClick = { searchPlaces(listOfNotNull("arch".takeIf { showArch }, "mines".takeIf { showMines })) },
                enabled = !vm.placesLoading) { Text(t("ابحث هنا", "Search here")) }
        }
        if (showArch || showMines) Text(vm.placesStatus, modifier = Modifier.padding(horizontal = 12.dp),
            style = MaterialTheme.typography.labelSmall)
        if (layersOpen) {
            @androidx.compose.runtime.Composable
            fun layer(title: String, note: String, on: Boolean, change: (Boolean) -> Unit) {
                Row(Modifier.fillMaxWidth().padding(vertical = 4.dp), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    Column(Modifier.weight(1f)) {
                        Text(title)
                        Text(note, style = MaterialTheme.typography.labelSmall)
                    }
                    Switch(checked = on, onCheckedChange = change)
                }
            }
            AlertDialog(
                onDismissRequest = { layersOpen = false },
                title = { Text(t("طبقات الخريطة", "Map layers")) },
                text = {
                    Column(Modifier.verticalScroll(rememberScrollState())) {
                        layer(t("معادن معروفة", "Known minerals"),
                            t("USGS MRDS، بيانات قديمة، قرّب الخريطة", "USGS MRDS, old data, zoom in"),
                            showMinerals) { showMinerals = it }
                        layer(t("مسارات السفن", "Ship traffic"),
                            t("كثافة سنوية وليست مواقع حية", "Yearly density, not live positions"),
                            showShips) { showShips = it }
                        layer(t("مناطق الصيد", "Fishing activity"),
                            t("القوارب الصغيرة بلا AIS لا تظهر", "Small boats without AIS are not shown"),
                            showFishing) { showFishing = it }
                        layer(t("مواقع أثرية", "Archaeology"),
                            t("محمية قانوناً: المسح أو الحفر يحتاج ترخيصاً", "Protected by law: surveying or digging needs a permit"),
                            showArch) { showArch = it; if (it) searchPlaces(listOf("arch")) }
                        layer(t("مناجم وموارد", "Mines & resources"),
                            t("من OpenStreetMap", "From OpenStreetMap"),
                            showMines) { showMines = it; if (it) searchPlaces(listOf("mines")) }
                    }
                },
                confirmButton = { TextButton(onClick = { layersOpen = false }) { Text(t("إغلاق", "Close")) } }
            )
        }
''' + FILES[_MS][_end:]

_map_replace(_MS, 'import androidx.compose.foundation.rememberScrollState\n', '''import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
''')

print(">> MAP: all layers grouped under one button.")



# ============================================================
# الخريطة: إصلاح ظهور المواقع الأثرية + مربع لون لكل طبقة
# ============================================================
# 1) كل طبقة تُحمَّل مستقلة: قبل ذلك كان البحث يُتجاهل إن كانت طبقة أخرى قيد التحميل،
#    فإذا شغّلت «مواقع أثرية» و«مناجم وموارد» معاً كانت إحداهما لا تُحمَّل أبداً.
_map_replace(_MS, '    var placesLoading by mutableStateOf(false); private set\n',
'''    var placesLoading by mutableStateOf(false); private set
    private var busy = setOf<String>()
    private var noteByKind = mapOf<String, String>()
    private var covered = mapOf<String, List<Double>>()   // آخر مربع حُمِّل لكل طبقة: جنوب، غرب، شمال، شرق
''')

_map_replace(_MS, '    fun loadPlaces(kinds: List<String>, south: Double, west: Double, north: Double, east: Double) {\n',
              '    fun loadPlaces(kinds: List<String>, south: Double, west: Double, north: Double, east: Double, force: Boolean = true) {\n')

_map_replace(_MS, '        if (placesLoading || kinds.isEmpty()) return\n        placesLoading = true\n',
'''        // التحميل التلقائي يتخطى طبقة غُطّيت منطقتها سابقاً؛ زر «ابحث هنا» يعيد التحميل دائماً
        val todo = kinds.filter { k ->
            k !in busy && (force || covered[k]?.let { c -> south >= c[0] && west >= c[1] && north <= c[2] && east <= c[3] } != true)
        }
        if (todo.isEmpty()) return
        busy = busy + todo
        placesLoading = true
''')

# 2) نبحث في مربع أوسع من الشاشة (نصف الشاشة زيادة من كل جهة) فلا تختفي المواقع القريبة من الحافة
_map_replace(_MS, '            val box = "($south,$west,$north,$east);"\n',
'''            val padLat = (north - south) * 0.5
            val padLon = (east - west) * 0.5
            val s2 = south - padLat; val w2 = west - padLon; val n2 = north + padLat; val e2 = east + padLon
            val box = "($s2,$w2,$n2,$e2);"
''')

_map_replace(_MS, '            val results = kinds.associateWith { kind ->', '            val results = todo.associateWith { kind ->')

_map_replace(_MS, '                    onSuccess = { next = next + (kind to it.first); "$label: ${it.second}" },',
'''                    onSuccess = {
                        next = next + (kind to it.first)
                        covered = covered + (kind to listOf(s2, w2, n2, e2))
                        "$label: ${it.second}"
                    },''')

_map_replace(_MS, '            placesStatus = notes.joinToString("  •  ")\n            placesLoading = false\n',
'''            todo.forEachIndexed { i, kind -> noteByKind = noteByKind + (kind to notes[i]) }
            placesStatus = noteByKind.values.joinToString("  •  ")
            busy = busy - todo.toSet()
            placesLoading = busy.isNotEmpty()
''')

# 3) تحميل تلقائي عند تحريك الخريطة أو تكبيرها (بعد ثانية ونصف من التوقف)، لأن الطبقة كانت تُحمَّل
#    مرة واحدة فقط لحظة التشغيل وبحدود الشاشة وقتها (مثلاً وأنت مبتعد: لا شيء يُحمَّل)
_map_replace(_MS, '    var picked by remember { mutableStateOf<Pair<String, LatLng>?>(null) }\n',
'''    var picked by remember { mutableStateOf<Pair<String, LatLng>?>(null) }
''')

# 4) مربع اللون بجانب كل مفتاح في نافذة طبقات الخريطة
_map_replace(_MS, 'import androidx.compose.foundation.verticalScroll\n',
              'import androidx.compose.foundation.verticalScroll\nimport androidx.compose.foundation.background\n')

_map_replace(_MS, '            fun layer(title: String, note: String, on: Boolean, change: (Boolean) -> Unit) {\n',
              '            fun layer(title: String, note: String, color: androidx.compose.ui.graphics.Color, on: Boolean, change: (Boolean) -> Unit) {\n')

_map_replace(_MS, '                    Switch(checked = on, onCheckedChange = change)\n',
'''                    Box(Modifier.size(18.dp).align(androidx.compose.ui.Alignment.CenterVertically)
                        .background(color, androidx.compose.foundation.shape.RoundedCornerShape(4.dp)))
                    Switch(checked = on, onCheckedChange = change)
''')

# الألوان: أثرية (بنفسجي) ومناجم (برتقالي) هي نفس ألوان نقاطها على الخريطة في الكود.
# المعادن = مربعات حمراء من خدمة USGS، والسفن/الصيد = ألوان كثافة EMODnet (تقريبية، عدّلها هنا إن أردت).
_map_replace(_MS, '                            showMinerals) { showMinerals = it }',
              '                            androidx.compose.ui.graphics.Color(0xFFD32F2F), showMinerals) { showMinerals = it }')
_map_replace(_MS, '                            showShips) { showShips = it }',
              '                            androidx.compose.ui.graphics.Color(0xFFFBC02D), showShips) { showShips = it }')
_map_replace(_MS, '                            showFishing) { showFishing = it }',
              '                            androidx.compose.ui.graphics.Color(0xFF00ACC1), showFishing) { showFishing = it }')
_map_replace(_MS, '                            showArch) { showArch = it; if (it) searchPlaces(listOf("arch")) }',
              '                            androidx.compose.ui.graphics.Color(0xFF8E24AA), showArch) { showArch = it; if (it) searchPlaces(listOf("arch")) }')
_map_replace(_MS, '                            showMines) { showMines = it; if (it) searchPlaces(listOf("mines")) }',
              '                            androidx.compose.ui.graphics.Color(0xFFFF8F00), showMines) { showMines = it; if (it) searchPlaces(listOf("mines")) }')

_map_replace(_MS, '    val here = vm.location\n', r'''    var camIdle by remember { mutableStateOf(0) }
    LaunchedEffect(map) { map?.addOnCameraIdleListener { camIdle++ } }
    LaunchedEffect(camIdle, showArch, showMines) {
        val m = map ?: return@LaunchedEffect
        if (!showArch && !showMines) return@LaunchedEffect
        kotlinx.coroutines.delay(1500)
        if (m.cameraPosition.zoom < 8.0 || mapView.width == 0) return@LaunchedEffect
        val a = m.projection.fromScreenLocation(android.graphics.PointF(0f, 0f))
        val b = m.projection.fromScreenLocation(android.graphics.PointF(mapView.width.toFloat(), mapView.height.toFloat()))
        vm.loadPlaces(listOfNotNull("arch".takeIf { showArch }, "mines".takeIf { showMines }),
            minOf(a.latitude, b.latitude), minOf(a.longitude, b.longitude),
            maxOf(a.latitude, b.latitude), maxOf(a.longitude, b.longitude), force = false)
    }
    val here = vm.location
''')

print(">> MAP: archaeology loading fixed + colour squares in the layers dialog.")



# ============================================================
# الخريطة: سجلّ الطبقات النقطية (Raster). لإضافة طبقة جديدة أضف عنصرًا واحدًا في MAP_RASTER_LAYERS
# داخل ملف map/MapLayers.kt (مجانية أو مدفوعة، رابط بلاطات مباشر أو عبر خادمنا بجلسة).
# ============================================================
FILES["app/src/main/java/io/mycompany/gradiometer/map/MapLayers.kt"] = r'''package io.mycompany.gradiometer.map

import android.annotation.SuppressLint
import android.content.Context
import androidx.compose.ui.graphics.Color
import org.maplibre.android.maps.Style
import org.maplibre.android.style.layers.Property
import org.maplibre.android.style.layers.PropertyFactory
import org.maplibre.android.style.layers.RasterLayer
import org.maplibre.android.style.sources.RasterSource
import org.maplibre.android.style.sources.TileSet

/** مجانية أو مدفوعة. المدفوعة تُقفل في النافذة حتى يعيد paidLayersUnlocked القيمة true. */
enum class LayerAccess { FREE, PAID }

/**
 * تعريف طبقة بلاطات نقطية واحدة.
 *  - tileUrl: رابط بلاطات مباشر فيه {z}/{x}/{y}، أو
 *  - serverKey: مفتاح خدمة على خادمنا تعيد رابطًا بجلسة من /api/<serverKey>/session (المفاتيح السرية تبقى في الخادم).
 */
data class RasterLayerDef(
    val id: String,
    val titleAr: String,
    val titleEn: String,
    val noteAr: String,
    val noteEn: String,
    val color: Color,
    val access: LayerAccess = LayerAccess.FREE,
    val tileUrl: String? = null,
    val serverKey: String? = null,
    val minZoom: Float = 0f,
    val maxZoom: Float = 19f,
    val opacity: Float = 1f,
    val attribution: String = "",
    /** تُوضع الطبقة فوق هذه الطبقة في ترتيب الرسم (osm = الخريطة الأساسية). */
    val aboveId: String = "osm"
)

/** القائمة هي ترتيب الصفوف في نافذة «طبقات الخريطة». */
val MAP_RASTER_LAYERS: List<RasterLayerDef> = listOf(
    RasterLayerDef(
        id = "sat",
        titleAr = "صور أقمار صناعية (Esri)", titleEn = "Satellite imagery (Esri)",
        noteAr = "لفحص آثار الجدران وتغيّر لون التربة والمحاصيل، قرّب الخريطة",
        noteEn = "To spot wall traces and soil/crop colour changes, zoom in",
        color = Color(0xFF1E88E5),   // أزرق: طبقات Esri
        // صور Esri الرسمية: الخادم (index.js) يعطي التطبيق رابطًا برمز مؤقت. لجعلها مدفوعة غيّر الحقل التالي إلى LayerAccess.PAID.
        serverKey = "esri-sat", access = LayerAccess.FREE,
        maxZoom = 19f,
        attribution = "Esri, Maxar, Earthstar Geographics, and the GIS User Community"
    ),
    RasterLayerDef(
        id = "hill",
        titleAr = "تظليل التضاريس (Esri)", titleEn = "Hillshade (Esri)",
        noteAr = "يكشف التلال والخنادق والأسوار الترابية الخفيفة، قرّب الخريطة",
        noteEn = "Reveals low mounds, ditches and earth walls; zoom in",
        color = Color(0xFF3949AB),   // نيلي: طبقات Esri
        serverKey = "esri-hill",
        maxZoom = 15f, opacity = 0.6f, aboveId = "sat",
        attribution = "Esri World Hillshade"
    ),
    RasterLayerDef(
        id = "ndvi",
        titleAr = "نشاط النباتات (NDVI)", titleEn = "Vegetation (NDVI)",
        noteAr = "Sentinel-2، آخر 3 أشهر. خطوط نمو أقوى أو أضعف قد تدل على جدران أو خنادق مدفونة. تظهر عند التكبير 10 فأكثر",
        noteEn = "Sentinel-2, last 3 months. Stronger or weaker growth lines may hint at buried walls or ditches. Shows at zoom 10+",
        color = Color(0xFF9E9D24),
        serverKey = "ndvi", minZoom = 10f, maxZoom = 14f, opacity = 0.75f, aboveId = "sat",
        attribution = "Contains modified Copernicus Sentinel data"
    ),
    RasterLayerDef(
        id = "bsi",
        titleAr = "التربة العارية (BSI)", titleEn = "Bare soil (BSI)",
        noteAr = "Sentinel-2، آخر 3 أشهر. تغيّر لون التربة فوق أساسات مدفونة. تظهر عند التكبير 10 فأكثر",
        noteEn = "Sentinel-2, last 3 months. Soil colour changes over buried foundations. Shows at zoom 10+",
        color = Color(0xFFD84315),
        serverKey = "bsi", minZoom = 10f, maxZoom = 14f, opacity = 0.75f, aboveId = "sat",
        attribution = "Contains modified Copernicus Sentinel data"
    ),
    RasterLayerDef(
        id = "radar",
        titleAr = "رادار الأقمار الصناعية (Sentinel-1)", titleEn = "Satellite radar (Sentinel-1)",
        noteAr = "قوة صدى السطح: أزرق ضعيف، ثم أخضر وأصفر، وأحمر قوي. متوسط آخر 3 أشهر. لا يرى القبور ولا ما تحت الأرض. يظهر عند التكبير 10 فأكثر",
        noteEn = "Surface echo strength: blue weak, then green, yellow, red strong. 3-month average. It does not see graves or underground. Shows at zoom 10+",
        color = Color(0xFF546E7A),
        serverKey = "radar", minZoom = 10f, maxZoom = 14f, opacity = 0.75f, aboveId = "sat",
        attribution = "Contains modified Copernicus Sentinel data"
    ),
    RasterLayerDef(
        id = "topo",
        titleAr = "خريطة طبوغرافية بخطوط كنتورية (OpenTopoMap)", titleEn = "Topographic map with contours (OpenTopoMap)",
        noteAr = "خطوط الارتفاع والتلال والوديان: تساعد على فهم موضع الموقع (تل، مجرى قديم، حافة). قرّب الخريطة",
        noteEn = "Contour lines, hills and valleys: helps judge a site's setting (mound, old channel, ridge). Zoom in",
        color = Color(0xFF6D4C41),
        // رابط مباشر بلا مفتاح. OpenTopoMap مخصّصة للاستعمال الخفيف؛ للاستعمال الكثيف انقلها إلى خادمنا (serverKey).
        tileUrl = "https://a.tile.opentopomap.org/{z}/{x}/{y}.png",
        maxZoom = 17f,
        attribution = "Map data © OpenStreetMap contributors, SRTM | Map style © OpenTopoMap (CC-BY-SA)"
    ),
    RasterLayerDef(
        id = "geology",
        titleAr = "الخريطة الجيولوجية (Macrostrat)", titleEn = "Geology map (Macrostrat)",
        noteAr = "نوع الصخور والتربة تحت الموقع (رسوبي، بركاني…). مفيدة لاختيار أماكن المسح المغناطيسي وتفسير القراءات",
        noteEn = "Rock and soil type under the site (sedimentary, volcanic…). Useful for choosing survey areas and reading magnetic data",
        color = Color(0xFF00897B),
        tileUrl = "https://tiles.macrostrat.org/carto/{z}/{x}/{y}.png",
        maxZoom = 12f, opacity = 0.7f,
        attribution = "Geology: Macrostrat (CC BY 4.0)"
    )
)

/** هل فُتحت الطبقات المدفوعة لهذا المستخدم؟ اربطها بنظام الشراء/الترخيص عند إضافة أول طبقة مدفوعة. */
@Suppress("UNUSED_PARAMETER")
fun paidLayersUnlocked(ctx: Context): Boolean = false

/** رابط جلسة طبقة تعمل عبر خادمنا. فارغ إن لم يتوفر معرّف الجهاز. */
@SuppressLint("HardwareIds")
fun serverSessionUrl(ctx: Context, key: String): String {
    val id = android.provider.Settings.Secure.getString(ctx.contentResolver, android.provider.Settings.Secure.ANDROID_ID)
    if (id.isNullOrBlank()) return ""
    return io.mycompany.gradiometer.billing.BillingConfig.SERVER_BASE + "/api/" + key + "/session?deviceId=" +
        java.net.URLEncoder.encode(id, "UTF-8") + "&pkg=" +
        java.net.URLEncoder.encode(io.mycompany.gradiometer.billing.BillingConfig.PACKAGE_NAME, "UTF-8")
}

/** طلب GET بسيط يعيد (رمز الاستجابة، النص). رمز -1 عند فشل الاتصال. */
internal suspend fun httpGetText(url: String): Pair<Int, String?> = kotlinx.coroutines.withContext(kotlinx.coroutines.Dispatchers.IO) {
    runCatching {
        val c = java.net.URL(url).openConnection() as java.net.HttpURLConnection
        try {
            c.connectTimeout = 15_000
            c.readTimeout = 40_000
            val code = c.responseCode
            val body = if (code == 200) c.inputStream.bufferedReader().use { it.readText() } else null
            Pair(code, body)
        } finally {
            c.disconnect()
        }
    }.getOrDefault(Pair(-1, null))
}

/** تضيف كل الطبقات ذات الرابط المباشر (مخفية) إلى النمط. */
fun addStaticRasterLayers(style: Style, out: MutableMap<String, RasterLayer>) {
    for (d in MAP_RASTER_LAYERS) {
        val url = d.tileUrl ?: continue
        addRasterLayer(style, d, url, out)
    }
}

/** تضيف طبقة جلسة بعد أن يعطينا الخادم رابطها. */
fun addSessionRasterLayer(style: Style, d: RasterLayerDef, url: String, out: MutableMap<String, RasterLayer>) {
    addRasterLayer(style, d, url, out)
}

private fun addRasterLayer(style: Style, d: RasterLayerDef, url: String, out: MutableMap<String, RasterLayer>) {
    if (style.getSource(d.id) != null) return
    val tiles = TileSet("2.2.0", url)
    tiles.setMinZoom(d.minZoom)
    tiles.setMaxZoom(d.maxZoom)
    style.addSource(RasterSource(d.id, tiles, 256))
    val layer = RasterLayer(d.id, d.id)
    layer.setProperties(PropertyFactory.visibility(Property.NONE), PropertyFactory.rasterOpacity(d.opacity))
    if (style.getLayer(d.aboveId) != null) style.addLayerAbove(layer, d.aboveId) else style.addLayer(layer)
    out[d.id] = layer
}
'''

# --- حالة الطبقات (مجموعة المفعّل + الطبقات المضافة) ---
_map_replace(_MS, '    var showFishing by remember { mutableStateOf(false) }\n',
'''    var showFishing by remember { mutableStateOf(false) }
    var rasterOn by remember { mutableStateOf(setOf<String>()) }              // معرّفات الطبقات النقطية المفعّلة
    val rasterLayers = remember { mutableStateMapOf<String, RasterLayer>() }   // الطبقات المضافة إلى النمط
''')

# --- إضافة الطبقات ذات الرابط المباشر عند تحميل النمط ---
_map_replace(_MS, '                    shipsLayer = density("ships", "vesseldensity_allavg")\n',
'''                    shipsLayer = density("ships", "vesseldensity_allavg")
                    addStaticRasterLayers(style, rasterLayers)
''')

# --- تبديل الظهور ---
_map_replace(_MS, '        fishingLayer?.setProperties(PropertyFactory.visibility(if (showFishing) Property.VISIBLE else Property.NONE))\n    }\n',
'''        fishingLayer?.setProperties(PropertyFactory.visibility(if (showFishing) Property.VISIBLE else Property.NONE))
    }
    LaunchedEffect(rasterOn, rasterLayers.size) {
        rasterLayers.forEach { (id, layer) ->
            layer.setProperties(PropertyFactory.visibility(if (id in rasterOn) Property.VISIBLE else Property.NONE))
        }
    }
''')

# --- طبقات الجلسة (عبر الخادم): تُنشأ عند أول تفعيل ---
_map_replace(_MS, '    val here = vm.location\n', r'''    LaunchedEffect(map, rasterOn) {
        val m = map ?: return@LaunchedEffect
        for (d in MAP_RASTER_LAYERS) {
            val key = d.serverKey ?: continue
            if (d.id !in rasterOn || rasterLayers.containsKey(d.id)) continue
            val link = serverSessionUrl(ctx, key)
            val (code, body) = if (link.isEmpty()) Pair(-1, null) else httpGetText(link)
            val tiles = if (code == 200 && body != null) runCatching { JSONObject(body).getString("tiles") }.getOrNull() else null
            if (tiles == null) {
                rasterOn = rasterOn - d.id
                android.widget.Toast.makeText(ctx, t("الطبقة غير متاحة الآن: ", "Layer unavailable right now: ") + t(d.titleAr, d.titleEn),
                    android.widget.Toast.LENGTH_LONG).show()
                continue
            }
            m.getStyle { style -> addSessionRasterLayer(style, d, tiles, rasterLayers) }
        }
    }
    val here = vm.location
''')

# --- صفوف النافذة: تُولَّد من السجلّ بعد صف المناجم ---
_map_replace(_MS, 'androidx.compose.ui.graphics.Color(0xFFFF8F00), showMines) { showMines = it; if (it) searchPlaces(listOf("mines")) }',
'''androidx.compose.ui.graphics.Color(0xFFFF8F00), showMines) { showMines = it; if (it) searchPlaces(listOf("mines")) }
                        // registry-rows-start
                        MAP_RASTER_LAYERS.forEach { d ->
                            val paid = d.access == LayerAccess.PAID
                            layer(
                                t(d.titleAr, d.titleEn) + if (paid) t("  (مدفوعة)", "  (paid)") else "",
                                t(d.noteAr, d.noteEn), d.color, d.id in rasterOn
                            ) { on ->
                                if (on && paid && !paidLayersUnlocked(ctx)) {
                                    android.widget.Toast.makeText(ctx, t("هذه الطبقة مدفوعة", "This layer is a paid feature"),
                                        android.widget.Toast.LENGTH_LONG).show()
                                } else {
                                    rasterOn = if (on) rasterOn + d.id else rasterOn - d.id
                                }
                            }
                        }
                        // registry-rows-end''')

# --- العدّاد والإسناد ---
_map_replace(_MS, 'listOf(showMinerals, showShips, showFishing, showArch, showMines).count { it }',
                  'listOf(showMinerals, showShips, showFishing, showArch, showMines).count { it } + rasterOn.size')
_map_replace(_MS, 'EMODnet Human Activities (CC BY 4.0)"',
                  'EMODnet Human Activities (CC BY 4.0)" + MAP_RASTER_LAYERS.filter { it.id in rasterOn }.map { it.attribution }.filter { it.isNotEmpty() }.distinct().joinToString("") { ", " + it }')

print(">> MAP: raster layers registry (MapLayers.kt): sat, hillshade, NDVI, BSI; free/paid ready.")











# ============================================================
# الخريطة: الطرق الرومانية (Itiner-e) — من خادمنا، تُحمَّل حسب الشاشة
# ============================================================
_map_replace(_MS, 'import org.maplibre.android.style.layers.CircleLayer\n',
              'import org.maplibre.android.style.layers.CircleLayer\nimport org.maplibre.android.style.layers.LineLayer\n')

_map_replace(_MS, '    var rasterOn by remember { mutableStateOf(setOf<String>()) }              // معرّفات الطبقات النقطية المفعّلة\n',
'''    var rasterOn by remember { mutableStateOf(setOf<String>()) }              // معرّفات الطبقات النقطية المفعّلة
    var roadSources by remember { mutableStateOf<List<GeoJsonSource>>(emptyList()) }   // [مؤكدة، مقدَّرة]
    var roadLayers by remember { mutableStateOf<List<LineLayer>>(emptyList()) }
    var showRoads by remember { mutableStateOf(false) }
''')

_map_replace(_MS, '                    addStaticRasterLayers(style, rasterLayers)\n',
'''                    addStaticRasterLayers(style, rasterLayers)
                    val roadsSure = GeoJsonSource("roads-sure")
                    val roadsGuess = GeoJsonSource("roads-guess")
                    style.addSource(roadsSure)
                    style.addSource(roadsGuess)
                    val guessLine = LineLayer("roads-guess-line", "roads-guess").withProperties(
                        PropertyFactory.visibility(Property.NONE),
                        PropertyFactory.lineColor("#EF6C00"),
                        PropertyFactory.lineWidth(2f),
                        PropertyFactory.lineOpacity(0.9f),
                        PropertyFactory.lineDasharray(arrayOf(2f, 2f)))
                    val sureLine = LineLayer("roads-sure-line", "roads-sure").withProperties(
                        PropertyFactory.visibility(Property.NONE),
                        PropertyFactory.lineColor("#B71C1C"),
                        PropertyFactory.lineWidth(2.6f))
                    style.addLayer(guessLine)
                    style.addLayer(sureLine)
                    roadSources = listOf(roadsSure, roadsGuess)
                    roadLayers = listOf(sureLine, guessLine)
''')

_map_replace(_MS, '    LaunchedEffect(rasterOn, rasterLayers.size) {\n',
'''    LaunchedEffect(roadLayers, showRoads) {
        roadLayers.forEach { it.setProperties(PropertyFactory.visibility(if (showRoads) Property.VISIBLE else Property.NONE)) }
    }
    LaunchedEffect(rasterOn, rasterLayers.size) {
''')

# تحميل الطرق حسب الشاشة بعد توقف التحريك. أول طلب قد يردّ 202 (الخادم يجهّز البيانات) فننتظر ونعيد
_map_replace(_MS, '    val here = vm.location\n', r'''    LaunchedEffect(camIdle, showRoads, roadSources) {
        val m = map ?: return@LaunchedEffect
        if (!showRoads || roadSources.size < 2) return@LaunchedEffect
        kotlinx.coroutines.delay(1200)
        val z = m.cameraPosition.zoom
        if (z < 7.0 || mapView.width == 0) return@LaunchedEffect
        val a = m.projection.fromScreenLocation(android.graphics.PointF(0f, 0f))
        val b = m.projection.fromScreenLocation(android.graphics.PointF(mapView.width.toFloat(), mapView.height.toFloat()))
        val south = minOf(a.latitude, b.latitude); val north = maxOf(a.latitude, b.latitude)
        val west = minOf(a.longitude, b.longitude); val east = maxOf(a.longitude, b.longitude)
        val padLat = (north - south) * 0.3; val padLon = (east - west) * 0.3
        val url = io.mycompany.gradiometer.billing.BillingConfig.SERVER_BASE + "/api/places/roman-roads?s=" + (south - padLat) +
            "&w=" + (west - padLon) + "&n=" + (north + padLat) + "&e=" + (east + padLon) + "&z=" + z
        var tries = 0
        while (tries < 8) {
            val (code, body) = httpGetText(url)
            if (code == 200 && body != null) {
                val j = JSONObject(body)
                roadSources[0].setGeoJson(j.getJSONObject("sure").toString())
                roadSources[1].setGeoJson(j.getJSONObject("guess").toString())
                return@LaunchedEffect
            }
            if (code == 202) {
                if (tries == 0) android.widget.Toast.makeText(ctx, t("جارٍ تجهيز بيانات الطرق، قد يستغرق دقيقة…", "Preparing road data, this may take a minute…"),
                    android.widget.Toast.LENGTH_LONG).show()
                kotlinx.coroutines.delay(15_000)
                tries++
                continue
            }
            android.widget.Toast.makeText(ctx, t("تعذر تحميل الطرق الرومانية", "Could not load Roman roads"), android.widget.Toast.LENGTH_LONG).show()
            return@LaunchedEffect
        }
    }
    val here = vm.location
''')

_map_replace(_MS, 'listOf(showMinerals, showShips, showFishing, showArch, showMines).count { it } + rasterOn.size',
              'listOf(showMinerals, showShips, showFishing, showArch, showMines, showRoads).count { it } + rasterOn.size')

_map_replace(_MS, '                        // registry-rows-end',
'''                        // registry-rows-end
                        layer(t("الطرق الرومانية", "Roman roads"),
                            t("Itiner-e: أحمر متصل = طريق رئيسي، برتقالي متقطع = ثانوي. تظهر عند التكبير 7 فأكثر", "Itiner-e: solid red = main road, dashed orange = secondary road. Shows at zoom 7+"),
                            androidx.compose.ui.graphics.Color(0xFFB71C1C), showRoads) { showRoads = it }''')

_map_replace(_MS, '.distinct().joinToString("") { ", " + it }', '.distinct().joinToString("") { ", " + it } + (if (showRoads) ", Roman roads: Itiner-e (CC BY 4.0)" else "")')

print(">> MAP: Roman roads (Itiner-e) layer added.")



# ============================================================
# المناجم: خوادم Overpass بديلة (الخادم الواحد كان يرفض أو يتأخر)، ورسالة عدد الطرق الرومانية
# ============================================================
_map_replace(_MS, '    private fun fetchOsmPlaces(kind: String, box: String): Pair<String, Int> {\n',
'''    // عدة خوادم Overpass: إن رفض الأول (429 مشغول) أو تأخر ننتقل للتالي
    private val overpassEndpoints = listOf(
        "https://overpass-api.de/api/interpreter",
        "https://overpass.private.coffee/api/interpreter",
        "https://overpass.kumi.systems/api/interpreter")

    private fun fetchOsmPlaces(kind: String, box: String): Pair<String, Int> {
        var last: Exception? = null
        for (endpoint in overpassEndpoints) {
            try {
                return fetchOsmFrom(endpoint, kind, box)
            } catch (e: Exception) {
                last = e
            }
        }
        throw last ?: java.io.IOException("Overpass unavailable")
    }

    private fun fetchOsmFrom(endpoint: String, kind: String, box: String): Pair<String, Int> {
''')

_map_replace(_MS, '''        val conn = java.net.URL("https://overpass-api.de/api/interpreter").openConnection() as java.net.HttpURLConnection
        try {
            conn.requestMethod = "POST"
            conn.connectTimeout = 15_000
            conn.readTimeout = 40_000
''', '''        val conn = java.net.URL(endpoint).openConnection() as java.net.HttpURLConnection
        try {
            conn.requestMethod = "POST"
            conn.connectTimeout = 10_000
            conn.readTimeout = 30_000
''')

_map_replace(_MS, '                roadSources[1].setGeoJson(j.getJSONObject("guess").toString())\n',
'''                roadSources[1].setGeoJson(j.getJSONObject("guess").toString())
                val roadCount = j.getJSONObject("sure").getJSONArray("features").length() + j.getJSONObject("guess").getJSONArray("features").length()
                android.widget.Toast.makeText(ctx, t("الطرق الرومانية في هذه المنطقة: $roadCount مقطعاً", "Roman road segments in view: $roadCount"),
                    android.widget.Toast.LENGTH_SHORT).show()
''')

print(">> MAP: Overpass fallback mirrors + Roman roads count toast.")



# رسالة فشل الطرق تذكر رمز الاستجابة لتسهيل التشخيص (404 = الخادم لم يُحدَّث، 502 = فشل تحميل البيانات، -1 = لا اتصال)
_map_replace(_MS, 't("تعذر تحميل الطرق الرومانية", "Could not load Roman roads")',
              't("تعذر تحميل الطرق الرومانية (رمز $code)", "Could not load Roman roads (code $code)")')
print(">> MAP: Roman roads error toast shows the HTTP code.")


# ============================================================
# الخريطة: طبقة المدافن المسجّلة (OpenStreetMap) + رفع تكبير الصور الفضائية إلى 19
# ============================================================
_map_replace(_MS, r'''        val filters = if (kind == "arch") listOf("[\"historic\"=\"archaeological_site\"]")
''', r'''        val filters = if (kind == "burial") listOf("[\"historic\"=\"tomb\"]", "[\"tomb\"]", "[\"megalith_type\"]", "[\"historic\"=\"tumulus\"]",
                "[\"historic\"=\"archaeological_site\"][\"site_type\"~\"^(tumulus|megalith|tomb|necropolis|cemetery)\"]")
            else if (kind == "arch") listOf("[\"historic\"=\"archaeological_site\"]")
''')
_map_replace(_MS, r'''listOf("resource", "man_made", "landuse", "industrial", "historic")''',
                  r'''listOf("resource", "man_made", "landuse", "industrial", "site_type", "megalith_type", "tomb", "historic")''')
_map_replace(_MS, r'''+ if (kind == "mines") " ($type)" else ""''', r'''+ if (kind == "mines" || kind == "burial") " ($type)" else ""''')

_map_replace(_MS, r'''val label = if (kind == "arch") t("أثرية", "archaeological") else t("مناجم وموارد", "mines")''',
                  r'''val label = when (kind) {
                    "arch" -> t("أثرية", "archaeological")
                    "burial" -> t("مدافن", "burials")
                    else -> t("مناجم وموارد", "mines")
                }''')

_map_replace(_MS, '    var showMines by remember { mutableStateOf(false) }\n',
                  '    var showMines by remember { mutableStateOf(false) }\n    var showBurial by remember { mutableStateOf(false) }\n')
_map_replace(_MS, 'LaunchedEffect(placeSources, vm.places, showArch, showMines) {', 'LaunchedEffect(placeSources, vm.places, showArch, showMines, showBurial) {')
_map_replace(_MS, 'val visible = if (kind == "arch") showArch else showMines',
                  'val visible = when (kind) { "arch" -> showArch; "burial" -> showBurial; else -> showMines }')
_map_replace(_MS, 'listOf("arch" to "#8e24aa", "mines" to "#ff8f00")', 'listOf("arch" to "#8e24aa", "mines" to "#ff8f00", "burial" to "#5d4037")')
_map_replace(_MS, '"arch-dots", "mines-dots"', '"arch-dots", "mines-dots", "burial-dots"')

_map_replace(_MS, 'LaunchedEffect(camIdle, showArch, showMines) {', 'LaunchedEffect(camIdle, showArch, showMines, showBurial) {')
_map_replace(_MS, 'if (!showArch && !showMines) return@LaunchedEffect', 'if (!showArch && !showMines && !showBurial) return@LaunchedEffect')
_map_replace(_MS, 'vm.loadPlaces(listOfNotNull("arch".takeIf { showArch }, "mines".takeIf { showMines }),',
                  'vm.loadPlaces(listOfNotNull("arch".takeIf { showArch }, "mines".takeIf { showMines }, "burial".takeIf { showBurial }),')
_map_replace(_MS, 'onClick = { searchPlaces(listOfNotNull("arch".takeIf { showArch }, "mines".takeIf { showMines })) },',
                  'onClick = { searchPlaces(listOfNotNull("arch".takeIf { showArch }, "mines".takeIf { showMines }, "burial".takeIf { showBurial })) },')
_map_replace(_MS, '            if (showArch || showMines) TextButton(', '            if (showArch || showMines || showBurial) TextButton(')
_map_replace(_MS, '        if (showArch || showMines) Text(vm.placesStatus', '        if (showArch || showMines || showBurial) Text(vm.placesStatus')

_map_replace(_MS, 'listOf(showMinerals, showShips, showFishing, showArch, showMines, showRoads).count { it } + rasterOn.size',
                  'listOf(showMinerals, showShips, showFishing, showArch, showMines, showBurial, showRoads).count { it } + rasterOn.size')

_map_replace(_MS, '                        // registry-rows-start',
'''                        layer(t("مدافن مسجّلة", "Registered burials"),
                            t("OpenStreetMap: أكوام ترابية ومدافن حجرية ونكروبولات. المسجّل محدود، فقرّب الخريطة", "OpenStreetMap: tumuli, stone tombs, necropoleis. Only what is mapped; zoom in"),
                            androidx.compose.ui.graphics.Color(0xFF5D4037), showBurial) { showBurial = it; if (it) searchPlaces(listOf("burial")) }''')


print(">> MAP: burials layer (OSM).")



# ============================================================
# الخادم: يجرّب Enzonic أولاً ثم Render عند الفشل (الدفع، رفع المجتمع، الخرائط، طبقة الصيد)
# ============================================================
FILES["app/src/main/java/io/mycompany/gradiometer/net/ServerBases.kt"] = r'''package io.mycompany.gradiometer.net

import java.net.HttpURLConnection
import java.net.URL

/** خوادمنا بالترتيب: الأول يُجرَّب أولاً، وعند فشله ننتقل للثاني. لتغيير الترتيب أو إضافة خادم عدّل ALL فقط. */
object ServerBases {
    const val PRIMARY = "https://voiceassistantfinal.enzonic.dev"
    const val BACKUP = "https://voiceassistantfinal-1.onrender.com"
    val ALL: List<String> = listOf(PRIMARY, BACKUP)

    /**
     * GET يجرّب الخوادم بالترتيب ويرجع أول نتيجة رمزها ضمن [accept]، وإلا آخر نتيجة (رمزها -1 عند تعذر الاتصال).
     * يُستدعى من خيط IO.
     */
    fun getBlocking(path: String, accept: Set<Int> = setOf(200, 202)): Pair<Int, String?> {
        var last: Pair<Int, String?> = Pair(-1, null)
        for (base in ALL) {
            val r: Pair<Int, String?> = runCatching {
                val c = URL(base + path).openConnection() as HttpURLConnection
                try {
                    c.connectTimeout = 10_000
                    c.readTimeout = 40_000
                    c.setRequestProperty("Accept", "application/json")
                    val code = c.responseCode
                    val body = if (code in 200..299) c.inputStream.bufferedReader().use { it.readText() } else null
                    Pair(code, body)
                } finally {
                    c.disconnect()
                }
            }.getOrDefault(Pair(-1, null))
            if (r.first in accept) return r
            last = r
        }
        return last
    }

    suspend fun get(path: String, accept: Set<Int> = setOf(200, 202)): Pair<Int, String?> =
        kotlinx.coroutines.withContext(kotlinx.coroutines.Dispatchers.IO) { getBlocking(path, accept) }
}
'''

_PAY = "app/src/main/java/io/mycompany/gradiometer/billing/PaymentGateway.kt"
_SUP = "app/src/main/java/io/mycompany/gradiometer/community/SupabaseStorage.kt"
_ML = "app/src/main/java/io/mycompany/gradiometer/map/MapLayers.kt"
_GLOBE = "app/src/main/assets/globe.html"

# --- الدفع: طلبات POST تُجرَّب على الخوادم بالترتيب (الطلبات محفوظة في Firestore المشترك فلا مشكلة في التبديل) ---
_map_replace(_PAY, '    const val SERVER_BASE = "https://voiceassistantfinal-1.onrender.com"',
                   '    const val SERVER_BASE = io.mycompany.gradiometer.net.ServerBases.PRIMARY')
_map_replace(_PAY, '''    private suspend fun postJson(path: String, body: JSONObject): Pair<Int, String> =
        withContext(Dispatchers.IO) {
            val conn = URL(BillingConfig.SERVER_BASE + path).openConnection() as HttpURLConnection
            try {
                conn.requestMethod = "POST"
                conn.connectTimeout = 30_000
''', '''    private suspend fun postJson(path: String, body: JSONObject): Pair<Int, String> {
        var last: Pair<Int, String>? = null
        var lastError: Exception? = null
        for (base in io.mycompany.gradiometer.net.ServerBases.ALL) {
            try {
                val r = postJsonTo(base + path, body)
                if (r.first in 500..599) { last = r; continue }   // خطأ خادم: جرّب الثاني
                return r
            } catch (e: CancellationException) {
                throw e
            } catch (e: Exception) {
                lastError = e
            }
        }
        return last ?: throw (lastError ?: IllegalStateException("الخادم غير متاح"))
    }

    private suspend fun postJsonTo(url: String, body: JSONObject): Pair<Int, String> =
        withContext(Dispatchers.IO) {
            val conn = URL(url).openConnection() as HttpURLConnection
            try {
                conn.requestMethod = "POST"
                conn.connectTimeout = 12_000
''')

# --- رفع صور المجتمع ---
_map_replace(_SUP, '''    private const val SERVER = "https://voiceassistantfinal-1.onrender.com"

    val isConfigured: Boolean get() = SERVER.startsWith("https://")
''', '''    val isConfigured: Boolean get() = io.mycompany.gradiometer.net.ServerBases.ALL.all { it.startsWith("https://") }
''')
_map_replace(_SUP, '''    private fun post(route: String, type: String, body: ByteArray): String {
        val conn = URL(SERVER.trimEnd('/') + route).openConnection() as HttpURLConnection''',
'''    private fun post(route: String, type: String, body: ByteArray): String {
        var last: IOException? = null
        for (base in io.mycompany.gradiometer.net.ServerBases.ALL) {
            try {
                return postTo(base, route, type, body)
            } catch (e: IOException) {
                last = e
            }
        }
        throw last ?: IOException("Server unreachable")
    }

    private fun postTo(base: String, route: String, type: String, body: ByteArray): String {
        val conn = URL(base.trimEnd('/') + route).openConnection() as HttpURLConnection''')

# --- طبقات الجلسة (Esri / NDVI / BSI): مسار نسبي + تجربة الخوادم بالترتيب ---
_map_replace(_ML, 'fun serverSessionUrl(ctx: Context, key: String): String {', 'fun serverSessionPath(ctx: Context, key: String): String {')
_map_replace(_ML, '    return io.mycompany.gradiometer.billing.BillingConfig.SERVER_BASE + "/api/" + key + "/session?deviceId=" +',
                   '    return "/api/" + key + "/session?deviceId=" +')
_map_replace(_MS, 'val link = serverSessionUrl(ctx, key)', 'val link = serverSessionPath(ctx, key)')
_map_replace(_MS, 'val (code, body) = if (link.isEmpty()) Pair(-1, null) else httpGetText(link)',
                  'val (code, body) = if (link.isEmpty()) Pair(-1, null) else io.mycompany.gradiometer.net.ServerBases.get(link, setOf(200))')

# --- الطرق الرومانية: 202 (قيد التجهيز) يُعاد فوراً دون القفز للخادم الثاني ---
_map_replace(_MS, 'val url = io.mycompany.gradiometer.billing.BillingConfig.SERVER_BASE + "/api/places/roman-roads?s=" + (south - padLat) +',
                  'val url = "/api/places/roman-roads?s=" + (south - padLat) +')
_map_replace(_MS, 'val (code, body) = httpGetText(url)', 'val (code, body) = io.mycompany.gradiometer.net.ServerBases.get(url)')

# --- Pleiades عبر الخادم ---
_map_replace(_MS, '''        val rows = getJson(io.mycompany.gradiometer.billing.BillingConfig.SERVER_BASE +
            "/api/places/pleiades?s=$s&w=$w&n=$n&e=$e").getJSONArray("places")''',
'''        val res = io.mycompany.gradiometer.net.ServerBases.getBlocking("/api/places/pleiades?s=$s&w=$w&n=$n&e=$e", setOf(200))
        val rows = JSONObject(res.second ?: throw java.io.IOException("HTTP ${res.first}")).getJSONArray("places")''')

# --- طبقة الصيد (WebView): رابطان، والصفحة تجرّب الثاني إن فشل الأول ---
_map_replace(_MS, 'private fun gfwSessionUrl(ctx: Context): String {', 'private fun gfwSessionUrl(ctx: Context, index: Int = 0): String {')
_map_replace(_MS, 'return io.mycompany.gradiometer.billing.BillingConfig.SERVER_BASE + "/api/gfw/session?deviceId=" +',
                  'return io.mycompany.gradiometer.net.ServerBases.ALL[index] + "/api/gfw/session?deviceId=" +')
_map_replace(_MS, '.put("gfwSession", gfwSessionUrl(ctx))', '.put("gfwSession", gfwSessionUrl(ctx)).put("gfwSessionBackup", gfwSessionUrl(ctx, 1))')
_map_replace(_GLOBE, '''  fetch(data.gfwSession)
    .then(function (r) { if (!r.ok) throw new Error(String(r.status)); return r.json(); })
''', '''  fetch(data.gfwSession)
    .then(function (r) { if (!r.ok) throw new Error(String(r.status)); return r.json(); })
    .catch(function (e) {   // الخادم الأول فشل: جرّب الثاني
      if (!data.gfwSessionBackup) throw e;
      return fetch(data.gfwSessionBackup).then(function (r) { if (!r.ok) throw new Error(String(r.status)); return r.json(); });
    })
''')

print(">> SERVER: Enzonic first, Render as fallback (payments, community upload, maps, fishing layer).")


# ============================================================
# الخريطة: إبراز المدافن المسجّلة + نوع «موقع مشتبه» مع ملاحظة وتاريخ
# ============================================================
_map_replace(_MS, '"burial" to "#5d4037"', '"burial" to "#00e5ff"')
_map_replace(_MS, 'PropertyFactory.circleRadius(7f),', 'PropertyFactory.circleRadius(if (kind == "burial") 11f else 7f),')
_map_replace(_MS, 'val time: Long)', 'val time: Long, val note: String = "")')
_map_replace(_MS, '"nav" to ("نقطة ملاحة" to "Nav"))', '"nav" to ("نقطة ملاحة" to "Nav"), "suspect" to ("موقع مشتبه" to "Suspected site"))')
_map_replace(_MS, 'fun add(kind: String, lat: Double, lon: Double) {', 'fun add(kind: String, lat: Double, lon: Double, note: String = "") {')
_map_replace(_MS, 'Waypoint(kind, lat, lon, System.currentTimeMillis())', 'Waypoint(kind, lat, lon, System.currentTimeMillis(), note.trim())')
_map_replace(_MS, '.put("t", it.time)) }', '.put("t", it.time).put("n", it.note)) }')
_map_replace(_MS, 'o.getLong("t")) }', 'o.getLong("t"), o.optString("n")) }')
_map_replace(_MS, """    pressed?.let { p ->
        AlertDialog(""", """    pressed?.let { p ->
        var note by remember(p) { mutableStateOf("") }
        AlertDialog(""")
_map_replace(_MS, """Column { KINDS.forEach { (k, _) -> TextButton(onClick = { vm.add(k, p.latitude, p.longitude); pressed = null }) { Text(kindName(k)) } } }""",
    """Column {
                    OutlinedTextField(value = note, onValueChange = { note = it }, label = { Text(t("ملاحظة", "Note")) })
                    KINDS.forEach { (k, _) -> TextButton(onClick = { vm.add(k, p.latitude, p.longitude, note); pressed = null }) { Text(kindName(k)) } }
                }""")
_map_replace(_MS, 'Text("${kindName(w.kind)}  %.4f, %.4f".format(w.lat, w.lon))',
    """Text("${kindName(w.kind)}  %.4f, %.4f".format(w.lat, w.lon))
                        Text(java.text.DateFormat.getDateInstance().format(java.util.Date(w.time)) + if (w.note.isEmpty()) "" else " • " + w.note)""")


# الخريطة: رقم ثابت لكل نقطة محفوظة مع إحداثيات GPS
_map_replace(_MS, 'val note: String = "")', 'val note: String = "", val num: Int = 0)')
_map_replace(_MS, 'System.currentTimeMillis(), note.trim())', 'System.currentTimeMillis(), note.trim(), nextNumber())')
_map_replace(_MS, '    private fun savePoints() {', """    // العداد محفوظ حتى لا يتكرر الرقم بعد الحذف
    private fun nextNumber(): Int {
        val n = maxOf(prefs.getInt("last_num", 0), points.maxOfOrNull { it.num } ?: 0) + 1
        prefs.edit().putInt("last_num", n).apply()
        return n
    }

    private fun savePoints() {""")
_map_replace(_MS, '.put("n", it.note)) }', '.put("n", it.note).put("i", it.num)) }')
_map_replace(_MS, 'List(a.length()) { a.getJSONObject(it).let { o ->', 'List(a.length()) { idx -> a.getJSONObject(idx).let { o ->')
_map_replace(_MS, 'o.optString("n")) }', 'o.optString("n"), o.optInt("i", idx + 1)) }')
_map_replace(_MS, '.title(kindName(it.kind))) }', '.title("#${it.num} ${kindName(it.kind)}").snippet("%.6f, %.6f".format(java.util.Locale.US, it.lat, it.lon))) }')
_map_replace(_MS, 'Text("${kindName(w.kind)}  %.4f, %.4f".format(w.lat, w.lon))', 'Text("#${w.num}  ${kindName(w.kind)}\\nGPS: " + "%.6f, %.6f".format(java.util.Locale.US, w.lat, w.lon))')


# الخريطة: نسخ إحداثيات GPS بالضغط المطوّل + خانة بحث بالإحداثيات
_map_replace(_MS, '    var target by mutableStateOf<Waypoint?>(null)\n', '    var target by mutableStateOf<Waypoint?>(null)\n    var found by mutableStateOf<LatLng?>(null)\n')
_map_replace(_MS, 'vm.target, vm.trawl.hauls, vm.trawl.follow) {', 'vm.target, vm.trawl.hauls, vm.trawl.follow, vm.found) {')
_map_replace(_MS, '        vm.points.forEach { m.addMarker(', """        vm.found?.let { m.addMarker(MarkerOptions().position(it).title(t("نتيجة البحث", "Search result"))) }
        vm.points.forEach { m.addMarker(""")

# عند فتح نافذة الحفظ تُنسخ الإحداثيات تلقائياً
_map_replace(_MS, '        var note by remember(p) { mutableStateOf("") }\n', r"""        var note by remember(p) { mutableStateOf("") }
        val clipboard = androidx.compose.ui.platform.LocalClipboardManager.current
        val gps = "%.6f, %.6f".format(java.util.Locale.US, p.latitude, p.longitude)
        LaunchedEffect(p) { clipboard.setText(androidx.compose.ui.text.AnnotatedString(gps)) }
""")
_map_replace(_MS, 'OutlinedTextField(value = note,', 'Text(t("نُسخت الإحداثيات: ", "Copied: ") + gps)\n                    OutlinedTextField(value = note,')

# خانة البحث فوق الخريطة مباشرة
_map_replace(_MS, '        AndroidView(factory', r"""        var query by remember { mutableStateOf("") }
        var badQuery by remember { mutableStateOf(false) }
        Row(Modifier.fillMaxWidth().padding(horizontal = 8.dp), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            OutlinedTextField(value = query, onValueChange = { query = it; badQuery = false; if (it.isEmpty()) vm.found = null },
                modifier = Modifier.weight(1f), singleLine = true, isError = badQuery,
                label = { Text(if (badQuery) t("صيغة غير صحيحة", "Invalid format") else t("ابحث: خط العرض, خط الطول", "Search: lat, lon")) })
            Button(onClick = {
                // يقبل الأرقام العربية والفاصلة العربية
                val clean = query.map { c -> when (c) { in '٠'..'٩' -> '0' + (c - '٠'); '٫' -> '.'; '،' -> ','; else -> c } }.joinToString("")
                val parts = clean.trim().split(Regex("[,\\s]+")).mapNotNull { it.toDoubleOrNull() }
                val m = map
                if (parts.size == 2 && parts[0] in -90.0..90.0 && parts[1] in -180.0..180.0 && m != null) {
                    val at = LatLng(parts[0], parts[1])
                    vm.found = at; centered = true; badQuery = false
                    m.animateCamera(CameraUpdateFactory.newLatLngZoom(at, 17.0))
                } else badQuery = true
            }) { Text(t("بحث", "Go")) }
        }
        AndroidView(factory""")



# ===== الخريطة: علامات الشذوذ المغناطيسي من قراءات المستخدم =====
_map_replace(_MS, 'doubleArrayOf(l.latitude, l.longitude, v)\n', 'doubleArrayOf(l.latitude, l.longitude, v, System.currentTimeMillis().toDouble())\n')
_map_replace(_MS, '.put(it[1]).put(it[2])) }', '.put(it[1]).put(it[2]).put(it.getOrElse(3) { 0.0 })) }')
_map_replace(_MS, 'doubleArrayOf(p.getDouble(0), p.getDouble(1), p.getDouble(2))', 'doubleArrayOf(p.getDouble(0), p.getDouble(1), p.getDouble(2), p.optDouble(3, 0.0))')
_map_replace(_MS, '    fun clearSurvey() {', r'''    var hidden by mutableStateOf(prefs.getStringSet("hidden_anomalies", emptySet())!!.toSet()); private set
    fun hideAnomaly(key: String) {
        hidden = hidden + key
        prefs.edit().putStringSet("hidden_anomalies", hidden).apply()
    }

    fun clearSurvey() {''')

_map_replace(_MS, 'private fun surveyGeoJson(', r'''/** شذوذ = فرق القراءة عن وسيط جيرانها (10 م) مقارنةً بالتشويش المعتاد في المسح كله. */
private fun anomalyGeoJson(samples: List<DoubleArray>, hidden: Set<String>, ar: Boolean): String {
    val features = JSONArray()
    fun done() = JSONObject().put("type", "FeatureCollection").put("features", features).toString()
    if (samples.size < 20) return done()
    fun meters(a: DoubleArray, b: DoubleArray): Double {
        val y = (a[0] - b[0]) * 111_320.0
        val x = (a[1] - b[1]) * 111_320.0 * kotlin.math.cos(Math.toRadians(a[0]))
        return kotlin.math.hypot(x, y)
    }
    fun median(v: List<Double>) = v.sorted()[v.size / 2]
    val residual = samples.map { s ->
        val near = samples.filter { it !== s && meters(s, it) <= 10.0 }.map { it[2] }
        if (near.size < 5) null else s[2] - median(near)
    }
    val known = residual.filterNotNull().map { kotlin.math.abs(it) }
    if (known.isEmpty()) return done()
    val noise = maxOf(median(known) * 1.4826, 1e-6)
    val kept = mutableListOf<DoubleArray>()
    samples.indices.filter { residual[it] != null }
        .sortedByDescending { kotlin.math.abs(residual[it]!!) }
        .forEach { i ->
            val s = samples[i]
            val score = kotlin.math.abs(residual[i]!!) / noise
            if (score < 4.0 || kept.any { meters(s, it) < 4.0 }) return@forEach
            kept += s
            val key = "%.5f,%.5f".format(java.util.Locale.US, s[0], s[1])
            if (key in hidden) return@forEach
            val color = if (score >= 10) "#d50000" else if (score >= 6) "#ff6d00" else "#ffd600"
            val time = s.getOrElse(3) { 0.0 }.toLong()
            val date = if (time > 0) java.text.SimpleDateFormat("yyyy-MM-dd HH:mm", java.util.Locale.US).format(java.util.Date(time)) else "-"
            val info = (if (ar) "شذوذ مغناطيسي\nالقراءة: " else "Magnetic anomaly\nReading: ") +
                "%.1f".format(java.util.Locale.US, s[2]) + (if (ar) "\nالفرق عن المحيط: " else "\nDifference: ") +
                "%+.1f".format(java.util.Locale.US, residual[i]!!) + "\n" + date
            features.put(JSONObject().put("type", "Feature")
                .put("geometry", JSONObject().put("type", "Point").put("coordinates", JSONArray().put(s[1]).put(s[0])))
                .put("properties", JSONObject().put("c", color).put("n", info).put("k", key)))
        }
    return done()
}

private fun surveyGeoJson(''')

_map_replace(_MS, '    LaunchedEffect(surveySource, vm.samples) { surveySource?.setGeoJson', '''    var anomalySource by remember { mutableStateOf<GeoJsonSource?>(null) }
    var pickedKey by remember { mutableStateOf<String?>(null) }
    val arabic = !AppLanguage.english
    LaunchedEffect(anomalySource, vm.samples, vm.hidden, arabic) {
        val list = vm.samples
        val skip = vm.hidden
        val json = kotlinx.coroutines.withContext(kotlinx.coroutines.Dispatchers.Default) { anomalyGeoJson(list, skip, arabic) }
        anomalySource?.setGeoJson(json)
    }
    LaunchedEffect(surveySource, vm.samples) { surveySource?.setGeoJson''')

_map_replace(_MS, '                    surveySource = source\n', '''                    surveySource = source
                    val marks = GeoJsonSource("anomaly")
                    style.addSource(marks)
                    style.addLayer(CircleLayer("anomaly-dots", "anomaly").withProperties(
                        PropertyFactory.circleColor(Expression.toColor(Expression.get("c"))),
                        PropertyFactory.circleRadius(11f),
                        PropertyFactory.circleStrokeColor("#000000"),
                        PropertyFactory.circleStrokeWidth(2f)
                    ))
                    anomalySource = marks
''')
_map_replace(_MS, '"arch-dots", "mines-dots", "burial-dots").firstOrNull()', '"anomaly-dots", "arch-dots", "mines-dots", "burial-dots").firstOrNull()')
_map_replace(_MS, 'if (hit != null) picked = hit.getStringProperty("n") to point\n', 'if (hit != null) { pickedKey = if (hit.hasProperty("k")) hit.getStringProperty("k") else null; picked = hit.getStringProperty("n") to point }\n')
_map_replace(_MS, 'confirmButton = { TextButton(onClick = { picked = null }) { Text(t("إغلاق", "Close")) } }\n', '''confirmButton = { TextButton(onClick = { picked = null }) { Text(t("إغلاق", "Close")) } },
            dismissButton = { pickedKey?.let { k -> TextButton(onClick = { vm.hideAnomaly(k); picked = null }) { Text(t("إخفاء العلامة", "Hide mark")) } } }
''')



# ===== الخريطة: علامات يصنّفها المستخدم بعد المعاينة (مع ملاحظة وصورة) =====
_map_replace(_MS, '    fun clearSurvey() {', r'''    var marks by mutableStateOf(loadMarks()); private set
    fun addMark(type: Int, lat: Double, lon: Double, note: String, photo: String) {
        saveMarks(marks + JSONObject().put("id", System.currentTimeMillis().toString()).put("type", type)
            .put("lat", lat).put("lon", lon).put("note", note).put("photo", photo))
    }
    fun removeMark(id: String) {
        marks.firstOrNull { it.getString("id") == id }?.optString("photo")?.takeIf { it.isNotEmpty() }?.let { java.io.File(it).delete() }
        saveMarks(marks.filter { it.getString("id") != id })
    }
    private fun saveMarks(list: List<JSONObject>) {
        marks = list
        prefs.edit().putString("user_marks", JSONArray(list).toString()).apply()
    }
    private fun loadMarks(): List<JSONObject> = runCatching {
        val a = JSONArray(prefs.getString("user_marks", "[]"))
        List(a.length()) { a.getJSONObject(it) }
    }.getOrDefault(emptyList())

    fun clearSurvey() {''')

_map_replace(_MS, 'private fun surveyGeoJson(', r'''private val MARK_TYPES = listOf(
    Triple("يحتاج فحصاً", "Needs checking", "#ffffff"),
    Triple("معلم ظاهر على السطح", "Visible surface feature", "#795548"),
    Triple("تم فحصه: حديد أو صخر", "Checked: iron or rock", "#9e9e9e"),
    Triple("قبر أو موقع أثري: لا يُمس ويُبلّغ عنه", "Grave or heritage site: do not disturb, report it", "#000000")
)

private fun marksGeoJson(marks: List<JSONObject>): String {
    val features = JSONArray()
    marks.forEach {
        features.put(JSONObject().put("type", "Feature")
            .put("geometry", JSONObject().put("type", "Point").put("coordinates", JSONArray().put(it.getDouble("lon")).put(it.getDouble("lat"))))
            .put("properties", JSONObject().put("c", MARK_TYPES[it.getInt("type")].third).put("id", it.getString("id"))))
    }
    return JSONObject().put("type", "FeatureCollection").put("features", features).toString()
}

private fun surveyGeoJson(''')

_map_replace(_MS, '    LaunchedEffect(surveySource, vm.samples) { surveySource?.setGeoJson', '''    var markSource by remember { mutableStateOf<GeoJsonSource?>(null) }
    var pickedMark by remember { mutableStateOf<String?>(null) }
    LaunchedEffect(markSource, vm.marks) { markSource?.setGeoJson(marksGeoJson(vm.marks)) }
    LaunchedEffect(surveySource, vm.samples) { surveySource?.setGeoJson''')

_map_replace(_MS, '                    anomalySource = marks\n', '''                    anomalySource = marks
                    val user = GeoJsonSource("user-marks")
                    style.addSource(user)
                    style.addLayer(CircleLayer("user-mark-dots", "user-marks").withProperties(
                        PropertyFactory.circleColor(Expression.toColor(Expression.get("c"))),
                        PropertyFactory.circleRadius(9f),
                        PropertyFactory.circleStrokeColor("#e91e63"),
                        PropertyFactory.circleStrokeWidth(3f)
                    ))
                    markSource = user
''')

_map_replace(_MS, '                m.addOnMapClickListener { point ->\n', '''                m.addOnMapClickListener { point ->
                    val mine = m.queryRenderedFeatures(m.projection.toScreenLocation(point), "user-mark-dots").firstOrNull()
                    if (mine != null) { pickedMark = mine.getStringProperty("id"); return@addOnMapClickListener true }
''')

_map_replace(_MS, '                    KINDS.forEach { (k, _) ->', '''                    var photo by remember(p) { mutableStateOf("") }
                    val context = LocalContext.current
                    val pick = rememberLauncherForActivityResult(ActivityResultContracts.GetContent()) { uri ->
                        if (uri != null) runCatching {
                            val file = java.io.File(context.filesDir, "mark_" + System.currentTimeMillis() + ".jpg")
                            context.contentResolver.openInputStream(uri)!!.use { src -> file.outputStream().use { src.copyTo(it) } }
                            photo = file.absolutePath
                        }
                    }
                    TextButton(onClick = { pick.launch("image/*") }) { Text(if (photo.isEmpty()) t("إضافة صورة", "Add photo") else t("أُضيفت الصورة ✓", "Photo added ✓")) }
                    Text(t("تصنيف المعاينة:", "Inspection mark:"))
                    MARK_TYPES.forEachIndexed { i, m ->
                        TextButton(onClick = { vm.addMark(i, p.latitude, p.longitude, note, photo); pressed = null }) { Text(t(m.first, m.second)) }
                    }
                    Text(t("نقاط أخرى:", "Other points:"))
                    KINDS.forEach { (k, _) ->''')

# النافذة صارت أطول: اجعلها قابلة للتمرير
_map_replace(_MS, '                Column {\n                    Text(t("نُسخت الإحداثيات: "', '                Column(Modifier.verticalScroll(rememberScrollState())) {\n                    Text(t("نُسخت الإحداثيات: "')
if 'import androidx.compose.foundation.verticalScroll\n' not in FILES[_MS]:
    _map_replace(_MS, 'import androidx.compose.foundation.layout.*\n', 'import androidx.compose.foundation.layout.*\nimport androidx.compose.foundation.verticalScroll\n')

_map_replace(_MS, '    picked?.let { (title, at) ->\n', '''    vm.marks.firstOrNull { it.getString("id") == pickedMark }?.let { mark ->
        val type = MARK_TYPES[mark.getInt("type")]
        val image = remember(pickedMark) {
            android.graphics.BitmapFactory.decodeFile(mark.optString("photo"), android.graphics.BitmapFactory.Options().apply { inSampleSize = 4 })?.asImageBitmap()
        }
        AlertDialog(
            onDismissRequest = { pickedMark = null },
            title = { Text(t(type.first, type.second)) },
            text = {
                Column(Modifier.verticalScroll(rememberScrollState())) {
                    Text("%.6f, %.6f".format(java.util.Locale.US, mark.getDouble("lat"), mark.getDouble("lon")))
                    if (mark.optString("note").isNotEmpty()) Text(mark.optString("note"))
                    image?.let { androidx.compose.foundation.Image(it, null, Modifier.fillMaxWidth().heightIn(max = 240.dp)) }
                }
            },
            confirmButton = { TextButton(onClick = { pickedMark = null }) { Text(t("إغلاق", "Close")) } },
            dismissButton = { TextButton(onClick = { vm.removeMark(mark.getString("id")); pickedMark = null }) { Text(t("حذف", "Delete")) } }
        )
    }
    picked?.let { (title, at) ->
''')
_map_replace(_MS, 'import androidx.compose.runtime.*\n', 'import androidx.compose.runtime.*\nimport androidx.compose.ui.graphics.asImageBitmap\n')



# ===== الخريطة: زر «دليل الألوان» (لائحة تظهر وتختفي) =====
_map_replace(_MS, '        AndroidView(factory', '''        var legendOpen by remember { mutableStateOf(false) }
        TextButton(onClick = { legendOpen = !legendOpen }) { Text(t("🎨 دليل الألوان", "🎨 Color guide")) }
        if (legendOpen) AlertDialog(
            onDismissRequest = { legendOpen = false },
            title = { Text(t("دليل الألوان", "Color guide")) },
            text = {
                Column(Modifier.verticalScroll(rememberScrollState())) {
                    Text(t("الألوان مؤشرات للمعاينة فقط، ولا تعني وجود دفائن أو قبور.", "Colours are only hints for inspection. They do not mean treasure or graves."))
                    LegendTitle(t("شذوذ قياساتك (دوائر بحد أسود)", "Your anomalies (black ring)"))
                    LegendRow("#ffd600", t("ملحوظ", "Noticeable"))
                    LegendRow("#ff6d00", t("قوي", "Strong"))
                    LegendRow("#d50000", t("قوي جداً (قد يكون حديداً)", "Very strong (may be iron)"))
                    LegendTitle(t("نقاط المسح الصغيرة", "Small survey dots"))
                    LegendRow("#1e88e5", t("أقل من المعتاد", "Below usual"))
                    LegendRow("#43a047", t("قريب من المعتاد", "Near usual"))
                    LegendRow("#e53935", t("أعلى من المعتاد", "Above usual"))
                    LegendTitle(t("رادار Sentinel-1 (قوة صدى السطح)", "Sentinel-1 radar (surface echo)"))
                    LegendRow("#1a40a6", t("ضعيف: ماء أو أرض ملساء", "Weak: water or smooth ground"))
                    LegendRow("#26a64d", t("متوسط: تربة ونبات", "Medium: soil, plants"))
                    LegendRow("#f2d933", t("أقوى: أرض خشنة", "Stronger: rough ground"))
                    LegendRow("#d91a1a", t("قوي: مبانٍ أو معادن أو صخور", "Strong: buildings, metal, rock"))
                    LegendTitle(t("علاماتك (حد وردي)", "Your marks (pink ring)"))
                    MARK_TYPES.forEach { LegendRow(it.third, t(it.first, it.second)) }
                    LegendTitle(t("أماكن مسجلة في الخرائط", "Places recorded on maps"))
                    LegendRow("#00e5ff", t("مدافن", "Burials"))
                    LegendRow("#8e24aa", t("مواقع أثرية", "Archaeological sites"))
                    LegendRow("#ff8f00", t("مناجم", "Mines"))
                }
            },
            confirmButton = { TextButton(onClick = { legendOpen = false }) { Text(t("إغلاق", "Close")) } }
        )
        AndroidView(factory''')

_map_replace(_MS, 'private fun surveyGeoJson(', '''@Composable
private fun LegendTitle(text: String) {
    Text(text, style = MaterialTheme.typography.titleSmall, modifier = Modifier.padding(top = 12.dp, bottom = 4.dp))
}

@Composable
private fun LegendRow(hex: String, label: String) {
    Row(Modifier.padding(vertical = 2.dp), horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = androidx.compose.ui.Alignment.CenterVertically) {
        androidx.compose.foundation.Canvas(Modifier.size(16.dp)) {
            drawCircle(androidx.compose.ui.graphics.Color(android.graphics.Color.parseColor(hex)))
            drawCircle(androidx.compose.ui.graphics.Color.Gray, style = androidx.compose.ui.graphics.drawscope.Stroke(1.dp.toPx()))
        }
        Text(label)
    }
}

private fun surveyGeoJson(''')



# ===== الخريطة: MapTiler للخريطة الأساسية والطبوغرافية (المفتاح في الخادم) =====
_MLAYERS = "app/src/main/java/io/mycompany/gradiometer/map/MapLayers.kt"
_map_replace(_MLAYERS, '''        tileUrl = "https://a.tile.opentopomap.org/{z}/{x}/{y}.png",''', '''        serverKey = "maptiler-topo",''')
_map_replace(_MLAYERS, 'Map data © OpenStreetMap contributors, SRTM | Map style © OpenTopoMap (CC-BY-SA)', '© MapTiler © OpenStreetMap contributors')
_map_replace(_MLAYERS, 'خطوط كنتورية (OpenTopoMap)', 'خطوط كنتورية (MapTiler)')
_map_replace(_MLAYERS, 'with contours (OpenTopoMap)', 'with contours (MapTiler)')

_map_replace(_MS, '    LaunchedEffect(map, rasterOn) {\n', '''    var mapTiler by remember { mutableStateOf(false) }
    LaunchedEffect(map) {
        val m = map ?: return@LaunchedEffect
        val link = serverSessionPath(ctx, "maptiler-base")
        if (link.isEmpty()) return@LaunchedEffect
        val (code, body) = io.mycompany.gradiometer.net.ServerBases.get(link, setOf(200))
        val tiles = (if (code == 200 && body != null) runCatching { JSONObject(body).getString("tiles") }.getOrNull() else null)
            ?: return@LaunchedEffect
        m.getStyle { style ->
            if (style.getSource("maptiler-base") == null) {
                val set = org.maplibre.android.style.sources.TileSet("2.2.0", tiles)
                set.setMaxZoom(19f)
                style.addSource(org.maplibre.android.style.sources.RasterSource("maptiler-base", set, 256))
                style.removeLayer("osm")
                style.addLayerAt(org.maplibre.android.style.layers.RasterLayer("osm", "maptiler-base"), 0)
                mapTiler = true
            }
        }
    }
    LaunchedEffect(map, rasterOn) {
''')
_map_replace(_MS, 'Text("© OpenStreetMap contributors, OpenSeaMap', 'Text((if (mapTiler) "© MapTiler " else "") + "© OpenStreetMap contributors, OpenSeaMap')




# ===== الدفع: الاتصال بالبلوتوث مجاني، والدفع لطبقات الخرائط فقط (اشتراك سنوي) =====
_STORE = "app/src/main/java/io/mycompany/gradiometer/billing/PurchaseStore.kt"
_map_replace(_STORE, 'get() = !RemoteConfigManager.isPaymentEnabled.value || prefs.getBoolean(KEY_UNLOCKED, false)', 'get() = true // الاتصال بالجهاز مجاني')

_map_replace(_MS, 'io.mycompany.gradiometer.net.ServerBases.get(link, setOf(200))\n            val tiles', 'io.mycompany.gradiometer.net.ServerBases.get(link, setOf(200, 402))\n            if (code == 402) {\n                rasterOn = rasterOn - d.id\n                mapsPaywall = true\n                continue\n            }\n            val tiles')
_map_replace(_MS, '    LaunchedEffect(map, rasterOn) {\n', '''    var mapsPaywall by remember { mutableStateOf(false) }
    val payScope = rememberCoroutineScope()
    if (mapsPaywall) AlertDialog(
        onDismissRequest = { mapsPaywall = false },
        title = { Text(t("اشتراك الخرائط السنوي", "Yearly maps pass")) },
        text = { Text(t("يفتح صور الأقمار والتضاريس وNDVI وBSI والرادار لمدة سنة. الدفع بالعملات الرقمية، والسعر يظهر في صفحة الدفع. بعد تأكيد الدفع أعد تشغيل الطبقة. هذه الطبقات لا تكشف الدفائن.",
            "Unlocks satellite, hillshade, NDVI, BSI and radar layers for one year. Crypto payment; the price is shown on the payment page. After confirmation, switch the layer on again. These layers do not detect buried items.")) },
        confirmButton = { TextButton(onClick = {
            payScope.launch {
                val url = createMapsInvoice(ctx)
                if (url == null) android.widget.Toast.makeText(ctx, t("تعذّر فتح صفحة الدفع", "Could not open the payment page"), android.widget.Toast.LENGTH_LONG).show()
                else runCatching { ctx.startActivity(android.content.Intent(android.content.Intent.ACTION_VIEW, android.net.Uri.parse(url))) }
                mapsPaywall = false
            }
        }) { Text(t("ادفع الآن", "Pay now")) } },
        dismissButton = { TextButton(onClick = { mapsPaywall = false }) { Text(t("لاحقاً", "Later")) } }
    )
    LaunchedEffect(map, rasterOn) {
''')

_map_replace(_MS, 'private fun surveyGeoJson(', '''private suspend fun createMapsInvoice(ctx: Context): String? = kotlinx.coroutines.withContext(kotlinx.coroutines.Dispatchers.IO) {
    val id = android.provider.Settings.Secure.getString(ctx.contentResolver, android.provider.Settings.Secure.ANDROID_ID) ?: return@withContext null
    val body = JSONObject().put("deviceId", id)
        .put("packageName", io.mycompany.gradiometer.billing.BillingConfig.PACKAGE_NAME)
        .put("packId", "maps_year").toString()
    io.mycompany.gradiometer.net.ServerBases.ALL.firstNotNullOfOrNull { base ->
        runCatching {
            val c = java.net.URL(base + "/api/nowpayments/create-invoice").openConnection() as java.net.HttpURLConnection
            try {
                c.requestMethod = "POST"
                c.connectTimeout = 12_000
                c.readTimeout = 60_000
                c.doOutput = true
                c.setRequestProperty("Content-Type", "application/json")
                c.outputStream.use { it.write(body.toByteArray()) }
                if (c.responseCode != 200) null
                else JSONObject(c.inputStream.bufferedReader().use { it.readText() }).optString("invoice_url").ifBlank { null }
            } finally { c.disconnect() }
        }.getOrNull()
    }
}

private fun surveyGeoJson(''')
for _imp in ['import androidx.compose.runtime.*\n', 'import kotlinx.coroutines.launch\n']:
    pass
if 'import kotlinx.coroutines.launch\n' not in FILES[_MS]:
    _map_replace(_MS, 'import androidx.compose.runtime.*\n', 'import androidx.compose.runtime.*\nimport kotlinx.coroutines.launch\n')


# ============================================================
# الخرائط: تنبيه الاشتراك أعلى قائمة الطبقات + نص نافذة الدفع
# ============================================================
_map_replace(_MS, 'Column(Modifier.verticalScroll(rememberScrollState())) {\n                        layer(t("معادن معروفة"',
    'Column(Modifier.verticalScroll(rememberScrollState())) {\n'
    '                        Text(t("صور الأقمار والتضاريس (Esri) وNDVI وBSI والرادار مدفوعة وتتطلب اشتراكاً سنوياً. بقية الطبقات مجانية.",\n'
    '                            "Satellite and hillshade (Esri), NDVI, BSI and radar are paid layers that need a yearly pass. Other layers are free."),\n'
    '                            style = MaterialTheme.typography.bodyMedium,\n'
    '                            color = MaterialTheme.colorScheme.primary,\n'
    '                            modifier = Modifier.padding(bottom = 8.dp))\n'
    '                        layer(t("معادن معروفة"')
_map_replace(_MS, 'هذه الطبقات لا تكشف الدفائن.', 'تساعدك على اختيار أماكن المسح برصد آثار سطحية قد تستحق الفحص، ولا ترى ما تحت الأرض.')
_map_replace(_MS, 'These layers do not detect buried items.', 'They help you choose where to survey by showing surface traces worth checking; they do not see underground.')


# رادار بموجات طويلة (L-band) ضمن الطبقات المدفوعة
_ML = "app/src/main/java/io/mycompany/gradiometer/map/MapLayers.kt"
_map_replace(_ML, '    RasterLayerDef(\n        id = "topo",',
    '    RasterLayerDef(\n'
    '        id = "lband",\n'
    '        titleAr = "رادار بموجات طويلة (ALOS PALSAR)", titleEn = "Long-wave radar (ALOS PALSAR L-band)",\n'
    '        noteAr = "صورة عام 2020 بدقة 25 متراً. قد يُظهر في الرمال الجافة جداً مجاري قديمة قريبة من السطح. لا يكشف القبور",\n'
    '        noteEn = "2020 image, 25 m. In very dry sand it may show old channels near the surface. It does not detect graves",\n'
    '        color = Color(0xFF6A1B9A),\n'
    '        serverKey = "lband", maxZoom = 14f, opacity = 0.75f, aboveId = "sat",\n'
    '        attribution = "ALOS PALSAR © JAXA"\n'
    '    ),\n'
    '    RasterLayerDef(\n        id = "topo",')
_map_replace(_MS, 'وNDVI وBSI والرادار مدفوعة', 'وNDVI وBSI والرادار (بنوعيه) مدفوعة')
_map_replace(_MS, 'NDVI, BSI and radar are paid', 'NDVI, BSI and both radar layers are paid')


# لائحة الاشتراك أعلى الخريطة + أقفال الطبقات المدفوعة
_map_replace(_MS, '    Column(modifier.fillMaxSize()) {\n        Column(Modifier.padding(horizontal = 12.dp, vertical = 4.dp)) {\n',
    '    var pass by remember { mutableStateOf<MapsPass?>(null) }\n'
    '    var passTick by remember { mutableStateOf(0) }\n'
    '    androidx.lifecycle.compose.LifecycleResumeEffect(Unit) { passTick++; onPauseOrDispose { } }\n'
    '    LaunchedEffect(passTick) { fetchMapsPass(ctx)?.let { pass = it } }\n'
    '    val mapsLocked = pass?.let { it.paid && !it.active } == true\n'
    '    Column(modifier.fillMaxSize()) {\n'
    '        MapsPassCard(pass, onPay = { mapsPaywall = true }, onRefresh = { passTick++ })\n'
    '        Column(Modifier.padding(horizontal = 12.dp, vertical = 4.dp)) {\n')

# التنبيه داخل قائمة الطبقات يظهر فقط عندما تكون مقفلة
_map_replace(_MS, '                        Text(t("صور الأقمار والتضاريس (Esri)', '                        if (mapsLocked) Text(t("صور الأقمار والتضاريس (Esri)')

_map_replace(_MS, 't(d.titleAr, d.titleEn) + if (paid) t("  (مدفوعة)", "  (paid)") else "",',
    '(if (mapsLocked && d.serverKey in PASS_KEYS) "\\uD83D\\uDD12 " else "") + t(d.titleAr, d.titleEn) + if (paid) t("  (مدفوعة)", "  (paid)") else "",')
_map_replace(_MS, 'if (on && paid && !paidLayersUnlocked(ctx)) {',
    'if (on && mapsLocked && d.serverKey in PASS_KEYS) {\n'
    '                                    layersOpen = false\n'
    '                                    mapsPaywall = true\n'
    '                                } else if (on && paid && !paidLayersUnlocked(ctx)) {')

FILES[_MS] += '''
private val PASS_KEYS = setOf("esri-sat", "esri-hill", "ndvi", "bsi", "radar", "lband")

private data class MapsPass(val paid: Boolean, val active: Boolean, val expiresAt: Long, val priceUsd: Double)

@SuppressLint("HardwareIds")
private fun passDeviceId(ctx: Context): String =
    android.provider.Settings.Secure.getString(ctx.contentResolver, android.provider.Settings.Secure.ANDROID_ID).orEmpty()

private suspend fun fetchMapsPass(ctx: Context): MapsPass? {
    val path = "/api/maps/status?deviceId=" + java.net.URLEncoder.encode(passDeviceId(ctx), "UTF-8") +
        "&pkg=" + io.mycompany.gradiometer.billing.BillingConfig.PACKAGE_NAME
    val (code, body) = io.mycompany.gradiometer.net.ServerBases.get(path, setOf(200))
    if (code != 200 || body == null) return null
    return runCatching {
        val j = JSONObject(body)
        MapsPass(j.getBoolean("paid"), j.getBoolean("active"), j.getLong("expiresAt"), j.getDouble("priceUsd"))
    }.getOrNull()
}

@Composable
private fun MapsPassCard(pass: MapsPass?, onPay: () -> Unit, onRefresh: () -> Unit) {
    var open by remember { mutableStateOf(false) }
    val ctx = LocalContext.current
    androidx.compose.material3.Card(Modifier.fillMaxWidth().padding(horizontal = 12.dp, vertical = 4.dp)) {
        Column(Modifier.padding(horizontal = 12.dp)) {
            val state = when {
                pass == null -> t("جارٍ الفحص…", "Checking…")
                pass.active -> t("✅ مفعّل", "✅ Active")
                pass.paid -> t("🔒 غير مفعّل", "🔒 Not active")
                else -> t("مجاني حالياً", "Free for now")
            }
            TextButton(onClick = { open = !open }, modifier = Modifier.fillMaxWidth()) {
                Text(t("اشتراك الخرائط: ", "Maps pass: ") + state + if (open) "  ▲" else "  ▼")
            }
            if (open) {
                if (pass != null && pass.active) Text(t("ينتهي في: ", "Expires: ") +
                    java.text.SimpleDateFormat("yyyy-MM-dd", java.util.Locale.US).format(java.util.Date(pass.expiresAt)))
                if (pass != null && pass.paid && !pass.active) {
                    Text(t("السعر السنوي: ", "Yearly price: ") + "%.0f$".format(pass.priceUsd))
                    TextButton(onClick = onPay) { Text(t("اشترك الآن", "Subscribe")) }
                }
                TextButton(onClick = onRefresh) { Text(t("تحقق من التفعيل", "Check activation")) }
                androidx.compose.foundation.text.selection.SelectionContainer {
                    Text(t("معرّف الجهاز: ", "Device ID: ") + passDeviceId(ctx), style = MaterialTheme.typography.labelSmall)
                }
            }
        }
    }
}
'''


# الخريطة: نص مشجع في اشتراك الخرائط + متوسط قراءات GPS عند الوقوف
_map_replace(_MS, '                    Text(t("السعر السنوي: ", "Yearly price: ")',
    '                    Text(t("🛰️ خطّط لمسحك من السماء ونفّذه على الأرض!\\n• 🗺️ صور أقمار صناعية لرؤية المنطقة من الأعلى\\n• ⛰️ تضاريس تُظهر التلال والوديان\\n• 🌱 طبقات NDVI وBSI لملاحظة اختلاف النبات والتربة\\n• 📡 صور رادار لسطح الأرض\\n🔓 فعّل اشتراك الخرائط وابدأ استكشافك!",\n'
    '                        "🛰️ Plan your survey from the sky, carry it out on the ground!\\n• 🗺️ Satellite imagery to see the area from above\\n• ⛰️ Terrain that shows hills and valleys\\n• 🌱 NDVI and BSI layers to spot differences in vegetation and soil\\n• 📡 Radar images of the ground surface\\n🔓 Activate the maps pass and start exploring!"))\n'
    '                    Text(t("السعر السنوي: ", "Yearly price: ")')

_map_replace(_MS, '    private var listening = false\n', '''    private var listening = false

    // متوسط قراءات GPS أثناء الوقوف (يُصفَّر عند الحركة أو انقطاع الإشارة)
    private val fixes = ArrayList<Location>()
    var average by mutableStateOf<Pair<Double, Double>?>(null); private set
    var averageCount by mutableStateOf(0); private set

    private fun addFix(l: Location) {
        if (l.provider != LocationManager.GPS_PROVIDER) return
        val last = fixes.lastOrNull()
        val mean = average
        val stale = last != null && l.elapsedRealtimeNanos - last.elapsedRealtimeNanos > 10_000_000_000L
        val moved = (l.hasSpeed() && l.speed > 0.7f) || (mean != null &&
            distance(mean.first, mean.second, l.latitude, l.longitude) > maxOf(8f, l.accuracy))
        if (stale || moved || l.accuracy > 30f) fixes.clear()
        if (l.accuracy <= 30f) fixes.add(l)
        if (fixes.size > 30) fixes.removeAt(0)
        average = if (fixes.isEmpty()) null else fixes.map { it.latitude }.average() to fixes.map { it.longitude }.average()
        averageCount = fixes.size
    }

    /** المتوسط إن توفرت 5 قراءات حديثة على الأقل، وإلا الموقع الحالي. */
    fun bestPosition(l: Location): Pair<Double, Double> {
        val mean = average
        val last = fixes.lastOrNull()
        val fresh = last != null && android.os.SystemClock.elapsedRealtimeNanos() - last.elapsedRealtimeNanos < 10_000_000_000L
        return if (mean != null && fresh && averageCount >= 5) mean else l.latitude to l.longitude
    }
''')

_map_replace(_MS, '            location = l\n', '            location = l\n            addFix(l)\n')

_map_replace(_MS, '            val goal = vm.target\n', '''            if (vm.averageCount >= 5) Text(t("✅ متوسط ", "✅ Average of ") + vm.averageCount + t(" قراءة (يُستخدم عند «حفظ موقعي»)", " readings (used by Save here)"))
            val goal = vm.target
''')

_map_replace(_MS, 'here?.let { pressed = LatLng(it.latitude, it.longitude) }',
    'here?.let { val best = vm.bestPosition(it); pressed = LatLng(best.first, best.second) }')


# الخريطة: نقطة البداية وحدود منطقة المسح + حفظ الشذوذ القوي للرجوع إليه
_map_replace(_MS, '    LaunchedEffect(map, here, vm.points, vm.track, vm.target, vm.trawl.hauls, vm.trawl.follow, vm.found) {\n',
    '    LaunchedEffect(map, here, vm.points, vm.track, vm.target, vm.trawl.hauls, vm.trawl.follow, vm.found, vm.samples) {\n')

_map_replace(_MS, '        if (vm.track.size > 1) m.addPolyline(', '''        // قراءات المسح محفوظة، فتبقى نقطة البداية وحدود المنطقة بعد إغلاق التطبيق
        vm.samples.firstOrNull()?.let { first ->
            m.addMarker(MarkerOptions().position(LatLng(first[0], first[1])).title(t("بداية المسح", "Survey start"))
                .snippet("%.6f, %.6f".format(java.util.Locale.US, first[0], first[1])))
            val south = vm.samples.minOf { it[0] }
            val north = vm.samples.maxOf { it[0] }
            val west = vm.samples.minOf { it[1] }
            val east = vm.samples.maxOf { it[1] }
            if (north > south && east > west) m.addPolyline(PolylineOptions()
                .add(LatLng(south, west), LatLng(north, west), LatLng(north, east), LatLng(south, east), LatLng(south, west))
                .color(android.graphics.Color.MAGENTA).width(3f))
        }
        if (vm.track.size > 1) m.addPolyline(''')

_map_replace(_MS, 'dismissButton = { pickedKey?.let { k -> TextButton(onClick = { vm.hideAnomaly(k); picked = null }) { Text(t("إخفاء العلامة", "Hide mark")) } } }',
    'dismissButton = { pickedKey?.let { k -> Row {\n'
    '                TextButton(onClick = { val c = k.split(","); vm.add("suspect", c[0].toDouble(), c[1].toDouble()); picked = null }) { Text(t("حفظ للرجوع إليها", "Save to return")) }\n'
    '                TextButton(onClick = { vm.hideAnomaly(k); picked = null }) { Text(t("إخفاء العلامة", "Hide mark")) }\n'
    '            } } }')


# ===== مساعد الشرح: تبويب «المساعد» يسأل الخادم /api/gradiometer/help =====
FILES["app/src/main/java/io/mycompany/gradiometer/assistant/HelpAssistant.kt"] = r'''package io.mycompany.gradiometer.assistant

import android.app.Activity
import android.content.Context
import android.content.ContextWrapper
import android.graphics.Bitmap
import android.graphics.Canvas
import android.os.Handler
import android.os.Looper
import android.provider.Settings
import android.util.Base64
import android.view.PixelCopy
import androidx.compose.ui.Alignment
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.text.selection.SelectionContainer
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import io.mycompany.gradiometer.billing.BillingConfig
import io.mycompany.gradiometer.i18n.AppLanguage
import io.mycompany.gradiometer.net.ServerBases
import java.net.HttpURLConnection
import java.net.URL
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import org.json.JSONArray
import org.json.JSONObject

private fun t(ar: String, en: String) = if (AppLanguage.english) en else ar

/** ما تنشره شاشة الخريطة للمساعد: لقطة الخريطة (سطحها لا يظهر في لقطة النافذة) وحالتها. */
object HelpCapture {
    var mapShot: (((Bitmap, Int, Int) -> Unit) -> Unit)? = null
    var mapState: String = ""
}

private fun findActivity(c: Context): Activity? = when (c) {
    is Activity -> c
    is ContextWrapper -> findActivity(c.baseContext)
    else -> null
}

/** لقطة لشاشة التطبيق فقط (لا شريط النظام ولا التطبيقات الأخرى). تُستدعى قبل فتح نافذة المساعد. */
fun captureScreen(context: Context, done: (Bitmap?) -> Unit) {
    val window = findActivity(context)?.window
    val view = window?.decorView
    if (window == null || view == null || view.width <= 0 || view.height <= 0) return done(null)
    val shot = Bitmap.createBitmap(view.width, view.height, Bitmap.Config.ARGB_8888)
    fun finish() {
        val top = view.rootWindowInsets?.systemWindowInsetTop ?: 0
        val cut = if (top in 1 until shot.height) Bitmap.createBitmap(shot, 0, top, shot.width, shot.height - top) else shot
        val k = minOf(1f, 1200f / maxOf(cut.width, cut.height))
        done(Bitmap.createScaledBitmap(cut, (cut.width * k).toInt(), (cut.height * k).toInt(), true))
    }
    runCatching {
        PixelCopy.request(window, shot, { result ->
            val map = HelpCapture.mapShot
            if (result != PixelCopy.SUCCESS) done(null)
            else if (map == null) finish()
            else map { picture, x, y -> Canvas(shot).drawBitmap(picture, x.toFloat(), y.toFloat(), null); finish() }
        }, Handler(Looper.getMainLooper()))
    }.onFailure { done(null) }
}

private fun jpeg(b: Bitmap): String {
    val out = java.io.ByteArrayOutputStream()
    b.compress(Bitmap.CompressFormat.JPEG, 70, out)
    return Base64.encodeToString(out.toByteArray(), Base64.NO_WRAP)
}

private fun send(body: String): Pair<Int, String> {
    var last = -1 to ""
    for (base in ServerBases.ALL) {
        last = runCatching {
            val c = URL(base + "/api/gradiometer/help").openConnection() as HttpURLConnection
            try {
                c.requestMethod = "POST"
                c.connectTimeout = 15_000
                c.readTimeout = 90_000
                c.doOutput = true
                c.setRequestProperty("Content-Type", "application/json; charset=utf-8")
                c.outputStream.use { it.write(body.toByteArray(Charsets.UTF_8)) }
                val code = c.responseCode
                val stream = if (code in 200..299) c.inputStream else c.errorStream
                code to (stream?.bufferedReader()?.use { it.readText() } ?: "")
            } finally {
                c.disconnect()
            }
        }.getOrDefault(-1 to "")
        if (last.first in 200..299 || last.first == 429 || last.first == 400) break
    }
    return last
}

@Composable
fun HelpAssistantDialog(screenshot: Bitmap?, state: String, onClose: () -> Unit) {
    val ctx0 = LocalContext.current
    val prefs = remember { ctx0.getSharedPreferences("help_assistant", Context.MODE_PRIVATE) }
    var attach by remember { mutableStateOf(prefs.getBoolean("see_screen", false)) }
    var decided by remember { mutableStateOf(prefs.contains("see_screen")) }
    fun setSee(value: Boolean) {
        attach = value
        decided = true
        prefs.edit().putBoolean("see_screen", value).apply()
    }
    val ctx = LocalContext.current
    val scope = rememberCoroutineScope()
    var chat by remember { mutableStateOf<List<Pair<String, String>>>(emptyList()) }
    var input by remember { mutableStateOf("") }
    var busy by remember { mutableStateOf(false) }
    var error by remember { mutableStateOf<String?>(null) }

    fun ask() {
        val question = input.trim()
        if (question.isEmpty() || busy) return
        val history = chat + ("user" to question)
        chat = history
        input = ""
        busy = true
        error = null
        scope.launch {
            val arr = JSONArray()
            history.takeLast(6).forEach { arr.put(JSONObject().put("role", it.first).put("content", it.second)) }
            @Suppress("HardwareIds")
            val id = Settings.Secure.getString(ctx.contentResolver, Settings.Secure.ANDROID_ID).orEmpty()
            val body = JSONObject().put("deviceId", id).put("pkg", BillingConfig.PACKAGE_NAME)
                .put("lang", if (AppLanguage.english) "en" else "ar").put("messages", arr).put("context", state)
                .apply { if (attach && screenshot != null) put("image", withContext(Dispatchers.Default) { jpeg(screenshot) }) }.toString()
            val (code, text) = withContext(Dispatchers.IO) { send(body) }
            val reply = if (code in 200..299) runCatching { JSONObject(text).optString("reply") }.getOrDefault("") else ""
            if (reply.isNotBlank()) {
                chat = history + ("assistant" to reply)
            } else {
                chat = history.dropLast(1)
                input = question
                error = if (code == 429 && "DAILY_LIMIT" in text) t("انتهى حد الأسئلة لهذا اليوم، حاول غداً.", "Daily question limit reached, try tomorrow.")
                    else if (code == 429) t("انتظر دقيقة ثم أعد المحاولة.", "Wait a minute and try again.")
                    else t("تعذر الاتصال بالمساعد، حاول لاحقاً.", "Could not reach the assistant, try later.")
            }
            busy = false
        }
    }

    AlertDialog(
        onDismissRequest = onClose,
        title = { Text(t("💬 المساعد", "💬 Assistant")) },
        text = {
            Column {
                val scroll = rememberScrollState()
                LaunchedEffect(chat.size) { scroll.animateScrollTo(scroll.maxValue) }
                Column(Modifier.weight(1f, fill = false).heightIn(max = 320.dp).verticalScroll(scroll)) {
                    if (chat.isEmpty()) Text(t("اسألني عن الخرائط أو أي شاشة في التطبيق.", "Ask me about the maps or any screen in the app."))
                    SelectionContainer {
                        Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                            chat.forEach { (role, msg) -> Text((if (role == "user") "👤 " else "🤖 ") + msg) }
                        }
                    }
                }
                if (busy) LinearProgressIndicator(Modifier.fillMaxWidth().padding(vertical = 6.dp))
                error?.let { Text(it, color = MaterialTheme.colorScheme.error) }
                if (!decided) {
                    Text(t("👁 هل تسمح للمساعد برؤية شاشة التطبيق؟ تُرسل صورتها مع أسئلتك إلى مزود الذكاء الاصطناعي، وقد تظهر فيها إحداثياتك.",
                        "👁 Allow the assistant to see the app screen? A picture of it is sent with your questions to the AI provider and may show your coordinates."),
                        style = MaterialTheme.typography.bodySmall)
                    Row {
                        TextButton(onClick = { setSee(true) }) { Text(t("موافق", "Allow")) }
                        TextButton(onClick = { setSee(false) }) { Text(t("لا", "No")) }
                    }
                } else Row(verticalAlignment = Alignment.CenterVertically) {
                    Checkbox(checked = attach, onCheckedChange = { setSee(it) })
                    Text(t("👁 المساعد يرى شاشتي", "👁 The assistant sees my screen"), style = MaterialTheme.typography.bodySmall)
                }
                OutlinedTextField(value = input, onValueChange = { input = it.take(1000) }, modifier = Modifier.fillMaxWidth(),
                    maxLines = 3, label = { Text(t("سؤالك", "Your question")) })
            }
        },
        confirmButton = { TextButton(onClick = { ask() }, enabled = !busy && input.isNotBlank()) { Text(t("إرسال", "Send")) } },
        dismissButton = { TextButton(onClick = onClose) { Text(t("إغلاق", "Close")) } }
    )
}
'''

_map_replace(_MAP_MAIN, '                        ScrollableTabRow(selectedTabIndex = tab, edgePadding = 0.dp) {\n',
    '                        ScrollableTabRow(selectedTabIndex = tab, edgePadding = 0.dp) {\n'
    '                            Tab(selected = false, onClick = openHelp,\n'
    '                                text = { Text(if (io.mycompany.gradiometer.i18n.AppLanguage.english) "💬 Help" else "💬 المساعد", fontSize = 12.sp) })\n')


# المساعد: لقطة الشاشة وحالة التطبيق، وزر في الفحص النهائي
_map_replace(_MAP_MAIN, '                        if (tab != 4) {\n', '''                        var helpOpen by remember { mutableStateOf(false) }
                        var helpShot by remember { mutableStateOf<android.graphics.Bitmap?>(null) }
                        val helpContext = androidx.compose.ui.platform.LocalContext.current
                        val openHelp: () -> Unit = {
                            io.mycompany.gradiometer.assistant.captureScreen(helpContext) { helpShot = it; helpOpen = true }
                        }
                        if (helpOpen) {
                            val gps = (helpContext.getSystemService(android.content.Context.LOCATION_SERVICE) as android.location.LocationManager)
                                .isProviderEnabled(android.location.LocationManager.GPS_PROVIDER)
                            val state = "screen=" + TAB_TITLES.getOrElse(tab) { "" }.replace("\\n", " ") +
                                "; device=" + ui.connection.toString().take(60) + "; samplesPerSecond=" + ui.samplesPerSecond +
                                "; sensorChannels=" + (ui.recent.lastOrNull()?.values?.size ?: 0) + "; phoneGpsOn=" + gps +
                                (if (tab == 7) "; " + io.mycompany.gradiometer.assistant.HelpCapture.mapState else "")
                            io.mycompany.gradiometer.assistant.HelpAssistantDialog(helpShot, state) { helpOpen = false; helpShot = null }
                        }
                        if (tab != 4) {
''')

_map_replace(_MAP_MAIN, '                        if (tab < 4) ConnectionStrip(ui.connection, ui.samplesPerSecond)\n                        }\n',
    '                        if (tab < 4) ConnectionStrip(ui.connection, ui.samplesPerSecond)\n'
    '                        } else androidx.compose.material3.TextButton(onClick = openHelp) {\n'
    '                            Text(if (io.mycompany.gradiometer.i18n.AppLanguage.english) "💬 Help" else "💬 المساعد")\n'
    '                        }\n')

_map_replace(_MS, '    val mapsLocked = pass?.let { it.paid && !it.active } == true\n', '''    val mapsLocked = pass?.let { it.paid && !it.active } == true
    SideEffect {
        io.mycompany.gradiometer.assistant.HelpCapture.mapState =
            "mapLayersOn=" + rasterOn.joinToString(",") + "; mapsLocked=" + mapsLocked +
            "; gpsAccuracyMeters=" + (vm.location?.accuracy?.toInt() ?: -1) + "; surveyPoints=" + vm.samples.size
    }
    DisposableEffect(map) {
        val m = map
        if (m != null) io.mycompany.gradiometer.assistant.HelpCapture.mapShot = { done ->
            m.snapshot { picture ->
                val at = IntArray(2)
                mapView.getLocationInWindow(at)
                done(picture, at[0], at[1])
            }
        }
        onDispose { io.mycompany.gradiometer.assistant.HelpCapture.mapShot = null }
    }
''')


# المساعد يعرف آخر الشاشات التي تنقّل بينها المستخدم
_map_replace(_MAP_MAIN, '                        var helpOpen by remember { mutableStateOf(false) }\n',
    '                        var visited by remember { mutableStateOf(listOf<Int>()) }\n'
    '                        androidx.compose.runtime.LaunchedEffect(tab) { visited = (visited + tab).takeLast(6) }\n'
    '                        var helpOpen by remember { mutableStateOf(false) }\n')

_map_replace(_MAP_MAIN, '"; device=" + ui.connection', '"; recentScreens=" + visited.joinToString(" > ") { TAB_TITLES.getOrElse(it) { "" }.substringBefore("\\n") } +\n                                "; device=" + ui.connection')


# تكبير صفحة الخريطة: زر يخفي ما فوق الخريطة (والشريط العلوي) وزر الرجوع يعيدها
_map_replace(_MS, '    Column(modifier.fillMaxSize()) {\n        MapsPassCard(',
    '    androidx.activity.compose.BackHandler(enabled = MapFull.on) { MapFull.on = false }\n'
    '    DisposableEffect(Unit) { onDispose { MapFull.on = false } }\n'
    '    Column(modifier.fillMaxSize()) {\n'
    '        // يُطوى بدل أن يُحذف حتى لا تضيع حالة الأزرار والبحث\n'
    '        Column(if (MapFull.on) Modifier.height(0.dp).clipToBounds() else Modifier) {\n'
    '        MapsPassCard(')

_map_replace(_MS, '        AndroidView(factory = { mapView }, modifier = Modifier.weight(1f).fillMaxWidth())\n',
    '        }\n'
    '        AndroidView(factory = { mapView }, modifier = Modifier.weight(1f).fillMaxWidth())\n')

_map_replace(_MS, '            Button(onClick = { here?.let { val best = vm.bestPosition(it);',
    '            Button(onClick = { MapFull.on = !MapFull.on }) { Text(if (MapFull.on) t("⛶ تصغير", "⛶ Shrink") else t("⛶ تكبير", "⛶ Enlarge")) }\n'
    '            Button(onClick = { here?.let { val best = vm.bestPosition(it);')

_map_replace(_MS, 'import org.maplibre.android.maps.Style\n', 'import org.maplibre.android.maps.Style\nimport androidx.compose.ui.draw.clipToBounds\n')

FILES[_MS] += '''
/** هل صفحة الخريطة مكبّرة؟ يقرأها MainActivity لإخفاء الشريط العلوي. */
object MapFull { var on by mutableStateOf(false) }
'''

_map_replace(_MAP_MAIN, '                        if (tab != 4) {\n',
    '                        if (tab != 4 && !(tab == 7 && io.mycompany.gradiometer.map.MapFull.on)) {\n')


# إصلاح البناء: المساعد يستعمل remember في MainActivity
_map_replace(_MAP_MAIN, 'import androidx.compose.runtime.mutableStateOf\n',
    'import androidx.compose.runtime.mutableStateOf\nimport androidx.compose.runtime.remember\n')


# طبقات LiDAR/الارتفاع والخريطة القديمة (مجانية، مع كتابة منطقة التغطية في الاسم)
_ML = next(k for k in FILES if k.endswith("/map/MapLayers.kt"))
_map_replace(_ML, '        attribution = "Geology: Macrostrat (CC BY 4.0)"\n    )\n)',
'''        attribution = "Geology: Macrostrat (CC BY 4.0)"
    ),
    RasterLayerDef(
        id = "lidar-us",
        titleAr = "تظليل LiDAR والارتفاعات: أمريكا — غير مخصصة لشمال أفريقيا", titleEn = "LiDAR/elevation hillshade: USA — not for North Africa",
        noteAr = "من برنامج USGS 3DEP. الدقة تختلف حسب المنطقة، وليست كلها من LiDAR. تظهر عند التكبير 10 فأكثر",
        noteEn = "USGS 3DEP. Resolution varies by area and not all of it is LiDAR. Shows at zoom 10+",
        color = Color(0xFF5D4037),
        tileUrl = "https://elevation.nationalmap.gov/arcgis/services/3DEPElevation/ImageServer/WMSServer?SERVICE=WMS&VERSION=1.3.0&REQUEST=GetMap&LAYERS=3DEPElevation:Hillshade%20Gray&STYLES=&CRS=EPSG:3857&BBOX={bbox-epsg-3857}&WIDTH=256&HEIGHT=256&FORMAT=image/png",
        minZoom = 10f, maxZoom = 17f, opacity = 0.75f, aboveId = "sat",
        attribution = "USGS 3D Elevation Program"
    ),
    RasterLayerDef(
        id = "lidar-ca",
        titleAr = "تظليل LiDAR السطحي: كندا — غير مخصصة لشمال أفريقيا", titleEn = "LiDAR surface hillshade: Canada — not for North Africa",
        noteAr = "نموذج سطح (يشمل الأشجار والمباني)، والتغطية ليست كاملة. تظهر عند التكبير 10 فأكثر",
        noteEn = "Surface model (includes trees and buildings); coverage is partial. Shows at zoom 10+",
        color = Color(0xFF795548),
        tileUrl = "https://datacube.services.geo.ca/ows/elevation?SERVICE=WMS&VERSION=1.3.0&REQUEST=GetMap&LAYERS=hrdsm-hillshade&STYLES=&CRS=EPSG:3857&BBOX={bbox-epsg-3857}&WIDTH=256&HEIGHT=256&FORMAT=image/png",
        minZoom = 10f, maxZoom = 17f, opacity = 0.75f, aboveId = "sat",
        attribution = "Natural Resources Canada (HRDEM)"
    ),
    RasterLayerDef(
        id = "old-na",
        titleAr = "خريطة تضاريس قديمة 1954: شمال أفريقيا فقط (تجريبية)", titleEn = "Old topographic map 1954: North Africa only (experimental)",
        noteAr = "خرائط الجيش الأمريكي P502 بمقياس 1:250,000: أسماء قديمة وآبار ومسالك. ليست دقيقة على مستوى الأمتار",
        noteEn = "US Army Map Service P502, 1:250,000: old names, wells and tracks. Not accurate to metres",
        color = Color(0xFF8D6E63),
        tileUrl = "https://swift.cloud.garr.it/swift/v1/series-p502-usa-1954/{z}/{x}/{y}.png",
        maxZoom = 12f, opacity = 0.85f, aboveId = "sat",
        attribution = "US Army Map Service P502 (1954), tiles: PAThs project"
    )
)''')


if __name__ == "__main__":
    main()
