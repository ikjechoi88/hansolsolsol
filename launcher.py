import subprocess
import sys
import time
import webbrowser
import os
import threading
import tkinter as tk
from tkinter import ttk, messagebox

APP_FILE = "app.py"
URL = "http://localhost:8501"
REQUIRED = ["streamlit", "yfinance", "pandas", "plotly", "openpyxl", "kaleido"]

process = None


def install_packages(log):
    log("패키지 설치 확인 중...\n")
    missing = []
    for pkg in REQUIRED:
        result = subprocess.run(
            [sys.executable, "-m", "pip", "show", pkg],
            capture_output=True, text=True
        )
        if result.returncode != 0:
            missing.append(pkg)

    if missing:
        log(f"설치가 필요한 패키지: {', '.join(missing)}\n")
        for pkg in missing:
            log(f"  설치 중: {pkg} ...\n")
            subprocess.run(
                [sys.executable, "-m", "pip", "install", pkg, "-q"],
                capture_output=True
            )
            log(f"  완료: {pkg}\n")
    else:
        log("모든 패키지가 설치되어 있습니다.\n")


def run_app(text_widget, status_label, start_btn, stop_btn):
    global process

    def log(msg):
        text_widget.config(state="normal")
        text_widget.insert("end", msg)
        text_widget.see("end")
        text_widget.config(state="disabled")

    start_btn.config(state="disabled")
    status_label.config(text="상태: 준비 중...", foreground="#f0a500")

    install_packages(log)

    log("\nStreamlit 서버 시작 중...\n")
    status_label.config(text="상태: 서버 시작 중...", foreground="#f0a500")

    script_dir = os.path.dirname(os.path.abspath(__file__))
    process = subprocess.Popen(
        [sys.executable, "-m", "streamlit", "run", APP_FILE,
         "--server.headless", "true",
         "--browser.gatherUsageStats", "false"],
        cwd=script_dir,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
    )

    time.sleep(3)

    if process.poll() is None:
        log(f"브라우저 열기: {URL}\n")
        webbrowser.open(URL)
        status_label.config(text="상태: 실행 중", foreground="#4caf50")
        stop_btn.config(state="normal")
    else:
        log("서버 시작 실패.\n")
        status_label.config(text="상태: 오류", foreground="#f44336")
        start_btn.config(state="normal")
        return

    for line in process.stdout:
        log(line)

    log("\n서버가 종료되었습니다.\n")
    status_label.config(text="상태: 중지됨", foreground="#aaaaaa")
    start_btn.config(state="normal")
    stop_btn.config(state="disabled")


def start(text_widget, status_label, start_btn, stop_btn):
    t = threading.Thread(
        target=run_app,
        args=(text_widget, status_label, start_btn, stop_btn),
        daemon=True,
    )
    t.start()


def stop(status_label, start_btn, stop_btn):
    global process
    if process and process.poll() is None:
        process.terminate()
        status_label.config(text="상태: 중지됨", foreground="#aaaaaa")
        stop_btn.config(state="disabled")
        start_btn.config(state="normal")


def open_browser():
    webbrowser.open(URL)


def build_ui():
    root = tk.Tk()
    root.title("국내 주식 대시보드 런처")
    root.geometry("620x420")
    root.resizable(False, False)
    root.configure(bg="#1e1e2e")

    # 타이틀
    tk.Label(root, text="📈 국내 주식 대시보드",
             font=("맑은 고딕", 16, "bold"),
             bg="#1e1e2e", fg="#ffffff").pack(pady=(20, 4))
    tk.Label(root, text="Streamlit 기반 주가 조회 웹앱",
             font=("맑은 고딕", 9),
             bg="#1e1e2e", fg="#888888").pack()

    # 상태
    status_label = tk.Label(root, text="상태: 대기 중",
                             font=("맑은 고딕", 10),
                             bg="#1e1e2e", fg="#aaaaaa")
    status_label.pack(pady=(12, 4))

    # 버튼 영역
    btn_frame = tk.Frame(root, bg="#1e1e2e")
    btn_frame.pack(pady=4)

    style_btn = dict(font=("맑은 고딕", 10, "bold"),
                     width=14, height=1, relief="flat", cursor="hand2")

    start_btn = tk.Button(btn_frame, text="▶  서버 시작",
                          bg="#4caf50", fg="white",
                          activebackground="#388e3c", **style_btn)
    stop_btn = tk.Button(btn_frame, text="■  서버 중지",
                         bg="#f44336", fg="white",
                         activebackground="#c62828",
                         state="disabled", **style_btn)
    browser_btn = tk.Button(btn_frame, text="🌐  브라우저 열기",
                            bg="#1976d2", fg="white",
                            activebackground="#0d47a1",
                            command=open_browser, **style_btn)

    start_btn.grid(row=0, column=0, padx=6)
    stop_btn.grid(row=0, column=1, padx=6)
    browser_btn.grid(row=0, column=2, padx=6)

    start_btn.config(command=lambda: start(log_box, status_label, start_btn, stop_btn))
    stop_btn.config(command=lambda: stop(status_label, start_btn, stop_btn))

    # 로그 창
    log_frame = tk.Frame(root, bg="#1e1e2e")
    log_frame.pack(padx=16, pady=(10, 4), fill="both", expand=True)

    scrollbar = tk.Scrollbar(log_frame)
    scrollbar.pack(side="right", fill="y")

    log_box = tk.Text(log_frame, height=10,
                      bg="#12121f", fg="#cccccc",
                      font=("Consolas", 9),
                      state="disabled",
                      yscrollcommand=scrollbar.set,
                      relief="flat", padx=6, pady=4)
    log_box.pack(fill="both", expand=True)
    scrollbar.config(command=log_box.yview)

    tk.Label(root, text=f"접속 주소: {URL}",
             font=("Consolas", 9),
             bg="#1e1e2e", fg="#555577").pack(pady=(0, 12))

    root.protocol("WM_DELETE_WINDOW", lambda: (stop(status_label, start_btn, stop_btn), root.destroy()))
    root.mainloop()


if __name__ == "__main__":
    build_ui()
