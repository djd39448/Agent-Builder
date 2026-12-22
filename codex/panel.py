"""Optional desktop companion for builder.py. Run with Python 3.11+ and Tk."""

import os
from pathlib import Path
import queue
import re
import subprocess
import sys
import tempfile
import threading
import time

try:
    import tkinter as tk
    from tkinter import filedialog, font, messagebox, ttk
    from tkinter.scrolledtext import ScrolledText
except ImportError:
    raise SystemExit("This Python installation needs Tk support. You can also use builder.py in a terminal.")


BUILDER = Path(__file__).resolve().with_name("builder.py")
LABELS = {
    "build": "Build", "chat": "Agent reply", "check": "Offline check",
    "test": "Live scenarios", "export": "ZIP export", "publish": "GitHub push",
    "discard": "Discard",
}
INK, TEAL, MUTED, RED = "#183343", "#00675c", "#465f71", "#a92b32"


def run_builder(args, prompt, events):
    """Run one command, keeping subprocess I/O and Tk on separate threads."""
    result = 1
    try:
        with tempfile.TemporaryDirectory(prefix="agent-panel-") as cwd:
            with subprocess.Popen(
                [sys.executable, "-u", str(BUILDER), *args],
                cwd=cwd, env={**os.environ, "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"},
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                encoding="utf-8", errors="replace",
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            ) as proc:
                try:
                    with proc.stdin:
                        proc.stdin.write(prompt)
                except BrokenPipeError:
                    pass  # Show the CLI's diagnostic if it rejected the arguments.
                for line in proc.stdout:
                    events.put(line)
                result = proc.wait()
    except (OSError, ValueError) as exc:
        events.put(f"{exc}\n")
    finally:
        events.put(result)


def text_box(parent, height, readonly=False):
    box = ScrolledText(
        parent, font="TkDefaultFont", wrap="word", height=height, width=20,
        padx=10, pady=8, spacing2=2, foreground=INK, background="white",
        relief="flat", highlightthickness=1, highlightbackground="#bccbd1",
        highlightcolor=TEAL, undo=not readonly, state="disabled" if readonly else "normal",
    )
    box.bind("<Tab>", lambda event: move_focus(box.tk_focusNext()))
    box.bind("<Shift-Tab>", lambda event: move_focus(box.tk_focusPrev()))
    return box


def move_focus(widget):
    widget.focus_set()
    return "break"


def note(parent, text):
    label = ttk.Label(parent, text=text, foreground=MUTED, wraplength=340)
    label.pack(fill="x", pady=(3, 8))
    label.bind("<Configure>", lambda event: label.configure(wraplength=max(100, event.width - 2)))


def field(parent, label):
    ttk.Label(parent, text=label, style="Heading.TLabel").pack(anchor="w")
    entry = ttk.Entry(parent, width=22)
    entry.pack(fill="x", pady=(4, 14))
    return entry


def scenario_preview(markdown):
    """Summarize the first scenario table. The CLI owns validation and testing."""
    lines = markdown.splitlines()
    for index, line in enumerate(lines[:-1]):
        if not re.fullmatch(r"\s*\|[\s:|-]+\|\s*", lines[index + 1]):
            continue
        headings = line.lower().strip().strip("|").split("|")
        task = next((i for i, name in enumerate(headings) if re.search("task|scenario", name)), None)
        if task is None or not any("skill" in col for col in headings):
            continue
        tasks = []
        for row in lines[index + 2:]:
            if not row.strip().startswith("|"):
                break
            cells = re.split(r"(?<!\\)\|", row.strip().strip("|"))
            if task < len(cells) and cells[task].strip():
                text = cells[task].strip().replace(r"\|", "|")
                tasks.append(f"{len(tasks) + 1}.  {text}")
        if tasks:
            return "\n\n".join(tasks)
    return markdown


