"""SuperSafe desktop window (Tkinter, no extra dependencies)."""
from __future__ import annotations

import os
import queue
import re
import sys
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from . import __version__, engine, firmware, guide, planner
from .i18n import LANG, fix, human, t

COLORS = {"BLOCK": "#C62828", "CONFIRM": "#E65100", "INFO": "#2E7D32"}
ICONS = {"BLOCK": "✖", "CONFIRM": "⚠", "INFO": "✔"}


def _work_area(screen_h: int) -> tuple[int, int]:
    """(top, height) of the screen area not covered by the taskbar."""
    if sys.platform == "win32":
        try:
            import ctypes
            from ctypes import wintypes
            r = wintypes.RECT()
            if ctypes.windll.user32.SystemParametersInfoW(0x30, 0, ctypes.byref(r), 0):  # SPI_GETWORKAREA
                return r.top, r.bottom - r.top
        except Exception:  # noqa: BLE001
            pass
    return 0, screen_h - 60


class App:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.q: queue.Queue = queue.Queue()
        self.fw: firmware.Firmware | None = None
        self.plan: planner.Plan | None = None
        self.jobs = 0
        self.stage_key = "building"
        self.scan_findings = []
        self.pending_variant = False
        self.cancel_flag = threading.Event()
        self.result: engine.Result | None = None

        root.title(f"{t('app_title')}  v{__version__}")
        sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
        top_y, avail = _work_area(sh)
        w, h = min(1100, sw - 40), min(860, avail - 50)  # 50: title bar and borders
        root.geometry(f"{w}x{h}+{max(0, (sw - w) // 2)}+{top_y + max(0, (avail - 50 - h) // 3)}")
        root.minsize(820, 600)
        style = ttk.Style()
        if "vista" in style.theme_names():
            style.theme_use("vista")
        style.configure("Step.TLabelframe.Label", font=("Segoe UI", 11, "bold"))
        style.configure("Big.TButton", font=("Segoe UI", 11, "bold"), padding=8)

        outer = ttk.Frame(root, padding=10)
        outer.pack(fill="both", expand=True)

        top = ttk.Frame(outer)
        top.pack(fill="x")
        self.title_lbl = ttk.Label(top, font=("Segoe UI", 15, "bold"))
        self.title_lbl.pack(side="left")
        self.lang_btn = ttk.Button(top, command=self.toggle_lang, width=10)
        self.lang_btn.pack(side="right")
        self.guide_btn = ttk.Button(top, command=lambda: self.open_guide("quick"), width=14)
        self.guide_btn.pack(side="right", padx=(0, 6))
        self.guide_win: GuideWindow | None = None

        # footer: credit (packed first so it stays at the very bottom)
        foot = ttk.Frame(outer)
        foot.pack(side="bottom", fill="x", pady=(6, 0))
        self.credit_lbl = ttk.Label(foot, foreground="#555", cursor="hand2",
                                    font=("Segoe UI", 9, "italic"))
        self.credit_lbl.pack(side="right")
        self.credit_lbl.bind("<Button-1>", lambda e: self.open_guide("about"))
        self.newhere_lbl = ttk.Label(foot, foreground="#1565C0", cursor="hand2")
        self.newhere_lbl.pack(side="left")
        self.newhere_lbl.bind("<Button-1>", lambda e: self.open_guide("what"))

        # step 1
        self.f1 = ttk.LabelFrame(outer, style="Step.TLabelframe", padding=8)
        self.f1.pack(fill="x", pady=(8, 4))
        self.hint1 = ttk.Label(self.f1, foreground="#444")
        self.hint1.pack(anchor="w")
        row = ttk.Frame(self.f1)
        row.pack(fill="x", pady=(4, 0))
        self.folder_var = tk.StringVar()
        ttk.Entry(row, textvariable=self.folder_var, state="readonly").pack(side="left", fill="x", expand=True)
        self.browse_btn = ttk.Button(row, command=self.browse)
        self.browse_btn.pack(side="left", padx=(6, 0))

        # step 2
        self.f2 = ttk.LabelFrame(outer, style="Step.TLabelframe", padding=8)
        self.f2.pack(fill="x", pady=4)
        self.hint2 = ttk.Label(self.f2, foreground="#444", wraplength=900)
        self.hint2.pack(anchor="w")
        cols = ("nv", "region", "model", "market", "factory", "parts")
        self.tree = ttk.Treeview(self.f2, columns=cols, show="headings", height=3, selectmode="browse")
        for c, w in zip(cols, (110, 90, 130, 200, 160, 90)):
            self.tree.column(c, width=w, anchor="w")
        self.tree.pack(fill="x", pady=(4, 0))
        self.tree.bind("<<TreeviewSelect>>", lambda e: self.on_variant())

        # step 3
        self.f3 = ttk.LabelFrame(outer, style="Step.TLabelframe", padding=8)
        self.f3.pack(fill="both", expand=True, pady=4)
        txtwrap = ttk.Frame(self.f3)
        txtwrap.pack(fill="both", expand=True)
        self.txt = tk.Text(txtwrap, height=6, wrap="word", font=("Segoe UI", 10), relief="flat",
                           background="#FAFAFA", state="disabled")
        sb = ttk.Scrollbar(txtwrap, command=self.txt.yview)
        self.txt.configure(yscrollcommand=sb.set)
        self.txt.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        for lvl, col in COLORS.items():
            self.txt.tag_configure(lvl, foreground=col)
        self.txt.tag_configure("bold", font=("Segoe UI", 10, "bold"))
        self.txt.tag_configure("fix", foreground="#37474F", lmargin1=34, lmargin2=34, spacing3=4)
        opts = ttk.Frame(self.f3)
        opts.pack(fill="x", pady=(6, 0), before=txtwrap, side="bottom")
        self.ack_var = tk.BooleanVar(value=False)
        self.ack_chk = ttk.Checkbutton(opts, variable=self.ack_var, command=self.update_buttons)
        self.sparse_var = tk.BooleanVar(value=True)
        self.sparse_chk = ttk.Checkbutton(opts, variable=self.sparse_var, command=self.on_variant)
        self.sparse_chk.pack(anchor="w")
        outrow = ttk.Frame(self.f3)
        outrow.pack(fill="x", pady=(4, 0), before=opts, side="bottom")
        self.out_lbl = ttk.Label(outrow)
        self.out_lbl.pack(side="left")
        self.out_var = tk.StringVar()
        ttk.Label(outrow, textvariable=self.out_var, foreground="#1565C0").pack(side="left", padx=6)
        self.status = ttk.Label(self.f3, font=("Segoe UI", 10, "bold"))
        self.status.pack(anchor="w", pady=(4, 0), before=outrow, side="bottom")

        # step 4
        self.f4 = ttk.LabelFrame(outer, style="Step.TLabelframe", padding=8)
        self.f4.pack(side="bottom", fill="x", pady=(4, 0), before=self.f3)
        brow = ttk.Frame(self.f4)
        brow.pack(fill="x")
        self.build_btn = ttk.Button(brow, style="Big.TButton", command=self.build)
        self.build_btn.pack(side="left")
        self.cancel_btn = ttk.Button(brow, command=self.cancel)
        self.cancel_btn.pack(side="left", padx=6)
        self.open_btn = ttk.Button(brow, command=self.open_folder)
        self.open_btn.pack(side="right")
        self.stage = ttk.Label(self.f4)
        self.stage.pack(anchor="w", pady=(6, 2))
        self.pb = ttk.Progressbar(self.f4, maximum=1000)
        self.pb.pack(fill="x")
        self.banner = tk.Label(self.f4, font=("Segoe UI", 11, "bold"), anchor="w", justify="left",
                               wraplength=1000, padx=8, pady=6)

        self.refresh_texts()
        self.update_buttons()
        root.protocol("WM_DELETE_WINDOW", self.on_close)
        root.after(100, self.poll)

    # ------------------------------------------------------------ texts
    def refresh_texts(self):
        self.root.title(f"{t('app_title')}  v{__version__}")
        self.title_lbl.configure(text=t("app_title"))
        self.lang_btn.configure(text=t("lang_btn"))
        self.guide_btn.configure(text=t("guide_btn"))
        self.credit_lbl.configure(text=t("developed_by", name=guide.DEVELOPER))
        self.newhere_lbl.configure(text=t("new_here"))
        if self.guide_win and self.guide_win.alive():
            self.guide_win.refresh()
        self.f1.configure(text=t("step1"))
        self.f2.configure(text=t("step2"))
        self.f3.configure(text=t("step3"))
        self.f4.configure(text=t("step4"))
        self.hint1.configure(text=t("folder_hint"))
        self.hint2.configure(text=t("region_hint"))
        self.browse_btn.configure(text=t("browse"))
        self.ack_chk.configure(text=t("ack_warnings"))
        self.sparse_chk.configure(text=t("sparse_opt"))
        self.out_lbl.configure(text=t("out_label"))
        self.build_btn.configure(text=t("build_btn"))
        self.cancel_btn.configure(text=t("cancel_btn"))
        self.open_btn.configure(text=t("open_folder"))
        heads = {"nv": "NV ID", "region": "Region", "model": "Model", "market": "Name",
                 "factory": "Factory table", "parts": "Partitions"}
        for c, h in heads.items():
            self.tree.heading(c, text=h)
        self.render_findings()

    def toggle_lang(self):
        LANG["code"] = "hi" if LANG["code"] == "en" else "en"
        self.refresh_texts()
        if self.result:
            self.show_result(self.result)
            self.stage.configure(text=t(self.stage_key))

    def open_guide(self, key: str = "quick"):
        if self.guide_win and self.guide_win.alive():
            self.guide_win.show(key)
            self.guide_win.win.lift()
            self.guide_win.win.focus_force()
        else:
            self.guide_win = GuideWindow(self.root, key)

    # ------------------------------------------------------------ step 1
    def browse(self):
        if self.busy:
            return
        d = filedialog.askdirectory(title=t("folder_hint"))
        if not d:
            return
        self.folder_var.set(d)
        self.reset_after_folder()
        self.run_bg(self._scan, d)

    def reset_after_folder(self):
        self.fw = None
        self.plan = None
        self.result = None
        self.scan_findings = []
        self.tree.delete(*self.tree.get_children())
        self.hide_banner()
        self.pb["value"] = 0
        self.stage.configure(text="")
        self.render_findings()
        self.update_buttons()

    def _scan(self, d):
        try:
            fw = firmware.scan(d)
            self.q.put(("scanned", fw))
        except firmware.DumpFolder as e:
            self.q.put(("dump", e.findings))
        except Exception as e:  # noqa: BLE001
            self.q.put(("error", t("scan_fail", err=str(e))))

    def on_scanned(self, fw):
        self.fw = fw
        for i, v in enumerate(fw.variants):
            self.tree.insert("", "end", iid=str(i), values=(
                v.nv_id or os.path.basename(v.json_path), v.nv_text or v.region or "?",
                v.model or "-", v.market_name or "", "✔ found" if v.super_meta_path else "✖ not found",
                sum(1 for p in v.partitions if p.size > 0)))
        if len(fw.variants) == 1:
            self.tree.selection_set("0")

    # ------------------------------------------------------------ step 2/3
    @property
    def busy(self) -> bool:
        return self.jobs > 0

    def on_variant(self):
        if not self.fw:
            return
        if self.busy:
            self.pending_variant = True
            return
        self.pending_variant = False
        sel = self.tree.selection()
        if not sel:
            return
        v = self.fw.variants[int(sel[0])]
        self.ack_var.set(False)
        self.result = None
        self.hide_banner()
        self.run_bg(self._plan, v, self.sparse_var.get())

    def _plan(self, v, sparse):
        try:
            p = planner.make_plan(self.fw, v, sparse=sparse)
            self.q.put(("planned", p))
        except Exception as e:  # noqa: BLE001
            self.q.put(("error", str(e)))

    def render_findings(self):
        self.txt.configure(state="normal")
        self.txt.delete("1.0", "end")
        p = self.plan
        if p:
            order = {"BLOCK": 0, "CONFIRM": 1, "INFO": 2}
            for f in sorted(p.findings, key=lambda f: order[f.level]):
                self.txt.insert("end", f" {ICONS[f.level]}  ", (f.level, "bold"))
                self.txt.insert("end", f.text + "\n", f.level if f.level != "INFO" else ())
                if f.fix_text:
                    self.txt.insert("end", f"\u2192 {t('fix_label')} {f.fix_text}\n", "fix")
            self.out_var.set(p.out_path)
            if p.blocked:
                self.status.configure(text=t("blocked"), foreground=COLORS["BLOCK"])
            elif p.needs_confirm:
                self.status.configure(text=t("ready_warn"), foreground=COLORS["CONFIRM"])
            else:
                self.status.configure(text=t("ready"), foreground=COLORS["INFO"])
            if p.needs_confirm and not p.blocked:
                self.ack_chk.pack(anchor="w", before=self.sparse_chk)
            else:
                self.ack_chk.pack_forget()
        else:
            for level, code, params in self.scan_findings:
                self.txt.insert("end", f" {ICONS[level]}  ", (level, "bold"))
                self.txt.insert("end", t(code, **params) + "\n", level if level != "INFO" else ())
                hint = fix(code, **params) if level != "INFO" else None
                if hint:
                    self.txt.insert("end", f"\u2192 {t('fix_label')} {hint}\n", "fix")
            self.out_var.set("")
            self.status.configure(text=t("dump_status") if self.scan_findings else "",
                                  foreground=COLORS["BLOCK"])
            self.ack_chk.pack_forget()
        self.txt.configure(state="disabled")

    # ------------------------------------------------------------ step 4
    def update_buttons(self):
        p = self.plan
        can = bool(p and not p.blocked and (not p.needs_confirm or self.ack_var.get()) and not self.busy)
        self.build_btn.configure(state="normal" if can else "disabled")
        self.cancel_btn.configure(state="normal" if self.busy else "disabled")
        self.browse_btn.configure(state="disabled" if self.busy else "normal")
        self.tree.configure(selectmode="none" if self.busy else "browse")
        self.open_btn.configure(state="normal" if (self.result and self.result.ok) else "disabled")

    def build(self):
        p = self.plan
        if not p or self.busy:
            return
        if os.path.exists(p.out_path) and not messagebox.askokcancel(
                t("app_title"), t("output_exists", file=os.path.basename(p.out_path),
                                  backup=os.path.basename(planner.backup_name(p.out_path)))):
            return
        self.cancel_flag.clear()
        self.result = None
        self.hide_banner()
        self.run_bg(self._build, p, self.ack_var.get())

    def _build(self, p, confirmed):
        r = engine.run(p, confirmed,
                       on_stage=lambda s: self.q.put(("stage", s)),
                       on_progress=lambda d, tot: self.q.put(("progress", (d, tot))),
                       cancelled=self.cancel_flag.is_set)
        self.q.put(("built", r))

    def cancel(self):
        self.cancel_flag.set()

    def show_result(self, r: engine.Result):
        # the result replaces the progress bar, so the safety checks stay visible on small screens
        self.stage.pack_forget()
        self.pb.pack_forget()
        self.banner.pack(fill="x", pady=(6, 0))
        if r.ok:
            saved = ("   (" + t("report_saved", file=os.path.basename(r.report_path)) + ")") if r.report_path else ""
            msg = t("done_ok") + "\n" + r.out_path + saved + "\n" + t("flash_hint")
            self.banner.configure(text=msg, background="#E8F5E9", foreground="#1B5E20")
        elif r.cancelled:
            self.banner.configure(text=t("cancelled"), background="#FFF3E0", foreground="#E65100")
        else:
            self.banner.configure(text=t("done_fail", err=r.message), background="#FFEBEE", foreground="#B71C1C")

    def hide_banner(self):
        """Remove the result message and bring back the progress line and bar."""
        self.banner.pack_forget()
        if not self.stage.winfo_manager():
            self.stage.pack(anchor="w", pady=(6, 2))
            self.pb.pack(fill="x")

    def open_folder(self):
        if self.result and self.result.ok:
            os.startfile(os.path.dirname(self.result.out_path))  # noqa: S606 - opens Explorer

    # ------------------------------------------------------------ threading
    def run_bg(self, fn, *args):
        self.jobs += 1
        self.update_buttons()
        self.root.configure(cursor="watch")
        threading.Thread(target=self._wrap, args=(fn, args), daemon=True).start()

    def _wrap(self, fn, args):
        try:
            fn(*args)
        finally:
            self.q.put(("idle", None))

    def poll(self):
        try:
            while True:
                kind, data = self.q.get_nowait()
                if kind == "scanned":
                    self.on_scanned(data)
                elif kind == "planned":
                    self.plan = data
                    self.render_findings()
                elif kind == "dump":
                    self.scan_findings = data
                    self.render_findings()
                    messagebox.showwarning(t("app_title"), t("dump_folder") + "\n\n" + t("need_official"))
                elif kind == "error":
                    messagebox.showerror(t("app_title"), data)
                elif kind == "stage":
                    self.stage_key = "building" if data == "build" else "verifying"
                    self.stage.configure(text=t(self.stage_key))
                    self.pb["value"] = 0
                elif kind == "progress":
                    d, tot = data
                    self.pb["value"] = 1000 * d / tot if tot else 0
                    self.stage.configure(text=t(self.stage_key) + f"  {human(d)} / {human(tot)}")
                elif kind == "built":
                    self.result = data
                    self.show_result(data)
                    if not data.ok and not data.cancelled:
                        self.pb["value"] = 0
                elif kind == "idle":
                    self.jobs -= 1
                    if not self.busy:
                        self.root.configure(cursor="")
                        if self.pending_variant:
                            self.on_variant()
                    self.update_buttons()
        except queue.Empty:
            pass
        self.root.after(80, self.poll)

    def on_close(self):
        if self.busy:
            if not messagebox.askokcancel(t("app_title"), t("cancel_btn") + "?"):
                return
            self.cancel_flag.set()
        self.root.destroy()


