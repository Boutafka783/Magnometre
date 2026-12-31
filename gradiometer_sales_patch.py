# إغلاق البيع (is_payment_enabled=false في Firebase الخاص بـ Gradiometre):
# الخادم يرسل salesOpen=false فيختفي زر الاشتراك. يُشغَّل بعد كل الرقع. الاستعمال: python3 gradiometer_sales_patch.py .
import io, os, sys

ROOT = sys.argv[1] if len(sys.argv) > 1 else "."
P = os.path.join(ROOT, "app/src/main/java/io/mycompany/gradiometer")


def sub(path, old, new):
    with io.open(path, encoding="utf-8") as f:
        s = f.read()
    if s.count(old) != 1:
        sys.exit("sales patch: anchor found %d times in %s: %s" % (s.count(old), path, old))
    with io.open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(s.replace(old, new))


CLOSED = 't("الاشتراك متوقف مؤقتاً.", "Subscriptions are paused for now.")'
MAP = os.path.join(P, "map/MapScreen.kt")
PRO = os.path.join(P, "pro/ProScreen.kt")

sub(MAP, "val expiresAt: Long, val priceUsd: Double)",
    "val expiresAt: Long, val priceUsd: Double, val salesOpen: Boolean = true)")
sub(MAP, 'j.getLong("expiresAt"), j.getDouble("priceUsd"))',
    'j.getLong("expiresAt"), j.getDouble("priceUsd"), j.optBoolean("salesOpen", true))')
sub(MAP, "if (pass != null && pass.paid && !pass.active) {",
    "if (pass != null && pass.paid && !pass.active && !pass.salesOpen) Text(" + CLOSED + ")\n"
    "                if (pass != null && pass.paid && !pass.active && pass.salesOpen) {")

sub(PRO, "var locked by remember { mutableStateOf<Boolean?>(null) }",
    "var locked by remember { mutableStateOf<Boolean?>(null) }\n"
    "    var salesOpen by remember { mutableStateOf(true) }")
sub(PRO, 'price = it.getDouble("priceUsd"); until = it.getLong("expiresAt")',
    'price = it.getDouble("priceUsd"); until = it.getLong("expiresAt"); salesOpen = it.optBoolean("salesOpen", true)')
sub(PRO, "if (locked != null && until <= System.currentTimeMillis()) {",
    "if (!salesOpen && until <= System.currentTimeMillis()) Text(" + CLOSED + ")\n"
    "                if (salesOpen && locked != null && until <= System.currentTimeMillis()) {")
print(">> Sales switch applied: subscribe buttons hidden while payment is closed.")
