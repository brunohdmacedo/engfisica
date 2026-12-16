#!/usr/bin/env python3
"""
Desktop launcher for EngFísica Brasil (bundled into EngFisicaBrasil.exe via PyInstaller).
Starts the local HTTP + SQLite server, opens the browser, and shows a compact control window.
"""

import argparse
import os
import socket
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
import webbrowser
from pathlib import Path

import server as srv


def find_available_port(preferred: int = 8765) -> int:
    for port in [preferred, *range(preferred + 1, preferred + 30)]:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind(("127.0.0.1", port))
                return port
            except OSError:
                continue
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def open_app_browser(url: str):
    if sys.platform == "win32":
        for browser in ("msedge.exe", "chrome.exe"):
            try:
                subprocess.Popen(
                    ["cmd", "/c", "start", "", browser, f"--app={url}"],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
                return
            except Exception:
                pass
    elif sys.platform.startswith("linux"):
        for browser in ("google-chrome", "chromium", "chromium-browser", "brave-browser"):
            try:
                subprocess.Popen(
                    [browser, f"--app={url}"],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
                return
            except Exception:
                pass
    webbrowser.open(url, new=1)


def open_data_folder(folder: Path):
    folder.mkdir(parents=True, exist_ok=True)
    if sys.platform == "win32":
        os.startfile(str(folder))  # type: ignore[attr-defined]
    elif sys.platform == "darwin":
        subprocess.Popen(["open", str(folder)])
    else:
        subprocess.Popen(["xdg-open", str(folder)])


def run_self_check() -> int:
    assert (srv.WEB_DIR / "index.html").exists(), f"Missing web/index.html in {srv.WEB_DIR}"
    assert (srv.WEB_DIR / "data" / "catalog.json").exists(), "Missing web/data/catalog.json"
    assert (srv.WEB_DIR / "data" / "universities.json").exists(), "Missing web/data/universities.json"

    with tempfile.TemporaryDirectory() as tmp:
        os.environ["ENGFISICA_DB_PATH"] = str(Path(tmp) / "smoke.db")
        os.environ["ENGFISICA_QUIET"] = "1"
        httpd = srv.create_server("127.0.0.1", 0)
        port = httpd.server_address[1]
        t = threading.Thread(target=httpd.serve_forever, daemon=True)
        t.start()
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/health", timeout=5) as resp:
                assert resp.status == 200
                body = resp.read().decode("utf-8")
                assert '"ok": true' in body.lower()
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=5) as resp:
                assert resp.status == 200
        finally:
            httpd.shutdown()
            httpd.server_close()

    print("EngFísica Brasil --check OK")
    return 0


def launch_gui(url: str, data_dir: Path, httpd):
    import tkinter as tk

    root = tk.Tk()
    root.title("EngFísica Brasil — Windows / macOS / Linux")
    root.geometry("440x295")
    root.resizable(False, False)
    root.configure(bg="#0b1020")

    frame = tk.Frame(root, bg="#0b1020", padx=18, pady=16)
    frame.pack(fill="both", expand=True)

    tk.Label(
        frame,
        text="EngFísica Brasil",
        font=("Segoe UI", 14, "bold"),
        fg="#f1f5f9",
        bg="#0b1020",
    ).pack(anchor="w")

    tk.Label(
        frame,
        text=f"Servidor local ativo em:\n{url}",
        font=("Consolas", 9),
        fg="#38bdf8",
        bg="#0b1020",
        justify="left",
    ).pack(anchor="w", pady=(6, 12))

    btn_open = tk.Button(
        frame,
        text="Abrir Aplicativo no Navegador",
        command=lambda: open_app_browser(url),
        bg="#38bdf8",
        fg="#08101e",
        font=("Segoe UI", 10, "bold"),
        relief="flat",
        padx=10,
        pady=6,
        cursor="hand2",
    )
    btn_open.pack(fill="x", pady=(0, 8))

    row = tk.Frame(frame, bg="#0b1020")
    row.pack(fill="x")

    tk.Button(
        row,
        text="Pasta de Dados",
        command=lambda: open_data_folder(data_dir),
        bg="#192544",
        fg="#f1f5f9",
        relief="flat",
        padx=10,
        pady=5,
        cursor="hand2",
    ).pack(side="left", expand=True, fill="x", padx=(0, 5))

    def shutdown_and_exit():
        try:
            httpd.shutdown()
            httpd.server_close()
        except Exception:
            pass
        root.destroy()

    tk.Button(
        row,
        text="Encerrar Aplicativo",
        command=shutdown_and_exit,
        bg="#7f1d1d",
        fg="#fecaca",
        relief="flat",
        padx=10,
        pady=5,
        cursor="hand2",
    ).pack(side="right", expand=True, fill="x", padx=(5, 0))

    row2 = tk.Frame(frame, bg="#0b1020")
    row2.pack(fill="x", pady=(8, 0))

    tk.Button(
        row2,
        text="Sobre, Créditos & Datalog",
        command=lambda: open_app_browser(f"{url}novidades.html"),
        bg="#121c34",
        fg="#5eead4",
        relief="flat",
        padx=10,
        pady=5,
        cursor="hand2",
    ).pack(side="left", expand=True, fill="x", padx=(0, 5))

    tk.Button(
        row2,
        text="Autor (brunohdmacedo.tech)",
        command=lambda: webbrowser.open("https://brunohdmacedo.tech/", new=2),
        bg="#121c34",
        fg="#93c5fd",
        relief="flat",
        padx=10,
        pady=5,
        cursor="hand2",
    ).pack(side="right", expand=True, fill="x", padx=(5, 0))

    tk.Label(
        frame,
        text="© 2026 Capivatech por Bruno H. D. Macedo · Código livre sob AGPL-3.0\nEngenharia Física & PPGFISA · UNILA · e^(iπ) + 1 = 0",
        font=("Segoe UI", 8),
        fg="#94a3b8",
        bg="#0b1020",
        justify="center",
    ).pack(side="bottom", pady=(12, 0))

    root.protocol("WM_DELETE_WINDOW", shutdown_and_exit)
    root.mainloop()


def main():
    parser = argparse.ArgumentParser(description="Launcher EngFísica Brasil")
    parser.add_argument("--port", type=int, default=int(os.environ.get("PORT", "8765")))
    parser.add_argument("--headless", action="store_true", help="Executa sem janela gráfica")
    parser.add_argument("--check", action="store_true", help="Executa verificação rápida e encerra")
    args = parser.parse_args()

    if args.check:
        raise SystemExit(run_self_check())

    port = find_available_port(args.port)
    httpd = srv.create_server("127.0.0.1", port)
    url = f"http://127.0.0.1:{port}/"
    data_dir = srv.get_data_dir()

    server_thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    server_thread.start()

    threading.Timer(0.45, lambda: open_app_browser(url)).start()

    if args.headless:
        print(f"EngFísica Brasil rodando em {url} (Ctrl+C para encerrar)")
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            httpd.shutdown()
            httpd.server_close()
        return

    try:
        launch_gui(url, data_dir, httpd)
    except Exception:
        print(f"EngFísica Brasil rodando em {url} (Ctrl+C para encerrar)")
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            httpd.shutdown()
            httpd.server_close()


if __name__ == "__main__":
    main()
