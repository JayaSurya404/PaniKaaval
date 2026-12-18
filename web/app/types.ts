export type Level = "LOW" | "WATCH" | "HIGH" | "SEVERE";
export type Report = {
  level: Level;
  score: number;
  confidence: string;
  window: string[] | null;
  night_date: string;
  minimum: number;
  threshold: number;
  factors: Record<string, number>;
  coldest_at: string;
  hours_below: number;
  usable: boolean;
};
export type Farm = {
  id: string;
  name: string;
  lat: number;
  lon: number;
  demo: boolean;
  crop: string;
  stage: string;
  last_checked_at: string | null;
  last_risk: Report | null;
};
export type Hour = {
  time: string;
  temperature_2m: number | null;
  wind_speed_10m: number | null;
  cloud_cover: number | null;
  relative_humidity_2m: number | null;
};
export type Alert = {
  night_key: string;
  level: Level;
  score: number;
  message_en: string;
  message_local: string;
  delivery_status: string;
  sent_at?: string;
};
export type Detail = Farm & {
  forecast: Hour[];
  reports: Report[];
  alerts: Alert[];
};
export type Archive = {
  source: string;
  hours: Hour[];
  night: string;
  simulated: boolean;
};
export type Result = {
  report: Report;
  message_en: string;
  message_local: string;
  sources: { agent: string; translation: string };
  delivery: string;
  eligible: boolean;
};
export const colors = {
  LOW: "#007864",
  WATCH: "#925909",
  HIGH: "#c34419",
  SEVERE: "#a92047",
};
export const title = (s: string) =>
  s.charAt(0).toUpperCase() + s.slice(1).toLowerCase();
export const stage = (s: string) =>
  (
    ({
      vegetative: "Leaf growth",
      tuber: "Tuber growth",
      flush: "New shoots",
      root: "Root growth",
    }) as Record<string, string>
  )[s] || title(s);
export const stamp = (s: string) =>
  new Date(s).toLocaleString("en-GB", {
    timeZone: "Asia/Kolkata",
    day: "numeric",
    month: "short",
    hour: "2-digit",
    minute: "2-digit",
  });
export const shortDate = (s: string) =>
  new Date(s.slice(0, 10) + "T12:00:00Z").toLocaleDateString("en-GB", {
    timeZone: "Asia/Kolkata",
    day: "numeric",
    month: "short",
  });
export const windowText = (r: Report) =>
  r.window
    ? shortDate(r.window[0]) +
      " · " +
      r.window.map((v) => v.slice(11, 16)).join(" – ") +
      " IST"
    : "No danger window";
export async function api<T>(path: string, body?: object): Promise<T> {
  const res = await fetch((process.env.NEXT_PUBLIC_API_URL || "") + path, {
    cache: "no-store",
    signal: AbortSignal.timeout(32000),
    ...(body
      ? {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(body),
        }
      : {}),
  });
  if (!res.ok) throw new Error("Request failed");
  return res.json();
}
export function stale(f: Farm) {
  return (
    !f.last_checked_at ||
    Date.now() - Date.parse(f.last_checked_at) > 4 * 3600000
  );
}
