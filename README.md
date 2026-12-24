# Gradiometer

تطبيق Android مبني باستخدام Kotlin وJetpack Compose للاتصال بأجهزة القياس عبر Bluetooth، وإجراء المسح المغناطيسي وعرض الخرائط والنتائج، إضافة إلى مجتمع الدوائر.

> اسم حزمة Android المعتمد في هذا المشروع هو `io.mycompany.gradiometer`. لا تستخدم `com.example.gradiometer` عند إعداد Firebase أو Google Play.

## 1. متطلبات التطوير

- Android Studio مع Android SDK 36.
- JDK 17.
- Gradle 8.13.
- Android Gradle Plugin 8.13.2.
- Python 3 لتشغيل مولّد المشروع `setup.py`.

## 2. إنشاء مشروع Android

من مجلد المستودع الذي يحتوي على `setup.py`:

```bash
python3 setup.py .
```

ينشئ السكربت ملفات مشروع Gradiometer داخل المجلد الحالي. إذا أردت الإنشاء في مجلد منفصل، مرّر مساره بدلاً من النقطة:

```bash
python3 setup.py ./Gradiometer
```

بعد التوليد، افتح مجلد المشروع الناتج في Android Studio وانتظر اكتمال Gradle Sync.

## 3. إعداد Firebase للتطبيق

1. أنشئ Firebase Project مستقلاً خاصاً بـ Gradiometer. لا تستخدم إعدادات Firebase الخاصة بتطبيق Zevorix.
2. أضف تطبيق Android بمعرّف الحزمة `io.mycompany.gradiometer`.
3. فعّل طرق Firebase والخدمات التي يستخدمها إصدار التطبيق، ومنها Anonymous Authentication وFirestore وStorage عند الحاجة.
4. نزّل `google-services.json` الخاص بمشروع Gradiometer وضعه في `app/google-services.json` بعد توليد مشروع Android.
5. لا ترفع ملف `google-services.json` أو مفاتيح الخدمة الخاصة إلى مستودع عام.

في GitHub Actions، يتوقع Workflow وجود السر `GOOGLE_SERVICES_JSON`. يقبل محتواه JSON خاماً أو نسخة Base64 من JSON صالح.

## 4. الخادم وملفات Firebase الخلفية

يوجد في هذا الأرشيف ملف `index.js` لخادم Node.js. لكن الأرشيف الحالي لا يتضمن `package.json` أو مجلد `functions/` أو ملفات قواعد Firestore وStorage؛ لذلك لا تعتبر أوامر نشر Cloud Functions أو قواعد Firebase جاهزة للتنفيذ من هذه النسخة.

قبل نشر الخادم، يجب توفير ملف إدارة الحزم وإصدارات الاعتماديات وطريقة التشغيل المناسبة، ثم ضبط متغيرات البيئة ومشروع Firebase الصحيح. لا تنشر `index.js` قبل مراجعة إعداداته وأسراره ونقاط API.

## 5. حذف الحساب وسياسة الخصوصية

يتضمن الأرشيف الحالي صفحة `public/privacy-policy.html` فقط. لا يتضمن صفحة `account-deletion.html` ولا نسخة مكتملة من صفحة حذف الحساب في `public/`، ولذلك لا توجد في هذه النسخة حالياً صفحة ويب جاهزة لإدخال رابط حذف الحساب في Google Play Console.

قبل الإطلاق:

- أنشئ صفحة حذف حساب عامة على HTTPS تشرح خطوات طلب الحذف بوضوح.
- اربط الصفحة بآلية حذف خادمية آمنة تتحقق من ملكية الحساب؛ لا تعتمد على UID وحده كإثبات ملكية.
- اختبر حذف الحساب والبيانات المرتبطة به، بما فيها المنشورات والصور، بحسابات اختبار.
- حدّث بيانات التواصل في سياسة الخصوصية، وراجعها لتطابق سلوك التطبيق الفعلي.
- انشر صفحة سياسة الخصوصية وصفحة حذف الحساب، ثم أدخل رابط كل منهما في الحقل الصحيح داخل Play Console.

