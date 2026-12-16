/**
 * EngFísica Brasil — On-Demand Google Identity Services (GIS) & Google Calendar API v3
 * Works on static hosting (GitHub Pages) and desktop/mobile PWA with ONLY the public Client ID
 * (zero Client Secret required in the browser or public repo).
 * Loads https://accounts.google.com/gsi/client strictly on demand when the user clicks Google Login.
 */

const GIS_SCRIPT_URL = "https://accounts.google.com/gsi/client";
const GOOGLE_USERINFO_URL = "https://openidconnect.googleapis.com/v1/userinfo";
const GOOGLE_CALENDAR_EVENTS_URL = "https://www.googleapis.com/calendar/v3/calendars/primary/events";
const CALENDAR_SCOPE = "https://www.googleapis.com/auth/calendar.events";

let gisLoadPromise = null;
let memoryToken = {
  accessToken: "",
  scope: "",
  expiresAt: 0,
};

export function maskClientId(cid) {
  const s = String(cid || "").trim();
  if (!s) return "";
  if (s.length <= 24) return s;
  return `${s.slice(0, 12)}...${s.slice(-28)}`;
}

export async function loadPublicGoogleConfig() {
  try {
    const res = await fetch("./data/google-public-config.json");
    if (!res.ok) return { clientId: "", mode: "none", scopes: [] };
    const data = await res.json();
    return {
      clientId: String(data.clientId || "").trim(),
      mode: data.mode || "gis_public",
      scopes: Array.isArray(data.scopes) ? data.scopes : [],
    };
  } catch {
    return { clientId: "", mode: "none", scopes: [] };
  }
}

export function loadGisScriptOnDemand() {
  if (typeof window === "undefined") {
    return Promise.reject(new Error("Ambiente sem navegador."));
  }
  if (window.google?.accounts?.oauth2) {
    return Promise.resolve();
  }
  if (typeof navigator !== "undefined" && navigator.onLine === false) {
    return Promise.reject(new Error("Você está offline. Conecte-se à internet para entrar com o Google."));
  }
  if (gisLoadPromise) return gisLoadPromise;

  gisLoadPromise = new Promise((resolve, reject) => {
    const existing = document.querySelector(`script[src="${GIS_SCRIPT_URL}"]`);
    if (existing) {
      existing.addEventListener("load", () => resolve());
      existing.addEventListener("error", () => {
        gisLoadPromise = null;
        reject(new Error("Não foi possível carregar o Google Identity Services."));
      });
      return;
    }
    const script = document.createElement("script");
    script.src = GIS_SCRIPT_URL;
    script.async = true;
    script.defer = true;
    script.onload = () => {
      if (window.google?.accounts?.oauth2) resolve();
      else {
        gisLoadPromise = null;
        reject(new Error("Biblioteca Google Identity Services indisponível."));
      }
    };
    script.onerror = () => {
      gisLoadPromise = null;
      reject(new Error("Falha de rede ao carregar o login do Google."));
    };
    document.head.appendChild(script);
  });

  return gisLoadPromise;
}

function requestGisToken(clientId, scope, prompt = "select_account") {
  return new Promise((resolve, reject) => {
    const client = window.google.accounts.oauth2.initTokenClient({
      client_id: clientId,
      scope,
      callback: (resp) => {
        if (!resp || resp.error) {
          reject(new Error(resp?.error_description || resp?.error || "Autorização Google cancelada."));
          return;
        }
        const expiresIn = Number(resp.expires_in) || 3500;
        memoryToken = {
          accessToken: resp.access_token,
          scope: resp.scope || scope,
          expiresAt: Date.now() + (expiresIn - 60) * 1000,
        };
        resolve(memoryToken);
      },
      error_callback: (err) => {
        reject(new Error(err?.message || "Janela de login Google fechada ou bloqueada pelo navegador."));
      },
    });
    client.requestAccessToken({ prompt });
  });
}

export async function signInWithGooglePublic({ clientId, includeCalendar = true }) {
  if (!clientId) {
    throw new Error("Google Client ID público não configurado.");
  }
  await loadGisScriptOnDemand();

  const scope = includeCalendar
    ? `openid email profile ${CALENDAR_SCOPE}`
    : "openid email profile";

  const tok = await requestGisToken(clientId, scope, includeCalendar ? "consent" : "select_account");
  const infoRes = await fetch(GOOGLE_USERINFO_URL, {
    headers: { Authorization: `Bearer ${tok.accessToken}` },
  });
  if (!infoRes.ok) {
    throw new Error("Não foi possível obter os dados do perfil Google.");
  }
  const info = await infoRes.json();
  const hasCalendarScope = String(tok.scope || "").includes(CALENDAR_SCOPE);
  return {
    accessToken: tok.accessToken,
    scope: tok.scope,
    hasCalendarScope,
    profile: {
      sub: info.sub || "",
      email: (info.email || "").toLowerCase(),
      name: info.name || info.given_name || "Estudante EngFísica",
      picture: info.picture || "",
    },
  };
}

