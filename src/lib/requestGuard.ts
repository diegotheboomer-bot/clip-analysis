import { timingSafeEqual } from "node:crypto";

export async function requestGuard(request: Request): Promise<Response | null> {
  const passcode = process.env.CLIP_PASSCODE;
  if (passcode) {
    const supplied = Buffer.from(request.headers.get("x-clip-passcode") || "");
    const expected = Buffer.from(passcode);
    if (supplied.length !== expected.length || !timingSafeEqual(supplied, expected))
      return Response.json({ error: "Enter the shared passcode to continue" }, { status: 401 });
  }
  const rate = Number(process.env.CLIP_REQUESTS_PER_MINUTE || 0);
  const cap = Number(process.env.CLIP_DAILY_BUDGET_USD || 0);
  if (!rate && !cap) return null;
  const cost = Number(process.env.CLIP_REQUEST_RESERVE_USD || 0);
  const endpoint = process.env.CLIP_REDIS_URL;
  const token = process.env.CLIP_REDIS_TOKEN;
  if (!endpoint || !token || ![rate, cap, cost].every(Number.isFinite) || rate < 0 || cap < 0 || (cap && !(cost > 0)))
    return Response.json({ error: "Usage limits need a configured budget store" }, { status: 503 });
  // Configure the trusted proxy to replace this header with the actual client address.
  const ip = request.headers.get("x-real-ip") || "unknown";
  const now = Date.now();
  const day = new Date(now).toISOString().slice(0, 10);
  const script = `
local rate=tonumber(ARGV[1])
local cap=tonumber(ARGV[2])
local cost=tonumber(ARGV[3])
if rate>0 and tonumber(redis.call('GET',KEYS[1]) or '0')>=rate then return 1 end
if cap>0 and tonumber(redis.call('GET',KEYS[2]) or '0')+cost>cap then return 2 end
if rate>0 then redis.call('INCR',KEYS[1]);redis.call('EXPIRE',KEYS[1],120) end
if cap>0 then redis.call('INCRBYFLOAT',KEYS[2],cost);redis.call('EXPIRE',KEYS[2],172800) end
return 0`;
  try {
    const response = await fetch(endpoint, { method: "POST",
      headers: { Authorization: `Bearer ${token}`, "Content-Type": "application/json" },
      body: JSON.stringify(["EVAL", script, 2, `clip:rate:${ip}:${Math.floor(now / 60000)}`,
        `clip:budget:${day}`, rate, cap, cost]), signal: AbortSignal.timeout(5000), cache: "no-store" });
    const data = await response.json() as { result?: number; error?: string };
    if (!response.ok || data.error || typeof data.result !== "number") throw Error("store unavailable");
    if (data.result) return Response.json({ error: data.result === 1 ?
      "Too many requests. Try again in a minute." : "Today's processing budget has been reached." }, { status: 429 });
    return null;
  } catch {
    return Response.json({ error: "Usage check unavailable. Try again shortly." }, { status: 503 });
  }
}