لا تضع مفاتيح Admin SDK أو مفاتيح الخدمة السرية في صفحات الويب.

## 6. Google Play Billing

معرّف المنتج المعرّف في تعليمات المشروع هو `unlock_connection`. عند إعداد Google Play Console، يجب أن يكون المنتج مطابقاً لنوع الشراء الذي ينفذه التطبيق (شراء لمرة واحدة وغير استهلاكي إذا كان الغرض فتح الميزة بصورة دائمة).

اختبر الشراء والاستعادة والحالات المعلّقة والإلغاء من مسار اختبار داخلي قبل النشر. لا تعتبر وجود معرّف المنتج وحده دليلاً على اكتمال إعداد الفوترة أو اختبارها.

## 7. بناء APK وAAB عبر GitHub Actions

يستخدم Workflow الموجود في `.github/workflows/Build.yml` Python 3.12 وJDK 17 وAndroid SDK 36 وGradle 8.13. كما يشغّل `setup.py` ثم إصلاح تنسيق النصوص والـ patches الموجودة في المستودع، وبعدها يحاول إنشاء APK وAAB موقّعين.

أضف الأسرار التالية إلى إعدادات GitHub Actions:

- `GOOGLE_SERVICES_JSON`: ملف إعداد Firebase الخاص بحزمة `io.mycompany.gradiometer`، بصيغة JSON أو Base64.
- `KEYSTORE_BASE64`: ملف keystore بصيغة Base64.
- `KEYSTORE_PASSWORD`: كلمة مرور keystore.
- `KEY_ALIAS`: اسم المفتاح داخل keystore.
- `KEY_PASSWORD`: كلمة مرور المفتاح.

**تنبيه قبل الاعتماد على بناء Release:** خطوة Workflow الحالية تفك `KEYSTORE_BASE64` إلى `app/release.jks`، بينما تمرر إلى Gradle قيمة `KEYSTORE_FILE=release.jks`. يجب التأكد من أن مسار keystore الذي يقرأه Gradle يطابق مكان الملف فعلياً، وإلا قد يفشل التوقيع. كما أن خطوة فك الترميز لا تتحقق حالياً من أن السر موجود أو أن الملف الناتج keystore صالح.

بعد نجاح Workflow، راجع سجلات البناء وتأكد من وجود الملفين:

- `app/build/outputs/apk/release/`
- `app/build/outputs/bundle/release/`

وجود الملفات لا يكفي وحده؛ تحقّق من توقيع APK وAAB قبل رفعهما إلى Play Console.

## 8. بناء محلي

بعد إعداد Android SDK وملف `app/google-services.json`، يمكن تشغيل:

```bash
gradle testDebugUnitTest
gradle assembleRelease
gradle bundleRelease
```

يتطلب بناء Release إعداد متغيرات التوقيع الأربعة `KEYSTORE_FILE` و`KEYSTORE_PASSWORD` و`KEY_ALIAS` و`KEY_PASSWORD`، مع التأكد من أن مسار ملف keystore صحيح.

## 9. الترجمة والتحقق منها

بعد توليد المشروع، شغّل مدقق موارد الترجمة:

```bash
python3 scripts/validate_i18n.py
```

يتحقق السكربت من ثبات مفاتيح `StringResourceMap` ومن تطابق أسماء الموارد بين ملفات الإنجليزية والعربية. يجب استخدام موارد Android المنسّقة للنصوص الديناميكية، وعدم وضع مفاتيح ديناميكية في `StringResourceMap`.

## 10. أصول المتجر والخصوصية

راجع `public/privacy-policy.html` وحدّث بيانات التواصل وأي وصف لا يطابق سلوك التطبيق الفعلي. كما يجب مراجعة إفصاحات Data safety في Play Console وفق البيانات والأذونات ومكتبات SDK المستخدمة فعلياً.

لا تفترض أن صور المتجر أو الرسومات المؤقتة أو صفحة الخصوصية الحالية نهائية أو جاهزة للنشر دون مراجعة.