class Panel:
    def __init__(self, root):
        self.root = root
        self.run = None
        self.ready = False
        self.job = None
        self.events = queue.Queue()
        self.buttons = []
        root.title("Agent Builder for Codex")
        root.geometry("980x680")
        root.minsize(770, 600)
        root.protocol("WM_DELETE_WINDOW", self.close)
        style = ttk.Style(root)
        style.theme_use("clam")
        style.configure(".", background="#f2f6f7", foreground=INK)
        style.configure("Heading.TLabel", font="TkHeadingFont")
        style.configure("TEntry", padding=6, fieldbackground="white")
        style.configure("TButton", padding=(10, 6))
        style.configure("Primary.TButton", font="TkHeadingFont")
        style.map("Primary.TButton", foreground=[("disabled", MUTED), ("!disabled", "white")],
                  background=[("disabled", "#dce6e8"), ("active", "#004e49"), ("!disabled", TEAL)])
        style.configure("TNotebook.Tab", padding=(10, 7))
        style.map("TNotebook.Tab", foreground=[("selected", TEAL)],
                  background=[("selected", "white")])
        frame = ttk.Frame(root, padding=18)
        frame.pack(fill="both", expand=True)
        top = ttk.Frame(frame)
        top.pack(fill="x")
        self.title_font = font.nametofont("TkDefaultFont").copy()
        self.title_font.configure(size=16, weight="bold")
        ttk.Label(top, text="Agent Builder", font=self.title_font, foreground=TEAL).pack(side="left")
        self.button(top, "Open existing run…", self.open_run).pack(side="right")
        note(frame, "Build, chat and live tests send your inputs to Codex and use your allowance. "
                    "Check available usage first and leave out secrets.")

        files = ttk.Frame(frame)
        files.pack(fill="x", pady=(0, 14))
        self.location = tk.StringVar(value="No run selected")
        ttk.Entry(files, textvariable=self.location, state="readonly", width=20).pack(
            side="left", expand=True, fill="x")
        self.button(files, "Review folder", self.review, "run").pack(side="left", padx=6)
        self.button(files, "Discard…", self.discard, "run").pack(side="left")

        body = ttk.Frame(frame)
        body.pack(fill="both", expand=True)
        body.columnconfigure(0, weight=5, uniform="panes")
        body.columnconfigure(1, weight=4, uniform="panes")
        body.rowconfigure(0, weight=1)
        self.tabs = ttk.Notebook(body)
        self.tabs.grid(row=0, column=0, sticky="nsew", padx=(0, 14))
        self.compose = self.tab("1  Build")
        self.sandbox = self.tab("2  Review & test")
        self.delivery = self.tab("3  Export & publish")
        self.role = field(self.compose, "Role name")
        ttk.Label(self.compose, text="Job descriptions", style="Heading.TLabel").pack(anchor="w")
        note(self.compose, "Paste one or more postings for this role. Separate postings with a blank line.")
        self.button(self.compose, "Build a new agent", self.build, primary=True).pack(
            side="bottom", fill="x", pady=(12, 0))
        self.jd = text_box(self.compose, 6)
        self.jd.pack(fill="both", expand=True)

        ttk.Label(self.sandbox, text="Acceptance scenarios", style="Heading.TLabel").pack(anchor="w")
        self.preview = text_box(self.sandbox, 4, readonly=True)
        self.preview.pack(fill="both", expand=True, pady=(6, 8))
        row = ttk.Frame(self.sandbox)
        row.pack(fill="x", pady=(0, 14))
        self.button(row, "Check offline", lambda: self.start("check"), "run").pack(side="left")
        self.button(row, "Run live scenarios (2 calls)", lambda: self.start("test"), "ready").pack(side="right")
        ttk.Label(self.sandbox, text="Ask the agent", style="Heading.TLabel").pack(anchor="w")
        note(self.sandbox, "Try “How would you handle a typical task?” Include the context for each question.")
        self.question = text_box(self.sandbox, 3)
        self.question.pack(fill="x")
        self.button(self.sandbox, "Send to Codex", self.chat, "ready", True).pack(
            fill="x", pady=(8, 0))

        ttk.Label(self.delivery, text="Save a local copy", style="Heading.TLabel").pack(anchor="w")
        note(self.delivery, "Export the bundle as a ZIP file to review or share later.")
        self.button(self.delivery, "Save ZIP…", self.export, "ready", True).pack(fill="x")
        ttk.Separator(self.delivery).pack(fill="x", pady=16)
        self.repo = field(self.delivery, "GitHub repository (owner/repo)")
        self.branch = field(self.delivery, "Branch name")
        note(self.delivery, "Publishing is optional. Review the files and choose a new branch before pushing.")
        self.button(self.delivery, "Review GitHub push…", self.publish, "ready").pack(fill="x")

        output = ttk.Frame(body)
        output.grid(row=0, column=1, sticky="nsew")
        self.status = ttk.Label(output, style="Heading.TLabel", text="Ready to build", wraplength=295)
        self.status.pack(anchor="w", pady=(5, 7))
        self.progress = ttk.Progressbar(output, mode="indeterminate")
        self.progress.pack(fill="x", pady=(0, 8))
        self.log = text_box(output, 8, readonly=True)
        self.log.pack(fill="both", expand=True)
        self.log.tag_configure("title", foreground=TEAL, font="TkHeadingFont", spacing1=7)
        self.log.tag_configure("error", foreground=RED)
        self.write("Activity\n", "title")
        self.write("Build a local bundle of skills and reference files, or open an existing run. "
                   "You can check it offline before trying it with Codex.\n")
        self.controls()
        self.role.focus_set()

    def tab(self, title):
        page = ttk.Frame(self.tabs, padding=14)
        self.tabs.add(page, text=title)
        return page

    def button(self, parent, label, action, needs=None, primary=False):
        button = ttk.Button(parent, text=label, command=action,
                            style="Primary.TButton" if primary else "TButton")
        self.buttons.append((button, needs))
        return button

    def controls(self):
        for button, needs in self.buttons:
            enabled = not self.job and (needs is None or (self.run if needs == "run" else self.ready))
            button.configure(state="normal" if enabled else "disabled")
        for widget in (self.role, self.jd, self.question, self.repo, self.branch):
            widget.configure(state="disabled" if self.job else "normal")
        self.tabs.tab(self.sandbox, state="normal" if self.run else "disabled")
        self.tabs.tab(self.delivery, state="normal" if self.ready else "disabled")

    def write(self, text, tag=""):
        self.log.configure(state="normal")
        self.log.insert("end", text, tag)
        if self.log.compare("1.0", "<", "end-200000c"):
            self.log.delete("1.0", "end-180000c")
        self.log.configure(state="disabled")
        self.log.see("end")

    def select_run(self, path):
        self.run = path
        self.location.set(str(path) if path else "No run selected")
        self.ready = False
        for widget in (self.repo, self.branch, self.question, self.preview, self.log):
            widget.configure(state="normal")
            widget.delete("1.0" if isinstance(widget, tk.Text) else 0, "end")
            if isinstance(widget, tk.Text):
                widget.edit_reset()
        self.preview.configure(state="disabled")
        self.log.configure(state="disabled")
        self.tabs.select(self.compose)
        self.controls()

    def open_run(self):
        folder = filedialog.askdirectory(parent=self.root, mustexist=True,
                                         title="Select the run folder containing bundle")
        if folder:
            self.select_run(Path(folder))
            self.start("check")

    def review(self):
        try:
            if not self.run.is_dir():
                raise FileNotFoundError(self.run)
            if os.name == "nt":
                os.startfile(self.run)
            else:
                subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", str(self.run)])
        except OSError as exc:
            messagebox.showerror("Cannot open run folder", str(exc), parent=self.root)

    def build(self):
        role = self.role.get().strip()
        jd = self.jd.get("1.0", "end-1c").strip()
        if not role or not jd:
            messagebox.showinfo("Missing details", "Enter a role and at least one job description.",
                                parent=self.root)
            return
        self.select_run(None)
        self.start("build", role, prompt=jd)

    def chat(self):
        question = self.question.get("1.0", "end-1c").strip()
        if question:
            self.write(f"\nYou\n{question}\n", "title")
            self.start("chat", prompt=question)
        else:
            self.question.focus_set()

    def export(self):
        dest = filedialog.asksaveasfilename(
            parent=self.root, title="Save bundle", initialfile=self.run.name + ".zip",
            defaultextension=".zip", filetypes=[("ZIP archive", "*.zip")])
        if dest:
            self.start("export", dest)

    def publish(self):
        repo, branch = self.repo.get().strip(), self.branch.get().strip()
        if not re.fullmatch(r"[\w.-]+/[\w.-]+", repo, re.ASCII) or not branch:
            messagebox.showinfo("Missing destination", "Enter a GitHub owner/repo and branch name.",
                                parent=self.root)
            return
        if self.confirm("Approve GitHub push?", f"Push this bundle to GitHub?\n\n"
                        f"{self.run / 'bundle'}\n\nRepository   {repo}\nBranch   {branch}"):
            self.start("publish", repo, branch, "--approve")

    def discard(self):
        if self.confirm("Delete local run?", f"Permanently delete this folder and all its contents?\n\n"
                        f"{self.run}\n\nThis cannot be undone."):
            self.start("discard", "--confirm")

    def confirm(self, title, message):
        return messagebox.askyesno(title, message, parent=self.root, default="no", icon="warning")

    def start(self, job, *extra, prompt=""):
        if self.job:
            return
        args = [job]
        if job != "build":
            args.append(str(self.run))
        args.extend(extra)
        self.job = job
        self.started = time.monotonic()
        self.controls()
        self.write(f"\n{LABELS[job]}\n", "title")
        self.progress.start()
        threading.Thread(target=run_builder, args=(args, prompt, self.events), daemon=True).start()
        self.drain()

    def drain(self):
        elapsed = int(time.monotonic() - self.started)
        self.status.configure(text=f"{LABELS[self.job]} in progress · {elapsed // 60}:{elapsed % 60:02}",
                              foreground=TEAL)
        for _ in range(80):
            try:
                event = self.events.get_nowait()
            except queue.Empty:
                break
            if isinstance(event, int):
                self.finish(event)
                return
            if self.job == "build" and not self.run and event.startswith("RUN_DIR="):
                path = Path(event.removeprefix("RUN_DIR=").rstrip("\r\n"))
                if path.is_absolute():
                    self.run = path
                    self.location.set(str(path))
            self.write(event)
        self.root.after(80, self.drain)

    def finish(self, code):
        job, self.job = self.job, None
        self.progress.stop()
        if job in ("build", "check"):
            self.ready = code == 0 and self.run is not None
            self.preview.configure(state="normal")
            self.preview.delete("1.0", "end")
            if self.ready:
                try:
                    with (self.run / "bundle" / "acceptance.md").open(encoding="utf-8") as file:
                        self.preview.insert("end", scenario_preview(file.read(100000)))
                except (OSError, UnicodeError) as exc:
                    self.write(f"Cannot display acceptance scenarios. {exc}\n", "error")
            else:
                code = code or 1
                self.preview.insert("end", "Check the activity log and run folder for details.")
        elif job == "discard" and not code:
            self.select_run(None)
        self.controls()
        if self.ready and job in ("build", "check"):
            self.tabs.select(self.sandbox)
        if job == "chat" and not code:
            self.question.delete("1.0", "end")
        self.preview.configure(state="disabled")
        result = LABELS[job] + (" failed" if code else " complete")
        self.status.configure(text=result, foreground=RED if code else TEAL)
        self.write(f"\n{result}\n", "error" if code else "title")

    def close(self):
        if self.job:
            messagebox.showinfo("Work in progress", "Wait for this action to finish before closing.",
                                parent=self.root)
        else:
            self.root.destroy()


if __name__ == "__main__":
    try:
        window = tk.Tk()
    except tk.TclError as exc:
        raise SystemExit(f"Cannot open the desktop panel. Use builder.py in a terminal. {exc}")
    Panel(window)
    window.mainloop()
