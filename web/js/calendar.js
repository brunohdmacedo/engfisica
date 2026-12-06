/**
 * Google Calendar integration:
 * 1. Direct deep-link URL builder for individual recurring events
 * 2. Client-side & server-side RFC 5545 .ics export
 * 3. Optional OAuth2 direct Google Calendar API v3 sync via Google Identity Services
 */

import { checkBackend, getToken } from "./api.js";

const RRULE_DAYS = { 1: "MO", 2: "TU", 3: "WE", 4: "TH", 5: "FR", 6: "SA", 7: "SU" };

function nextDateForWeekday(dayOfWeek, baseDateStr) {
  const base = baseDateStr ? new Date(`${baseDateStr}T00:00:00`) : new Date();
  const jsDay = base.getDay(); // 0=Sun..6=Sat
  const isoDay = jsDay === 0 ? 7 : jsDay;
  const diff = (Number(dayOfWeek) - isoDay + 7) % 7;
  const target = new Date(base);
  target.setDate(base.getDate() + diff);
  return target;
}

function formatGCalDateTime(dateObj, hhmm) {
  const [hh, mm] = (hhmm || "08:00").split(":").map((x) => x.padStart(2, "0"));
  const y = dateObj.getFullYear();
  const m = String(dateObj.getMonth() + 1).padStart(2, "0");
  const d = String(dateObj.getDate()).padStart(2, "0");
  return `${y}${m}${d}T${hh}${mm}00`;
}

export function buildGoogleCalendarEventUrl(ev, universityName = "Engenharia Física", semesterStart = "", weeks = 16) {
  const d = nextDateForWeekday(ev.dayOfWeek, semesterStart);
  const startStr = formatGCalDateTime(d, ev.startTime);
  const endStr = formatGCalDateTime(d, ev.endTime);
  const prefix = ev.kind === "class" ? "[Aula]" : "[Estudo]";
  const params = new URLSearchParams({
    action: "TEMPLATE",
    text: `${prefix} ${ev.title}`,
    dates: `${startStr}/${endStr}`,
    ctz: "America/Sao_Paulo",
    details: `Curso: Engenharia Física — ${universityName}\n${ev.professor ? `Docente: ${ev.professor}\n` : ""}Gerado pelo EngFísica Brasil`,
    location: ev.location || "Campus / Estudo",
    recur: `RRULE:FREQ=WEEKLY;COUNT=${weeks};BYDAY=${RRULE_DAYS[ev.dayOfWeek] || "MO"}`,
  });
  return `https://calendar.google.com/calendar/render?${params.toString()}`;
}

export async function downloadIcsFile({ universityId, universityName, schedule, semesterStart, weeks = 16, include = "all" }) {
  const hasBackend = await checkBackend();
  const token = getToken();
  if (hasBackend && token) {
    const url = `/api/calendar/export.ics?university_id=${encodeURIComponent(universityId)}&semester_start=${encodeURIComponent(semesterStart)}&weeks=${weeks}&include=${encodeURIComponent(include)}&token=${encodeURIComponent(token)}`;
    const a = document.createElement("a");
    a.href = url;
    a.download = `engfisica-${universityId}.ics`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    return;
  }

  // Pure client-side RFC 5545 fallback for static hosting
  const lines = [
    "BEGIN:VCALENDAR",
    "VERSION:2.0",
    "PRODID:-//EngFisica Brasil//Web App//PT-BR",
    "CALSCALE:GREGORIAN",
    `X-WR-CALNAME:Engenharia Física — ${universityName}`,
    "X-WR-TIMEZONE:America/Sao_Paulo",
  ];

  const base = semesterStart ? new Date(`${semesterStart}T00:00:00`) : new Date();
  const nowStamp = new Date().toISOString().replace(/[-:]/g, "").split(".")[0] + "Z";

  for (const ev of schedule) {
    if (include === "class" && ev.kind !== "class") continue;
    if (include === "study" && ev.kind !== "study") continue;
    const d = nextDateForWeekday(ev.dayOfWeek, semesterStart || base.toISOString().slice(0, 10));
    const dtStart = formatGCalDateTime(d, ev.startTime);
    const dtEnd = formatGCalDateTime(d, ev.endTime);
    const prefix = ev.kind === "class" ? "[Aula]" : "[Estudo]";
    lines.push(
      "BEGIN:VEVENT",
      `UID:engfis-${ev.id}-${ev.dayOfWeek}@engfisica.br`,
      `DTSTAMP:${nowStamp}`,
      `DTSTART;TZID=America/Sao_Paulo:${dtStart}`,
      `DTEND;TZID=America/Sao_Paulo:${dtEnd}`,
      `RRULE:FREQ=WEEKLY;COUNT=${weeks}`,
      `SUMMARY:${prefix} ${ev.title}`,
      `LOCATION:${ev.location || "Campus / Estudo"}`,
      `DESCRIPTION:Engenharia Física (${universityName})`,
      "END:VEVENT"
    );
  }
  lines.push("END:VCALENDAR");

  const blob = new Blob([lines.join("\r\n") + "\r\n"], { type: "text/calendar;charset=utf-8" });
  const blobUrl = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = blobUrl;
  a.download = `engfisica-${universityId}.ics`;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(blobUrl), 2000);
}

export async function syncDirectToGoogleCalendar({ clientId, schedule, universityName, semesterStart, weeks = 16, onProgress }) {
  if (!clientId) {
    throw new Error("Informe seu Google OAuth Client ID para sincronização direta via API.");
  }
  if (!window.google?.accounts?.oauth2) {
    throw new Error("Biblioteca Google Identity Services ainda não foi carregada (verifique conexão com internet).");
  }

  const accessToken = await new Promise((resolve, reject) => {
    const client = window.google.accounts.oauth2.initTokenClient({
      client_id: clientId,
      scope: "https://www.googleapis.com/auth/calendar.events",
      callback: (resp) => {
        if (resp.error) reject(new Error(resp.error_description || resp.error));
        else resolve(resp.access_token);
      },
    });
    client.requestAccessToken({ prompt: "consent" });
  });

  let created = 0;
  for (const ev of schedule) {
    const d = nextDateForWeekday(ev.dayOfWeek, semesterStart);
    const y = d.getFullYear();
    const m = String(d.getMonth() + 1).padStart(2, "0");
    const day = String(d.getDate()).padStart(2, "0");
    const prefix = ev.kind === "class" ? "[Aula]" : "[Estudo]";

    const payload = {
      summary: `${prefix} ${ev.title}`,
      location: ev.location || "Campus / Estudo",
      description: `Curso: Engenharia Física — ${universityName}\n${ev.professor ? `Docente: ${ev.professor}\n` : ""}Sincronizado via EngFísica Brasil`,
      start: {
        dateTime: `${y}-${m}-${day}T${ev.startTime}:00-03:00`,
        timeZone: "America/Sao_Paulo",
      },
      end: {
        dateTime: `${y}-${m}-${day}T${ev.endTime}:00-03:00`,
        timeZone: "America/Sao_Paulo",
      },
      recurrence: [`RRULE:FREQ=WEEKLY;COUNT=${weeks}`],
    };

    const res = await fetch("https://www.googleapis.com/calendar/v3/calendars/primary/events", {
      method: "POST",
      headers: {
        Authorization: `Bearer ${accessToken}`,
        "Content-Type": "application/json",
      },
      body: JSON.stringify(payload),
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err?.error?.message || `Falha ao criar evento "${ev.title}"`);
    }
    created++;
    if (onProgress) onProgress(created, schedule.length);
  }
  return created;
}
