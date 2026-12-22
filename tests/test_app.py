import http.cookiejar
import json
import os
import tempfile
import threading
import unittest
import urllib.error
import urllib.parse
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "web" / "data"


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class TestDatasets(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = json.loads((DATA_DIR / "catalog.json").read_text(encoding="utf-8"))
        cls.univs = json.loads((DATA_DIR / "universities.json").read_text(encoding="utf-8"))["universities"]

    def test_eleven_brazilian_universities_exist(self):
        expected = {"ufscar", "usp-eel", "unicamp", "ufrgs", "unila", "ufla", "ufvjm", "ufg", "ufms", "uems", "ufopa"}
        actual = {u["id"] for u in self.univs}
        self.assertEqual(actual, expected)

    def test_templates_have_complete_content(self):
        templates = self.catalog["templates"]
        self.assertGreaterEqual(len(templates), 25)
        for tid, tpl in templates.items():
            self.assertGreaterEqual(len(tpl["topics"]), 6, tid)
            self.assertGreaterEqual(len(tpl["books"]["basic"]), 2, tid)
            self.assertGreaterEqual(len(tpl["books"]["complementary"]), 1, tid)
            self.assertEqual(len(tpl["studyPlan"]["phases"]), 4, tid)
            self.assertGreaterEqual(len(tpl["studyPlan"]["tips"]), 2, tid)
            dist = tpl["studyPlan"]["distribution"]
            self.assertEqual(dist["theoryPct"] + dist["exercisesPct"] + dist["labProjectPct"], 100, tid)

    def test_every_university_curriculum_is_valid_dag(self):
        templates = self.catalog["templates"]
        for u in self.univs:
            subs = u["subjects"]
            self.assertGreaterEqual(len(subs), 44, u["id"])
            periods = {s["period"] for s in subs}
            self.assertEqual(periods, set(range(1, 11)), u["id"])
            by_id = {s["id"]: s for s in subs}
            self.assertEqual(len(by_id), len(subs), u["id"])
            all_by_id = dict(by_id)
            for grp in u.get("electiveGroups", []):
                for el in grp.get("subjects", []):
                    all_by_id[el["id"]] = el

            for s in subs:
                self.assertIn(s["templateId"], templates)
                for p in s["prereqs"]:
                    self.assertIn(p, by_id, f"{u['id']}: {p} missing")
                    self.assertLess(by_id[p]["period"], s["period"], f"{u['id']}: {p} -> {s['id']}")
                for c in s.get("coreqs", []):
                    self.assertIn(c, by_id, f"{u['id']}: coreq {c} missing")
                    self.assertLessEqual(by_id[c]["period"], s["period"])

            for grp in u.get("electiveGroups", []):
                for el in grp.get("subjects", []):
                    self.assertIn(el["templateId"], templates)
                    for p in el.get("prereqs", []):
                        self.assertIn(p, all_by_id)
                    for c in el.get("coreqs", []):
                        self.assertIn(c, all_by_id)

    def test_unila_official_matrix_and_five_quadros(self):
        unila = next(u for u in self.univs if u["id"] == "unila")
        self.assertEqual(len(unila["subjects"]), 62)
        self.assertEqual(sum(s["hours"] for s in unila["subjects"]), 4913)
        groups = unila.get("electiveGroups", [])
        self.assertEqual([g["id"] for g in groups], ["quadro_1", "quadro_2", "quadro_3", "quadro_4", "quadro_5"])
        self.assertEqual([len(g["subjects"]) for g in groups], [9, 7, 11, 10, 5])
        slot_ids = {s["id"]: s.get("electiveGroupId") for s in unila["subjects"] if s.get("electiveGroupId")}
        self.assertEqual(
            slot_ids,
            {
                "opt_q1": "quadro_1",
                "opt_q2": "quadro_2",
                "opt_q3": "quadro_3",
                "opt_q4": "quadro_4",
                "opt_q5": "quadro_5",
                "opt_qualquer": "qualquer_quadro",
            },
        )


class TestServerSecurityAndOAuth(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        os.environ["ENGFISICA_DB_PATH"] = str(Path(cls.tmp.name) / "test.db")
        os.environ["ENGFISICA_QUIET"] = "1"
        import sys
        sys.path.insert(0, str(ROOT))
        import server as srv
        cls.srv_mod = srv
        srv.reset_rate_limiter()
        srv.init_db()
        cls.httpd = ThreadingHTTPServer(("127.0.0.1", 0), srv.EngFisicaHandler)
        cls.port = cls.httpd.server_address[1]
        cls.thread = threading.Thread(target=cls.httpd.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()
        cls.tmp.cleanup()

    def setUp(self):
        self.srv_mod.reset_rate_limiter()

    def req(self, method, path, body=None, token=None, headers_extra=None):
        url = f"http://127.0.0.1:{self.port}{path}"
        headers = dict(headers_extra or {})
        data = None
        if body is not None:
            data = json.dumps(body).encode("utf-8")
            headers["Content-Type"] = "application/json"
        if token:
            headers["Authorization"] = f"Bearer {token}"
        r = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(r, timeout=5) as resp:
                raw = resp.read().decode("utf-8")
                ctype = resp.headers.get("Content-Type", "")
                return resp.status, (json.loads(raw) if "application/json" in ctype else raw), resp.headers
        except urllib.error.HTTPError as e:
            raw = e.read().decode("utf-8")
            try:
                parsed = json.loads(raw)
            except Exception:
                parsed = raw
            return e.code, parsed, e.headers

    def test_encryption_roundtrip_and_tamper_detection(self):
        secret = "ya29.super-secret-google-token-123"
        enc = self.srv_mod.encrypt_secret(secret)
        self.assertNotIn(secret, enc)
        self.assertTrue(enc.startswith("v1:"))
        self.assertEqual(self.srv_mod.decrypt_secret(enc), secret)

        parts = enc.split(":")
        tampered = ":".join([parts[0], parts[1], parts[2][:-2] + "AA", parts[3]])
        with self.assertRaises(ValueError):
            self.srv_mod.decrypt_secret(tampered)

    def test_security_headers_and_ics_export(self):
        st, html, hdrs = self.req("GET", "/")
        self.assertEqual(st, 200)
        self.assertEqual(hdrs.get("X-Frame-Options"), "DENY")
        self.assertEqual(hdrs.get("X-Content-Type-Options"), "nosniff")
        self.assertIn("Content-Security-Policy", hdrs)
        self.assertIn("frame-ancestors 'none'", hdrs.get("Content-Security-Policy"))
        self.assertIn("script-src 'self' https://accounts.google.com;", hdrs.get("Content-Security-Policy"))
        self.assertIn("frame-src https://accounts.google.com;", hdrs.get("Content-Security-Policy"))
        self.assertIn("worker-src 'self';", hdrs.get("Content-Security-Policy"))

        st_man, man_raw, _ = self.req("GET", "/manifest.json")
        self.assertEqual(st_man, 200)
        self.assertEqual(man_raw["display"], "standalone")

        st_sw, sw_raw, sw_hdrs = self.req("GET", "/sw.js")
        self.assertEqual(st_sw, 200)
        self.assertEqual(sw_hdrs.get("Service-Worker-Allowed"), "/")
        self.assertIn("PRECACHE_URLS", sw_raw)

        st, login, _ = self.req("POST", "/api/auth/login", {"email": "demo@engfisica.br", "password": "engfisica2026"})
        self.assertEqual(st, 200)
        token = login["token"]

        st, ics, _ = self.req("GET", "/api/calendar/export.ics?university_id=ufscar&semester_start=2026-08-03&weeks=16", token=token)
        self.assertEqual(st, 200)
        self.assertIn("BEGIN:VCALENDAR", ics)
        self.assertIn("RRULE:FREQ=WEEKLY;COUNT=16", ics)
        self.assertIn("America/Sao_Paulo", ics)

    def test_cookie_session_csrf_protection_and_rate_limit(self):
        jar = http.cookiejar.CookieJar()
        opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))

        login_req = urllib.request.Request(
            f"http://127.0.0.1:{self.port}/api/auth/login",
            data=json.dumps({"email": "demo@engfisica.br", "password": "engfisica2026"}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with opener.open(login_req, timeout=5) as resp:
            self.assertEqual(resp.status, 200)

        cookies = {c.name: c.value for c in jar}
        self.assertIn("engfisica_sid", cookies)
        self.assertIn("engfisica_csrf", cookies)
        sid_cookie = [c for c in jar if c.name == "engfisica_sid"][0]
        self.assertTrue(sid_cookie.has_nonstandard_attr("HttpOnly") or "httponly" in str(sid_cookie._rest).lower())

        # Mutating request with cookie ONLY (no X-CSRF-Token) must fail with 403
        bad_req = urllib.request.Request(
            f"http://127.0.0.1:{self.port}/api/auth/profile",
            data=json.dumps({"weekly_study_goal": 25}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="PATCH",
        )
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            opener.open(bad_req, timeout=5)
        self.assertEqual(ctx.exception.code, 403)

        # With valid X-CSRF-Token header -> succeeds 200
        good_req = urllib.request.Request(
            f"http://127.0.0.1:{self.port}/api/auth/profile",
            data=json.dumps({"weekly_study_goal": 25}).encode("utf-8"),
            headers={"Content-Type": "application/json", "X-CSRF-Token": cookies["engfisica_csrf"]},
            method="PATCH",
        )
        with opener.open(good_req, timeout=5) as resp:
            self.assertEqual(resp.status, 200)

        # Rate limiter: 10 requests in window, 11th returns 429
        self.srv_mod.reset_rate_limiter()
        for _ in range(10):
            st, _, _ = self.req("POST", "/api/auth/login", {"email": "nope@test.br", "password": "wrong"})
            self.assertEqual(st, 401)
        st_429, _, _ = self.req("POST", "/api/auth/login", {"email": "nope@test.br", "password": "wrong"})
        self.assertEqual(st_429, 429)

    def test_full_google_oauth_pkce_sync_and_revoke(self):
        # Configure OAuth locally via localhost endpoint
        st, cfg_res, _ = self.req(
            "POST",
            "/api/auth/google/config",
            {"clientId": "test-client-id.apps.googleusercontent.com", "clientSecret": "GOCSPX-test-secret"},
        )
        self.assertEqual(st, 200)
        self.assertTrue(cfg_res["configured"])

        # Status never leaks client_secret
        st, status_res, _ = self.req("GET", "/api/auth/google/status")
        self.assertEqual(st, 200)
        self.assertTrue(status_res["configured"])
        self.assertNotIn("GOCSPX-test-secret", json.dumps(status_res))

        # Start OAuth flow (capture 302 redirect)
        jar = http.cookiejar.CookieJar()
        no_redir_opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar), _NoRedirect)
        try:
            no_redir_opener.open(f"http://127.0.0.1:{self.port}/api/auth/google/start?calendar=1&next=horarios", timeout=5)
            self.fail("Expected 302 redirect")
        except urllib.error.HTTPError as e:
            self.assertEqual(e.code, 302)
            loc = e.headers.get("Location")
            parsed_loc = urllib.parse.urlparse(loc)
            q = urllib.parse.parse_qs(parsed_loc.query)
            self.assertEqual(q["code_challenge_method"][0], "S256")
            self.assertIn("https://www.googleapis.com/auth/calendar.events", q["scope"][0])
            state = q["state"][0]

        # Mock Google HTTP calls for callback, calendar sync, and revoke
        created_gcal_events = []
        orig_post = self.srv_mod._google_http_post
        orig_get = self.srv_mod._google_http_get
        try:
            def mock_post(url, data_dict=None, json_body=None, headers=None):
                if "oauth2.googleapis.com/token" in url:
                    return 200, {
                        "access_token": "ya29.mock-access-token",
                        "refresh_token": "1//mock-refresh-token",
                        "expires_in": 3600,
                        "scope": "openid email profile https://www.googleapis.com/auth/calendar.events",
                    }
                if "calendar/v3/calendars/primary/events" in url:
                    created_gcal_events.append(json_body)
                    return 200, {"id": f"gcal_{len(created_gcal_events)}"}
                if "oauth2.googleapis.com/revoke" in url:
                    return 200, {}
                return 404, {}

            def mock_get(url, headers=None):
                if "openidconnect.googleapis.com/v1/userinfo" in url:
                    return 200, {
                        "sub": "google-sub-999",
                        "email": "estudante.google@usp.br",
                        "email_verified": True,
                        "name": "Mariana Física",
                        "picture": "https://lh3.googleusercontent.com/a/mock",
                    }
                if "calendar/v3/calendars/primary/events" in url:
                    return 200, {"items": []}
                return 404, {}

            self.srv_mod._google_http_post = mock_post
            self.srv_mod._google_http_get = mock_get

            # Hit callback
            try:
                no_redir_opener.open(
                    f"http://127.0.0.1:{self.port}/api/auth/google/callback?code=mock_code&state={urllib.parse.quote(state)}",
                    timeout=5,
                )
                self.fail("Expected 302 redirect from callback")
            except urllib.error.HTTPError as e:
                self.assertEqual(e.code, 302)
                self.assertIn("google_linked=1#horarios", e.headers.get("Location"))

            cookies = {c.name: c.value for c in jar}
            self.assertIn("engfisica_sid", cookies)
            self.assertIn("engfisica_csrf", cookies)

            # Verify tokens are encrypted in SQLite (no plaintext token in DB)
            with self.srv_mod.get_conn() as conn:
                row = conn.execute("SELECT * FROM google_tokens").fetchone()
                self.assertIsNotNone(row)
                self.assertNotIn("ya29.mock-access-token", row["access_token_enc"])
                self.assertNotIn("1//mock-refresh-token", row["refresh_token_enc"])

            # Add one schedule item & sync to mocked Google Calendar
            sched_req = urllib.request.Request(
                f"http://127.0.0.1:{self.port}/api/schedule",
                data=json.dumps({
                    "universityId": "ufscar",
                    "subjectId": "fmat",
                    "title": "Física Matemática",
                    "kind": "class",
                    "dayOfWeek": 1,
                    "startTime": "08:00",
                    "endTime": "10:00",
                }).encode("utf-8"),
                headers={"Content-Type": "application/json", "X-CSRF-Token": cookies["engfisica_csrf"]},
                method="POST",
            )
            with no_redir_opener.open(sched_req, timeout=5) as resp:
                self.assertEqual(resp.status, 201)

            sync_req = urllib.request.Request(
                f"http://127.0.0.1:{self.port}/api/calendar/google-sync",
                data=json.dumps({"universityId": "ufscar", "semesterStart": "2026-08-03", "weeks": 16}).encode("utf-8"),
                headers={"Content-Type": "application/json", "X-CSRF-Token": cookies["engfisica_csrf"]},
                method="POST",
            )
            with no_redir_opener.open(sync_req, timeout=5) as resp:
                sync_data = json.loads(resp.read().decode("utf-8"))
                self.assertEqual(sync_data["created"], 1)
                self.assertEqual(len(created_gcal_events), 1)

            # Revoke Google linkage
            rev_req = urllib.request.Request(
                f"http://127.0.0.1:{self.port}/api/auth/google/revoke",
                data=b"{}",
                headers={"Content-Type": "application/json", "X-CSRF-Token": cookies["engfisica_csrf"]},
                method="POST",
            )
            with no_redir_opener.open(rev_req, timeout=5) as resp:
                rev_data = json.loads(resp.read().decode("utf-8"))
                self.assertFalse(rev_data["user"]["google_connected"])
                self.assertFalse(rev_data["user"]["google_calendar_scope"])
        finally:
            self.srv_mod._google_http_post = orig_post
            self.srv_mod._google_http_get = orig_get

    def test_schedule_clearing_and_auto_purge_on_completed(self):
        st, reg, _ = self.req(
            "POST",
            "/api/auth/register",
            {
                "name": "Agenda Teste",
                "email": "agenda.teste@ufscar.br",
                "password": "SenhaForte123!",
                "university_id": "ufscar",
                "current_period": 5,
            },
        )
        self.assertEqual(st, 201)
        token = reg["token"]

        # Mark fmat & fmod as in_progress, c1 as completed
        st, _, _ = self.req(
            "PUT",
            "/api/progress",
            {
                "universityId": "ufscar",
                "items": [
                    {"subjectId": "c1", "status": "completed"},
                    {"subjectId": "fmat", "status": "in_progress"},
                    {"subjectId": "fmod", "status": "in_progress"},
                ],
            },
            token=token,
        )
        self.assertEqual(st, 200)

        # Bulk insert 4 schedule items (class + study)
        st, _, _ = self.req(
            "POST",
            "/api/schedule/bulk",
            {
                "universityId": "ufscar",
                "items": [
                    {"subjectId": "fmat", "title": "Física Matemática", "kind": "class", "dayOfWeek": 1, "startTime": "08:00", "endTime": "10:00"},
                    {"subjectId": "fmat", "title": "Estudo FMat", "kind": "study", "dayOfWeek": 2, "startTime": "14:00", "endTime": "16:00"},
                    {"subjectId": "fmod", "title": "Física Moderna", "kind": "class", "dayOfWeek": 3, "startTime": "10:00", "endTime": "12:00"},
                    {"subjectId": "c1", "title": "Cálculo I (antiga)", "kind": "class", "dayOfWeek": 4, "startTime": "08:00", "endTime": "10:00"},
                ],
            },
            token=token,
        )
        self.assertEqual(st, 201)

        # 1. Clear scope=study -> removes Estudo FMat (1 item)
        st, res, _ = self.req("DELETE", "/api/schedule?university_id=ufscar&scope=study", token=token)
        self.assertEqual(st, 200)
        self.assertEqual(res["deleted"], 1)

        # 2. Clear scope=completed -> removes Cálculo I (1 item)
        st, res, _ = self.req("DELETE", "/api/schedule?university_id=ufscar&scope=completed", token=token)
        self.assertEqual(st, 200)
        self.assertEqual(res["deleted"], 1)

        # 3. Mark fmat as completed via PUT /api/progress -> auto-purges fmat schedule (1 item)
        st, prog_res, _ = self.req(
            "PUT",
            "/api/progress",
            {"universityId": "ufscar", "subjectId": "fmat", "status": "completed"},
            token=token,
        )
        self.assertEqual(st, 200)
        self.assertEqual(prog_res["removedScheduleCount"], 1)

        # 4. Change fmod to pending, then clear scope=non_in_progress -> removes fmod (1 item)
        st, _, _ = self.req(
            "PUT",
            "/api/progress",
            {"universityId": "ufscar", "subjectId": "fmod", "status": "pending"},
            token=token,
        )
        self.assertEqual(st, 200)
        st, res, _ = self.req("DELETE", "/api/schedule?university_id=ufscar&scope=non_in_progress", token=token)
        self.assertEqual(st, 200)
        self.assertEqual(res["deleted"], 1)

        # Verify schedule is now empty; add 1 item and test scope=all
        st, _, _ = self.req(
            "POST",
            "/api/schedule",
            {"universityId": "ufscar", "title": "Bloco Livre", "kind": "study", "dayOfWeek": 5, "startTime": "15:00", "endTime": "16:30"},
            token=token,
        )
        self.assertEqual(st, 201)
        st, res, _ = self.req("DELETE", "/api/schedule?university_id=ufscar&scope=all", token=token)
        self.assertEqual(st, 200)
        self.assertEqual(res["deleted"], 1)

    def test_pomodoro_study_sessions_crud_and_state(self):
        st, body, _ = self.req(
            "POST",
            "/api/auth/register",
            {"name": "Estudante Pomodoro", "email": "pomo@engfisica.br", "password": "StrongPassword!1", "university_id": "ufscar", "current_period": 5},
        )
        self.assertEqual(st, 201)
        token = body["token"]

        # Create Pomodoro session and manual session
        st, created, _ = self.req(
            "POST",
            "/api/study-sessions",
            {
                "universityId": "ufscar",
                "subjectId": "fmat",
                "subjectName": "Física Matemática",
                "subjectCode": "FIS-501",
                "durationMinutes": 25,
                "mode": "pomodoro",
                "cycles": 1,
                "notes": "Integrais de contorno",
            },
            token=token,
        )
        self.assertEqual(st, 201)
        sid = created["session"]["id"]
        self.assertEqual(created["session"]["durationMinutes"], 25)

        st, created2, _ = self.req(
            "POST",
            "/api/study-sessions",
            {
                "universityId": "ufscar",
                "subjectId": "fmod",
                "subjectName": "Física Moderna",
                "subjectCode": "FIS-502",
                "durationMinutes": 45,
                "mode": "manual",
                "cycles": 1,
                "notes": "Leitura cap. 3",
            },
            token=token,
        )
        self.assertEqual(st, 201)

        # GET /api/state returns both studySessions
        st, state, _ = self.req("GET", "/api/state?university_id=ufscar", token=token)
        self.assertEqual(st, 200)
        self.assertEqual(len(state["studySessions"]), 2)

        # Delete single session
        st, _, _ = self.req("DELETE", f"/api/study-sessions/{sid}", token=token)
        self.assertEqual(st, 200)
        st, state, _ = self.req("GET", "/api/state?university_id=ufscar", token=token)
        self.assertEqual(len(state["studySessions"]), 1)

        # Clear remaining sessions
        st, cleared, _ = self.req("DELETE", "/api/study-sessions?university_id=ufscar", token=token)
        self.assertEqual(st, 200)
        self.assertEqual(cleared["deleted"], 1)

        # Test stopwatch mode + PATCH retroactive edit + PUT /api/focus-tracker
        st, sw_res, _ = self.req(
            "POST",
            "/api/study-sessions",
            {
                "universityId": "ufscar",
                "subjectId": "fmat",
                "subjectName": "Física Matemática",
                "categoryId": "cat_lab",
                "taskId": "task_1",
                "durationMinutes": 60,
                "mode": "stopwatch",
                "notes": "Experimento inicial",
            },
            token=token,
        )
        self.assertEqual(st, 201)
        sw_id = sw_res["session"]["id"]
        self.assertEqual(sw_res["session"]["mode"], "stopwatch")
        self.assertEqual(sw_res["session"]["categoryId"], "cat_lab")

        st, patched, _ = self.req(
            "PATCH",
            f"/api/study-sessions/{sw_id}",
            {"durationMinutes": 45, "notes": "Ajustado -15m"},
            token=token,
        )
        self.assertEqual(st, 200)
        self.assertEqual(patched["session"]["durationMinutes"], 45)
        self.assertEqual(patched["session"]["notes"], "Ajustado -15m")

        st, ft_res, _ = self.req(
            "PUT",
            "/api/focus-tracker",
            {
                "universityId": "ufscar",
                "categories": [{"id": "cat_lab", "name": "Lab", "icon": "🔬", "color": "#10b981"}],
                "goals": [{"id": "g1", "title": "6h Lab", "rule": "min", "period": "weekly", "targetType": "category", "targetKey": "cat_lab", "targetMinutes": 360}],
                "tasks": [{"id": "task_1", "title": "Lista 1", "categoryId": "cat_lab", "estimatedMinutes": 90, "recurrence": "weekly", "completed": False}],
            },
            token=token,
        )
        self.assertEqual(st, 200)
        st, state2, _ = self.req("GET", "/api/state?university_id=ufscar", token=token)
        self.assertEqual(st, 200)
        self.assertEqual(len(state2["focusTracker"]["goals"]), 1)
        self.assertEqual(len(state2["focusTracker"]["tasks"]), 1)


class TestPackagingAndLauncher(unittest.TestCase):
    def test_ico_asset_and_relative_pages_paths(self):
        ico = ROOT / "assets" / "engfisica.ico"
        self.assertTrue(ico.exists())
        raw = ico.read_bytes()
        self.assertTrue(raw.startswith(b"\x00\x00\x01\x00"))

        icns = ROOT / "assets" / "engfisica.icns"
        self.assertTrue(icns.exists())
        self.assertTrue(icns.read_bytes().startswith(b"icns"))

        html = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
        self.assertIn("./css/styles.css", html)
        self.assertIn("./js/app.js", html)

        api_js = (ROOT / "web" / "js" / "api.js").read_text(encoding="utf-8")
        self.assertIn("./data/catalog.json", api_js)
        self.assertIn("./data/universities.json", api_js)

    def test_offline_pwa_manifest_icons_and_sw(self):
        manifest_path = ROOT / "web" / "manifest.json"
        self.assertTrue(manifest_path.exists())
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        self.assertEqual(manifest["start_url"], "./")
        self.assertEqual(manifest["scope"], "./")
        self.assertEqual(manifest["display"], "standalone")
        for icon in manifest["icons"]:
            icon_file = (ROOT / "web" / icon["src"].lstrip("./")).resolve()
            self.assertTrue(icon_file.exists(), icon["src"])
            self.assertTrue(icon_file.read_bytes().startswith(b"\x89PNG\r\n\x1a\n"))

        apple_icon = ROOT / "web" / "icons" / "apple-touch-icon.png"
        self.assertTrue(apple_icon.exists())
        self.assertTrue(apple_icon.read_bytes().startswith(b"\x89PNG\r\n\x1a\n"))

        sw_js = (ROOT / "web" / "sw.js").read_text(encoding="utf-8")
        for asset in (
            "./js/app.js",
            "./js/api.js",
            "./js/google-auth.js",
            "./js/physics-bg.js",
            "./js/pomodoro.js",
            "./js/credits.js",
            "./js/novidades.js",
            "./js/privacidade.js",
            "./js/termos.js",
            "./novidades.html",
            "./privacidade.html",
            "./termos.html",
            "./data/catalog.json",
            "./data/universities.json",
            "./data/changelog.json",
            "./data/google-public-config.json",
            "./css/styles.css",
        ):
            self.assertIn(asset, sw_js)
        self.assertIn('"/api/"', sw_js)
        self.assertTrue((ROOT / "web" / "js" / "physics-bg.js").exists())
        self.assertTrue((ROOT / "web" / "js" / "pomodoro.js").exists())
        self.assertTrue((ROOT / "web" / "js" / "credits.js").exists())
        self.assertTrue((ROOT / "web" / "js" / "google-auth.js").exists())
        self.assertTrue((ROOT / "web" / "novidades.html").exists())
        self.assertTrue((ROOT / "web" / "privacidade.html").exists())
        self.assertTrue((ROOT / "web" / "termos.html").exists())
        self.assertTrue((ROOT / "web" / "js" / "termos.js").exists())
        pub_cfg = json.loads((ROOT / "web" / "data" / "google-public-config.json").read_text(encoding="utf-8"))
        self.assertTrue(pub_cfg["clientId"].endswith(".apps.googleusercontent.com"))
        self.assertNotIn("clientSecret", pub_cfg)
        self.assertNotIn("client_secret", pub_cfg)
        changelog = json.loads((ROOT / "web" / "data" / "changelog.json").read_text(encoding="utf-8"))
        self.assertGreaterEqual(len(changelog["entries"]), 5)

        html = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
        self.assertNotIn("https://accounts.google.com/gsi/client", html)
        self.assertIn('id="physics-bg-canvas"', html)
        self.assertIn('id="pomo-mini-bar"', html)
        self.assertIn('rel="manifest"', html)
        self.assertIn("apple-mobile-web-app-capable", html)
        self.assertIn("apple-touch-icon", html)

        self.assertTrue((ROOT / "Abrir_EngFisica_macOS.command").exists())
        self.assertTrue((ROOT / "Abrir_EngFisica_Linux.sh").exists())
        self.assertTrue((ROOT / "scripts" / "build_macos.sh").exists())
        self.assertTrue((ROOT / "scripts" / "build_linux.sh").exists())

    def test_oauth_config_encrypted_at_rest_and_no_secret_in_repo(self):
        import sys
        sys.path.insert(0, str(ROOT))
        import server as srv

        old_db = os.environ.get("ENGFISICA_DB_PATH")
        old_secret_env = os.environ.pop("GOOGLE_CLIENT_SECRET", None)
        with tempfile.TemporaryDirectory() as tmp:
            os.environ["ENGFISICA_DB_PATH"] = str(Path(tmp) / "enc.db")
            srv.save_google_oauth_config("demo-cid.apps.googleusercontent.com", "SECRET-TEST-VALUE-999")
            raw_text = (Path(tmp) / "oauth_config.json").read_text(encoding="utf-8")
            self.assertIn("client_secret_enc", raw_text)
            self.assertNotIn("SECRET-TEST-VALUE-999", raw_text)
            loaded = srv.load_google_oauth_config()
            self.assertTrue(loaded["configured"])
            self.assertEqual(loaded["client_secret"], "SECRET-TEST-VALUE-999")
        if old_db is not None:
            os.environ["ENGFISICA_DB_PATH"] = old_db
        else:
            os.environ.pop("ENGFISICA_DB_PATH", None)
        if old_secret_env is not None:
            os.environ["GOOGLE_CLIENT_SECRET"] = old_secret_env

        # Ensure no Google OAuth Client Secret prefix exists in tracked repo files
        for rel in ("web", "server.py", "launcher.py", "README.md", ".github"):
            target = ROOT / rel
            files = [target] if target.is_file() else [p for p in target.rglob("*") if p.is_file() and p.suffix in (".html", ".js", ".css", ".json", ".py", ".md", ".yml")]
            for f in files:
                content = f.read_text(encoding="utf-8", errors="ignore")
                self.assertNotIn("GOCSPX-", content, f"Secret pattern found in {f}")

    def test_brazil_map_and_courses_stats_datasets(self):
        map_data = json.loads((ROOT / "web" / "data" / "brazil-map.json").read_text(encoding="utf-8"))
        self.assertEqual(len(map_data["states"]), 27)
        for st in map_data["states"]:
            self.assertEqual(len(st["uf"]), 2)
            self.assertTrue(st["path"].startswith("M"))

        stats_data = json.loads((ROOT / "web" / "data" / "courses-stats.json").read_text(encoding="utf-8"))
        univ_data = json.loads((ROOT / "web" / "data" / "universities.json").read_text(encoding="utf-8"))
        expected_ids = {u["id"] for u in univ_data["universities"]}
        actual_ids = {u["id"] for u in stats_data["universities"]}
        self.assertEqual(actual_ids, expected_ids)

        for u in stats_data["universities"]:
            self.assertTrue(u["courseUrl"].startswith("https://"))
            self.assertTrue(u["admissionUrl"].startswith("https://"))
            self.assertGreaterEqual(len(u["photos"]), 2)
            for ph in u["photos"]:
                rel = ph["src"].lstrip("./")
                self.assertTrue((ROOT / "web" / rel).exists(), f"Missing local campus asset: {rel}")
            self.assertGreaterEqual(len(u["egressosEmpresas"]), 3)
            ativos = u["metrics"]["ativos"]
            for dim in ("genero", "corRaca", "tipoIngresso"):
                self.assertEqual(sum(x["count"] for x in u["demographics"][dim]), ativos, f"{u['id']} {dim}")

        sw_js = (ROOT / "web" / "sw.js").read_text(encoding="utf-8")
        for asset in ("./js/brazil-map.js", "./js/course-stats.js", "./data/brazil-map.json", "./data/courses-stats.json"):
            self.assertIn(asset, sw_js)

    def test_world_map_and_universities_datasets(self):
        wmap = json.loads((ROOT / "web" / "data" / "world-map.json").read_text(encoding="utf-8"))
        self.assertGreaterEqual(len(wmap["countries"]), 150)
        for ct in wmap["countries"]:
            self.assertTrue(ct["path"].startswith("M"))

        wuni = json.loads((ROOT / "web" / "data" / "world-universities.json").read_text(encoding="utf-8"))
        self.assertGreaterEqual(len(wuni["universities"]), 24)
        continents = {u["continent"] for u in wuni["universities"]}
        for expected in ("América do Sul", "América do Norte", "Europa", "Ásia", "Oceania", "África"):
            self.assertIn(expected, continents)

        for u in wuni["universities"]:
            self.assertTrue(u["courseUrl"].startswith("https://"))
            self.assertTrue(u["admissionUrl"].startswith("https://"))
            self.assertIn(u.get("matchType"), ("exact", "equivalent"))
            self.assertTrue(len(u.get("equivalenceNote", "")) >= 20)
            self.assertTrue(len(u.get("courseDetails", "")) >= 20)
            self.assertGreaterEqual(len(u.get("admissionSteps", [])), 2)
            self.assertGreaterEqual(len(u.get("photos", [])), 1)
            for ph in u["photos"]:
                rel = ph["src"].lstrip("./")
                fpath = ROOT / "web" / rel
                self.assertTrue(fpath.exists(), f"Missing world asset: {rel}")
                if fpath.suffix == ".svg":
                    import xml.etree.ElementTree as ET
                    ET.fromstring(fpath.read_text(encoding="utf-8"))

        non_card_count = sum(
            1
            for u in wuni["universities"]
            if any(ph["src"].endswith((".jpg", ".png")) or "-logo." in ph["src"] for ph in u.get("photos", []))
        )
        self.assertGreaterEqual(non_card_count, 20, "Expected at least 20 world universities with real campus photos or official logos")

        sw_js = (ROOT / "web" / "sw.js").read_text(encoding="utf-8")
        for asset in ("./js/world-map.js", "./data/world-map.json", "./data/world-universities.json", "./novidades.html", "./privacidade.html", "./termos.html"):
            self.assertIn(asset, sw_js)

        for page in ("novidades.html", "privacidade.html", "termos.html"):
            html = (ROOT / "web" / page).read_text(encoding="utf-8")
            for link in ("./#mapa", "./#mundo", "./#dados", "./#downloads", "./novidades.html", "./privacidade.html", "./termos.html"):
                self.assertIn(link, html, f"Missing unified nav link {link} in {page}")

        views_js = (ROOT / "web" / "js" / "views.js").read_text(encoding="utf-8")
        app_js = (ROOT / "web" / "js" / "app.js").read_text(encoding="utf-8")
        self.assertIn('id="downloads"', views_js)
        self.assertIn("https://github.com/brunohdmacedo/engfisica/releases", views_js)
        self.assertIn("xattr -cr /Applications/EngFisicaBrasil.app", views_js)
        self.assertIn("xattr -cr /Applications/EngFisicaBrasil.app", app_js)
        self.assertIn("-Android.apk", views_js)
        self.assertIn("-iOS-unsigned.ipa", views_js)

    def test_mobile_capacitor_and_datalog_release_sync(self):
        import subprocess
        import sys

        changelog = json.loads((ROOT / "web" / "data" / "changelog.json").read_text(encoding="utf-8"))
        expected_tag = changelog["entries"][0]["version"]

        tag = subprocess.check_output([sys.executable, str(ROOT / "scripts" / "get_version.py"), "--tag"], text=True).strip()
        semver = subprocess.check_output([sys.executable, str(ROOT / "scripts" / "get_version.py"), "--semver"], text=True).strip()
        code = int(subprocess.check_output([sys.executable, str(ROOT / "scripts" / "get_version.py"), "--code"], text=True).strip())
        notes = subprocess.check_output([sys.executable, str(ROOT / "scripts" / "get_version.py"), "--notes"], text=True)

        self.assertEqual(tag, expected_tag)
        self.assertRegex(semver, r"^\d+\.\d+\.\d+$")
        self.assertGreater(code, 10000)
        self.assertIn(expected_tag, notes)
        self.assertIn("xattr -cr /Applications/EngFisicaBrasil.app", notes)

        cap_pkg = json.loads((ROOT / "mobile" / "package.json").read_text(encoding="utf-8"))
        cap_cfg = json.loads((ROOT / "mobile" / "capacitor.config.json").read_text(encoding="utf-8"))
        self.assertIn("@capacitor/android", cap_pkg["dependencies"])
        self.assertIn("@capacitor/ios", cap_pkg["dependencies"])
        self.assertEqual(cap_cfg["appId"], "br.engfisica.app")
        self.assertEqual(cap_cfg["webDir"], "www")

        wf = (ROOT / ".github" / "workflows" / "build-desktop.yml").read_text(encoding="utf-8")
        for job_name in ("build-windows:", "build-macos:", "build-linux:", "build-android:", "build-ios:", "publish-release:"):
            self.assertIn(job_name, wf)
        self.assertIn("tag_name: ${{ needs.test.outputs.version }}", wf)

    def test_social_youtube_and_instagram_feed(self):
        feed = json.loads((ROOT / "web" / "data" / "social-feed.json").read_text(encoding="utf-8"))
        self.assertEqual(feed["youtube"]["handle"], "@brunohdmacedo")
        self.assertEqual(feed["instagram"]["handle"], "@brunohdmacedo")
        self.assertGreaterEqual(len(feed["youtube"]["videos"]), 6)
        self.assertGreaterEqual(len(feed["instagram"]["posts"]), 8)
        for v in feed["youtube"]["videos"]:
            self.assertTrue(v["url"].startswith("https://www.youtube.com/watch?v="))
            rel = v["thumbnail"].lstrip("./")
            self.assertTrue((ROOT / "web" / rel).exists(), f"Missing YT thumbnail: {rel}")
        for p in feed["instagram"]["posts"]:
            self.assertTrue(p["url"].startswith("https://www.instagram.com/brunohdmacedo"))
            self.assertIn("/embed/", p.get("embedUrl", ""))
            rel = p["image"].lstrip("./")
            fpath = ROOT / "web" / rel
            self.assertTrue(fpath.exists(), f"Missing IG image: {rel}")
            self.assertGreater(fpath.stat().st_size, 2000, f"IG image too small: {rel}")

        sync_wf = (ROOT / ".github" / "workflows" / "sync-social.yml").read_text(encoding="utf-8")
        self.assertIn("INSTAGRAM_ACCESS_TOKEN", sync_wf)
        self.assertIn("scripts/sync_social_feed.py", sync_wf)

    def test_launcher_self_check(self):
        import sys
        sys.path.insert(0, str(ROOT))
        import launcher
        self.assertEqual(launcher.run_self_check(), 0)


if __name__ == "__main__":
    unittest.main()


class TestUpdateCheck(unittest.TestCase):
    def _rel(self, tag):
        base = "https://github.com/brunohdmacedo/engfisica/releases/download/" + tag + "/"
        return {"tag_name": tag, "html_url": "https://github.com/x/y", "assets": [
            {"name": "EngFisicaBrasil-" + tag + "-Windows-x64.zip", "browser_download_url": base + "w.zip", "digest": "sha256:" + "b" * 64},
            {"name": "EngFisicaBrasil-" + tag + "-macOS.dmg", "browser_download_url": base + "m.dmg", "digest": "sha256:" + "c" * 64},
            {"name": "EngFisicaBrasil-" + tag + "-Linux-x64.tar.gz", "browser_download_url": "https://evil.example/l.tgz", "digest": ""}]}

    def test_newer_version_is_offered_per_platform(self):
        import server as s
        self.assertIsNone(s.check_update("v1.14", "win32", lambda u: self._rel("v1.14")))
        self.assertIsNone(s.check_update("v1.14", "win32", lambda u: self._rel("v1.9")))
        r = s.check_update("v1.14", "win32", lambda u: self._rel("v1.15"))
        self.assertEqual(r["version"], "v1.15")
        self.assertTrue(r["name"].endswith("Windows-x64.zip"))
        self.assertEqual(r["sha256"], "b" * 64)
        self.assertTrue(s.check_update("v1.14", "darwin", lambda u: self._rel("v1.15"))["name"].endswith("macOS.dmg"))

    def test_download_url_outside_release_is_dropped(self):
        import server as s
        r = s.check_update("v1.14", "linux", lambda u: self._rel("v1.15"))
        self.assertEqual(r["url"], "")
        self.assertTrue(r["page"])
