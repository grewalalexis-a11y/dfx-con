import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import threading
import os

try:
    import ezdxf
    EZDXF_AVAILABLE = True
except ImportError:
    EZDXF_AVAILABLE = False

VERSION_MAP = {
    "R12   (AC1009)": "R12",
    "R2000 (AC1015)": "R2000",
    "R2004 (AC1018)": "R2004",
    "R2007 (AC1021)": "R2007",
    "R2010 (AC1024)": "R2010",
    "R2013 (AC1027)": "R2013",
}

# ── Palette ──────────────────────────────────────────────────────────────────
BG        = "#0f1117"
SURFACE   = "#1a1d27"
CARD      = "#22263a"
ACCENT    = "#4f8ef7"
ACCENT2   = "#7c5cbf"
TEXT      = "#e8ecf4"
SUBTEXT   = "#8a90a8"
SUCCESS   = "#3ecf8e"
ERROR     = "#f76f6f"
WARNING   = "#f7c44f"
BORDER    = "#2e3350"


class DXFConverter(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("DXF Version Converter")
        self.geometry("720x600")
        self.resizable(False, False)
        self.configure(bg=BG)

        self.files: list[str] = []
        self.target_ver = tk.StringVar(value="R2010 (AC1024)")
        self.out_dir = tk.StringVar(value="")
        self.overwrite = tk.BooleanVar(value=False)

        self._build_ui()

        if not EZDXF_AVAILABLE:
            self._log("⚠  ezdxf not found. Install it:  pip install ezdxf", WARNING)

    # ── UI construction ───────────────────────────────────────────────────────

    def _build_ui(self):
        # Header
        hdr = tk.Frame(self, bg=BG)
        hdr.pack(fill="x", padx=28, pady=(24, 0))

        tk.Label(hdr, text="DXF", font=("Courier New", 30, "bold"),
                 fg=ACCENT, bg=BG).pack(side="left")
        tk.Label(hdr, text=" Converter", font=("Courier New", 30),
                 fg=TEXT, bg=BG).pack(side="left")
        tk.Label(hdr, text="version-to-version",
                 font=("Courier New", 10), fg=SUBTEXT, bg=BG).pack(side="right", pady=8)

        sep = tk.Frame(self, bg=BORDER, height=1)
        sep.pack(fill="x", padx=28, pady=(10, 18))

        # Drop zone / file list
        drop_frame = tk.Frame(self, bg=CARD, bd=0, highlightthickness=1,
                              highlightbackground=BORDER)
        drop_frame.pack(fill="both", padx=28, expand=True)

        inner = tk.Frame(drop_frame, bg=CARD)
        inner.pack(fill="both", expand=True, padx=2, pady=2)

        list_hdr = tk.Frame(inner, bg=CARD)
        list_hdr.pack(fill="x", padx=12, pady=(10, 4))
        tk.Label(list_hdr, text="INPUT FILES", font=("Courier New", 9, "bold"),
                 fg=SUBTEXT, bg=CARD).pack(side="left")

        btn_row = tk.Frame(list_hdr, bg=CARD)
        btn_row.pack(side="right")
        self._mk_btn(btn_row, "+ Add Files", self._add_files, ACCENT).pack(side="left", padx=(0,6))
        self._mk_btn(btn_row, "✕ Clear", self._clear_files, SUBTEXT, small=True).pack(side="left")

        # Listbox
        lb_frame = tk.Frame(inner, bg=CARD)
        lb_frame.pack(fill="both", expand=True, padx=12, pady=(0, 10))

        self.listbox = tk.Listbox(
            lb_frame, bg=SURFACE, fg=TEXT,
            selectbackground=ACCENT2, selectforeground=TEXT,
            font=("Courier New", 10), bd=0, highlightthickness=0,
            activestyle="none", relief="flat"
        )
        sb = tk.Scrollbar(lb_frame, orient="vertical", command=self.listbox.yview,
                          bg=SURFACE, troughcolor=SURFACE, bd=0, width=8)
        self.listbox.configure(yscrollcommand=sb.set)
        self.listbox.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")

        self.placeholder = tk.Label(
            self.listbox, text="Drop or click '+ Add Files' to select .dxf files",
            font=("Courier New", 10), fg=SUBTEXT, bg=SURFACE
        )
        self.placeholder.place(relx=0.5, rely=0.5, anchor="center")

        # Settings row
        settings = tk.Frame(self, bg=BG)
        settings.pack(fill="x", padx=28, pady=(14, 0))

        # Target version
        ver_card = tk.Frame(settings, bg=CARD, bd=0, highlightthickness=1,
                            highlightbackground=BORDER)
        ver_card.pack(side="left", fill="y", ipadx=12, ipady=8)
        tk.Label(ver_card, text="TARGET VERSION", font=("Courier New", 8, "bold"),
                 fg=SUBTEXT, bg=CARD).pack(anchor="w", padx=10, pady=(8,2))

        style = ttk.Style()
        style.theme_use("default")
        style.configure("Custom.TCombobox",
                         fieldbackground=SURFACE, background=SURFACE,
                         foreground=TEXT, selectbackground=SURFACE,
                         selectforeground=TEXT, borderwidth=0,
                         arrowcolor=ACCENT)
        style.map("Custom.TCombobox",
                  fieldbackground=[("readonly", SURFACE)],
                  selectbackground=[("readonly", SURFACE)],
                  foreground=[("readonly", TEXT)])

        self.ver_combo = ttk.Combobox(
            ver_card, textvariable=self.target_ver,
            values=list(VERSION_MAP.keys()),
            state="readonly", width=18,
            style="Custom.TCombobox",
            font=("Courier New", 10)
        )
        self.ver_combo.pack(padx=10, pady=(0,8))

        # Output dir
        out_card = tk.Frame(settings, bg=CARD, bd=0, highlightthickness=1,
                            highlightbackground=BORDER)
        out_card.pack(side="left", fill="y", ipadx=12, ipady=8, padx=(10, 0), expand=True)
        tk.Label(out_card, text="OUTPUT FOLDER  (blank = same as source)",
                 font=("Courier New", 8, "bold"), fg=SUBTEXT, bg=CARD).pack(anchor="w", padx=10, pady=(8,2))

        out_row = tk.Frame(out_card, bg=CARD)
        out_row.pack(fill="x", padx=10, pady=(0,8))

        self.out_entry = tk.Entry(out_row, textvariable=self.out_dir, bg=SURFACE,
                                  fg=TEXT, insertbackground=ACCENT,
                                  font=("Courier New", 10), bd=0,
                                  highlightthickness=0, relief="flat")
        self.out_entry.pack(side="left", fill="x", expand=True)
        self._mk_btn(out_row, "Browse", self._browse_out, SUBTEXT, small=True).pack(side="left", padx=(6,0))

        # Overwrite checkbox
        chk = tk.Checkbutton(settings, text="Overwrite originals",
                             variable=self.overwrite,
                             font=("Courier New", 9), fg=SUBTEXT, bg=BG,
                             selectcolor=SURFACE, activebackground=BG,
                             activeforeground=TEXT, bd=0)
        chk.pack(side="right", padx=(10,0))

        # Convert button
        self.convert_btn = self._mk_btn(self, "  CONVERT  ", self._start_convert, ACCENT, big=True)
        self.convert_btn.pack(pady=(16, 10))

        # Log
        log_frame = tk.Frame(self, bg=SURFACE, bd=0, highlightthickness=1,
                             highlightbackground=BORDER)
        log_frame.pack(fill="x", padx=28, pady=(0, 20))

        self.log_text = tk.Text(
            log_frame, height=5, bg=SURFACE, fg=SUBTEXT,
            font=("Courier New", 9), bd=0, highlightthickness=0,
            state="disabled", wrap="word"
        )
        self.log_text.pack(fill="x", padx=8, pady=6)
        self.log_text.tag_config("ok",   foreground=SUCCESS)
        self.log_text.tag_config("err",  foreground=ERROR)
        self.log_text.tag_config("warn", foreground=WARNING)
        self.log_text.tag_config("info", foreground=SUBTEXT)

    # ── Helpers ───────────────────────────────────────────────────────────────

    def _mk_btn(self, parent, text, cmd, color, small=False, big=False):
        fs = 9 if small else (12 if big else 10)
        pad = (6, 4) if small else (16, 8) if big else (10, 6)
        btn = tk.Button(parent, text=text, command=cmd,
                        bg=color, fg=BG if color != SUBTEXT else TEXT,
                        font=("Courier New", fs, "bold"),
                        bd=0, relief="flat", cursor="hand2",
                        activebackground=ACCENT2, activeforeground=TEXT,
                        padx=pad[0], pady=pad[1])
        btn.bind("<Enter>", lambda e: btn.config(bg=ACCENT2))
        btn.bind("<Leave>", lambda e: btn.config(bg=color))
        return btn

    def _log(self, msg, color=None):
        tag = {SUCCESS: "ok", ERROR: "err", WARNING: "warn"}.get(color, "info")
        self.log_text.config(state="normal")
        self.log_text.insert("end", msg + "\n", tag)
        self.log_text.see("end")
        self.log_text.config(state="disabled")

    def _refresh_list(self):
        self.listbox.delete(0, "end")
        if self.files:
            self.placeholder.place_forget()
            for f in self.files:
                self.listbox.insert("end", "  " + os.path.basename(f))
        else:
            self.placeholder.place(relx=0.5, rely=0.5, anchor="center")

    # ── Actions ───────────────────────────────────────────────────────────────

    def _add_files(self):
        paths = filedialog.askopenfilenames(
            title="Select DXF Files",
            filetypes=[("DXF Files", "*.dxf"), ("All Files", "*.*")]
        )
        added = 0
        for p in paths:
            if p not in self.files:
                self.files.append(p)
                added += 1
        if added:
            self._refresh_list()
            self._log(f"Added {added} file(s).", SUBTEXT)

    def _clear_files(self):
        self.files.clear()
        self._refresh_list()
        self._log("File list cleared.", SUBTEXT)

    def _browse_out(self):
        d = filedialog.askdirectory(title="Select Output Folder")
        if d:
            self.out_dir.set(d)

    def _start_convert(self):
        if not EZDXF_AVAILABLE:
            messagebox.showerror("Missing library", "Please install ezdxf:\n\npip install ezdxf")
            return
        if not self.files:
            messagebox.showwarning("No files", "Please add at least one DXF file.")
            return
        self.convert_btn.config(state="disabled")
        threading.Thread(target=self._convert_all, daemon=True).start()

    def _convert_all(self):
        ver_label = self.target_ver.get()
        ver_code  = VERSION_MAP[ver_label]
        out_base  = self.out_dir.get().strip()
        ok = err = 0

        self._log(f"\n── Converting {len(self.files)} file(s) → {ver_label} ──", SUBTEXT)

        for src in self.files:
            try:
                doc = ezdxf.readfile(src)
                doc.header["$ACADVER"] = ver_code  # update header string

                if self.overwrite.get():
                    dest = src
                else:
                    folder = out_base if out_base else os.path.dirname(src)
                    name   = os.path.splitext(os.path.basename(src))[0]
                    dest   = os.path.join(folder, f"{name}_{ver_code}.dxf")

                doc.saveas(dest, encoding="utf-8")
                self._log(f"✓  {os.path.basename(src)}  →  {os.path.basename(dest)}", SUCCESS)
                ok += 1
            except Exception as ex:
                self._log(f"✗  {os.path.basename(src)}:  {ex}", ERROR)
                err += 1

        self._log(f"\nDone: {ok} succeeded, {err} failed.", WARNING if err else SUCCESS)
        self.convert_btn.config(state="normal")


if __name__ == "__main__":
    app = DXFConverter()
    app.mainloop()