function nextDateForWeekday(dayOfWeek, baseDateStr) {
  const base = baseDateStr ? new Date(`${baseDateStr}T00:00:00`) : new Date();
  const jsDay = base.getDay();
  const isoDay = jsDay === 0 ? 7 : jsDay;
  const diff = (Number(dayOfWeek) - isoDay + 7) % 7;
  const target = new Date(base);
  target.setDate(base.getDate() + diff);
  return target;
}

export async function syncScheduleWithGis({ clientId, schedule, universityId, universityName, semesterStart, weeks = 16 }) {
  if (!clientId) {
    throw new Error("Google Client ID público não configurado.");
  }
  await loadGisScriptOnDemand();

  const needsToken =
    !memoryToken.accessToken ||
    Date.now() >= memoryToken.expiresAt ||
    !String(memoryToken.scope || "").includes(CALENDAR_SCOPE);

  if (needsToken) {
    await requestGisToken(clientId, `openid email profile ${CALENDAR_SCOPE}`, "consent");
  }

  const headers = {
    Authorization: `Bearer ${memoryToken.accessToken}`,
    "Content-Type": "application/json",
  };

  let created = 0;
  let updated = 0;

  for (const ev of schedule || []) {
    const d = nextDateForWeekday(ev.dayOfWeek, semesterStart);
    const y = d.getFullYear();
    const m = String(d.getMonth() + 1).padStart(2, "0");
    const day = String(d.getDate()).padStart(2, "0");
    const prefix = ev.kind === "class" ? "[Aula]" : "[Estudo]";
    const extUid = `engfis-${universityId}-${ev.id}`;

    const payload = {
      summary: `${prefix} ${ev.title}`,
      location: ev.location || "Campus / Estudo",
      description: `Curso: Engenharia Física (${universityName})\nSincronizado com segurança pelo EngFísica Brasil`,
      start: { dateTime: `${y}-${m}-${day}T${ev.startTime}:00-03:00`, timeZone: "America/Sao_Paulo" },
      end: { dateTime: `${y}-${m}-${day}T${ev.endTime}:00-03:00`, timeZone: "America/Sao_Paulo" },
      recurrence: [`RRULE:FREQ=WEEKLY;COUNT=${weeks}`],
      extendedProperties: { private: { engfisica_uid: extUid } },
    };

    const searchUrl = `${GOOGLE_CALENDAR_EVENTS_URL}?${new URLSearchParams({
      privateExtendedProperty: `engfisica_uid=${extUid}`,
    }).toString()}`;
    const listRes = await fetch(searchUrl, { headers: { Authorization: headers.Authorization } });
    const listData = listRes.ok ? await listRes.json() : { items: [] };
    const existing = Array.isArray(listData.items) ? listData.items : [];

    if (existing.length) {
      const gId = existing[0].id;
      const patchRes = await fetch(`${GOOGLE_CALENDAR_EVENTS_URL}/${encodeURIComponent(gId)}`, {
        method: "PATCH",
        headers,
        body: JSON.stringify(payload),
      });
      if (!patchRes.ok) {
        const err = await patchRes.json().catch(() => ({}));
        throw new Error(err?.error?.message || `Erro ao atualizar evento "${ev.title}"`);
      }
      updated += 1;
    } else {
      const postRes = await fetch(GOOGLE_CALENDAR_EVENTS_URL, {
        method: "POST",
        headers,
        body: JSON.stringify(payload),
      });
      if (!postRes.ok) {
        const err = await postRes.json().catch(() => ({}));
        throw new Error(err?.error?.message || `Erro ao criar evento "${ev.title}"`);
      }
      created += 1;
    }
  }

  return { ok: true, synced: created + updated, created, updated };
}

export function revokeGisSession() {
  const tok = memoryToken.accessToken;
  memoryToken = { accessToken: "", scope: "", expiresAt: 0 };
  if (tok && typeof window !== "undefined" && window.google?.accounts?.oauth2?.revoke) {
    try {
      window.google.accounts.oauth2.revoke(tok, () => {});
    } catch { /* ignore */ }
  }
}
