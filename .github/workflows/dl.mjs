import { store, rateLimit, today } from "../lib/util.mjs";

// عند إصدار APK جديد غيّر الرابط هنا فقط.
const APPS = {
  "/app-release.apk": ["gradiometer", "https://github.com/Boutafka783/Magnometre/releases/latest/download/app-release.apk"],
  "/app-release_1.apk": ["zevorix", "https://github.com/Boutafka783/VoiceAssistantfinal/releases/latest/download/app-release.apk"],
};

export default async (req, context) => {
  const entry = APPS[new URL(req.url).pathname];
  if (!entry) return new Response("Not found", { status: 404 });
  const [app, target] = entry;
  const bot = /bot|crawl|spider|preview/i.test(req.headers.get("user-agent") || "");
  if (req.method === "GET" && !bot) {
    try {
      // ضغطة واحدة لكل عنوان IP في الساعة، وسجل مستقل لكل تنزيل حتى لا تضيع الأعداد عند التزامن.
      if (await rateLimit("dl-" + app, context.ip, 1, 3600))
        await store("downloads").set(`${app}/${today()}/${crypto.randomUUID()}`, "1");
    } catch (e) {
      console.warn("download count failed", e.message);
    }
  }
  return new Response(null, { status: 302, headers: { location: target, "cache-control": "no-store" } });
};

export const config = { path: Object.keys(APPS) };