class GuideWindow:
    """Guide / help window: topic list on the left, readable text on the right."""

    def __init__(self, root: tk.Tk, key: str):
        self.win = tk.Toplevel(root)
        self.key = key
        sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
        top_y, avail = _work_area(sh)
        w, h = min(1000, sw - 60), min(760, avail - 80)
        self.win.geometry(f"{w}x{h}+{max(0, (sw - w) // 2 + 30)}+{top_y + 20}")
        self.win.minsize(700, 450)

        outer = ttk.Frame(self.win, padding=10)
        outer.pack(fill="both", expand=True)
        foot = ttk.Frame(outer)
        foot.pack(side="bottom", fill="x", pady=(6, 0))
        self.credit = ttk.Label(foot, foreground="#555", font=("Segoe UI", 9, "italic"))
        self.credit.pack(side="left")
        self.close_btn = ttk.Button(foot, command=self.win.destroy)
        self.close_btn.pack(side="right")

        self.lst = tk.Listbox(outer, width=36, activestyle="none", exportselection=False,
                              font=("Segoe UI", 10), relief="flat", background="#F3F6FA",
                              selectbackground="#1565C0", selectforeground="white", highlightthickness=0)
        self.lst.pack(side="left", fill="y", padx=(0, 8))
        self.lst.bind("<<ListboxSelect>>", self._on_pick)

        wrap = ttk.Frame(outer)
        wrap.pack(side="left", fill="both", expand=True)
        self.txt = tk.Text(wrap, wrap="word", font=("Segoe UI", 10), relief="flat", padx=14, pady=10,
                           background="#FFFFFF", state="disabled", spacing1=1, spacing3=2)
        sb = ttk.Scrollbar(wrap, command=self.txt.yview)
        self.txt.configure(yscrollcommand=sb.set)
        self.txt.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        self.txt.tag_configure("title", font=("Segoe UI", 15, "bold"), foreground="#0D47A1", spacing3=8)
        self.txt.tag_configure("h", font=("Segoe UI", 11, "bold"), foreground="#1565C0", spacing1=10,
                               spacing3=3)
        self.txt.tag_configure("bullet", lmargin1=12, lmargin2=28)
        self.txt.tag_configure("warn", foreground=COLORS["BLOCK"], font=("Segoe UI", 10, "bold"),
                               lmargin1=0, lmargin2=16, spacing1=6)
        self.txt.tag_configure("sub", lmargin1=34, lmargin2=50)
        self.txt.tag_configure("code", font=("Consolas", 10), foreground="#37474F", lmargin1=16,
                               background="#F5F5F5")
        self.txt.tag_configure("gap", font=("Segoe UI", 4))
        self.refresh()

    def alive(self) -> bool:
        try:
            return bool(self.win.winfo_exists())
        except tk.TclError:
            return False

    def refresh(self):
        lang = LANG["code"]
        self.win.title(f"{t('guide_title')} - SuperSafe v{__version__}")
        self.close_btn.configure(text=t("close_btn"))
        self.credit.configure(text=t("developed_by", name=guide.DEVELOPER))
        self.lst.delete(0, "end")
        for i, (k, titles, _) in enumerate(guide.TOPICS):
            self.lst.insert("end", f" {i + 1}. {titles[1 if lang == 'hi' else 0]}")
        self.show(self.key)

    def _on_pick(self, _e=None):
        sel = self.lst.curselection()
        if sel:
            self.show(guide.TOPICS[sel[0]][0])

    def show(self, key: str):
        self.key = key
        idx = next(i for i, tp in enumerate(guide.TOPICS) if tp[0] == key)
        self.lst.selection_clear(0, "end")
        self.lst.selection_set(idx)
        self.lst.see(idx)
        title, body = guide.topic(key, LANG["code"])
        self.txt.configure(state="normal")
        self.txt.delete("1.0", "end")
        self.txt.insert("end", title + "\n", "title")
        prefix = {"bullet": "•  ", "sub": "–  ", "warn": "⚠  "}
        for kind, text in guide.blocks(body):
            if kind == "blank":
                self.txt.insert("end", "\n", "gap")
            else:
                tag = kind if kind != "text" else ()
                mark = "" if re.match(r"\d+\. ", text) else prefix.get(kind, "")  # numbered steps need no dot
                self.txt.insert("end", mark + text + "\n", tag)
        self.txt.configure(state="disabled")
        self.txt.yview_moveto(0)


def main():
    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:  # noqa: BLE001
            pass
    root = tk.Tk()
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
