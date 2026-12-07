from pathlib import Path
import shutil
import tkinter as tk
from PIL import Image, ImageTk

CROPPED_DIR = Path(r"C:\Users\sethr\backup\Desktop\face_recognition\cropped_faces")

SETH_DIR = CROPPED_DIR / "seth"
OTHER_DIR = CROPPED_DIR / "other"
TRASH_DIR = CROPPED_DIR / "_deleted_backup"

MAX_PREVIEW_W = 600
MAX_PREVIEW_H = 420

# Set to True to permanently unlink files on Delete; False moves them to
# _deleted_backup first so Undo can restore them cleanly during the session.
PERMANENT_DELETE = False


class FaceReviewApp:
    def __init__(self, root: tk.Tk, files: list[Path]) -> None:
        self.root = root
        self.files = files
        self.index = 0
        self.current_idx: int | None = None

        self.kept_count = 0
        self.deleted_count = 0

        # Stack entries:
        # ("keep", original_path, None)
        # ("delete", original_path, backup_path_or_None)
        self.history: list[tuple[str, Path, Path | None]] = []

        self.tk_img: ImageTk.PhotoImage | None = None
        self.current_file: Path | None = None

        screen_h = root.winfo_screenheight()
        self.max_preview_h = max(200, min(MAX_PREVIEW_H, int(screen_h * 0.55)))
        self.max_preview_w = MAX_PREVIEW_W

        # Pack button bar first at the bottom so it stays visible
        btn_frame = tk.Frame(root, pady=10)
        btn_frame.pack(side=tk.BOTTOM, fill=tk.X)

        btn_inner = tk.Frame(btn_frame)
        btn_inner.pack()

        tk.Button(
            btn_inner,
            text="← Delete (Left)",
            width=15,
            height=2,
            bg="#C62828",
            fg="white",
            font=("Segoe UI", 10, "bold"),
            command=lambda: self.handle_choice("delete"),
        ).pack(side=tk.LEFT, padx=8)

        self.undo_btn = tk.Button(
            btn_inner,
            text="Undo (Z)",
            width=12,
            height=2,
            bg="#546E7A",
            fg="white",
            font=("Segoe UI", 10, "bold"),
            state=tk.DISABLED,
            command=self.undo_last,
        )
        self.undo_btn.pack(side=tk.LEFT, padx=8)

        tk.Button(
            btn_inner,
            text="Keep (Right) →",
            width=15,
            height=2,
            bg="#2E7D32",
            fg="white",
            font=("Segoe UI", 10, "bold"),
            command=lambda: self.handle_choice("keep"),
        ).pack(side=tk.LEFT, padx=8)

        # Top status bar
        self.status_label = tk.Label(root, text="", font=("Segoe UI", 10, "bold"), pady=6)
        self.status_label.pack(side=tk.TOP)

        # Image display label
        self.img_label = tk.Label(root, bg="#222222")
        self.img_label.pack(padx=12, pady=4, expand=True)

        # Keybindings: Left = Delete, Right = Keep, Z / BackSpace = Undo
        root.bind("<Left>", lambda _e: self.handle_choice("delete"))
        root.bind("<Right>", lambda _e: self.handle_choice("keep"))
        root.bind("z", lambda _e: self.undo_last())
        root.bind("Z", lambda _e: self.undo_last())
        root.bind("<BackSpace>", lambda _e: self.undo_last())

        self.load_next()

    def _display_path(self, path: Path) -> None:
        with Image.open(path) as im:
            rgb = im.convert("RGB")

        self.current_file = path
        w, h = rgb.size
        scale = min(self.max_preview_w / w, self.max_preview_h / h, 1.0)
        disp_size = (max(1, int(w * scale)), max(1, int(h * scale)))
        resized = rgb.resize(disp_size, Image.Resampling.LANCZOS)
        self.tk_img = ImageTk.PhotoImage(resized)

        self.img_label.config(image=self.tk_img, width=disp_size[0], height=disp_size[1])
        self.undo_btn.config(state=tk.NORMAL if self.history else tk.DISABLED)
        self.update_status()

    def load_next(self) -> None:
        while self.index < len(self.files):
            slot = self.index
            path = self.files[slot]
            self.index += 1

            if not path.exists():
                continue

            try:
                self.current_idx = slot
                self._display_path(path)
                return
            except Exception as exc:
                print(f"Skipping unreadable image {path.name}: {exc}")
                continue

        print(f"\nDone reviewing. Kept: {self.kept_count} | Deleted: {self.deleted_count}")
        self.root.destroy()

    def update_status(self) -> None:
        remaining = max(0, len(self.files) - self.index)
        current_name = self.current_file.name if self.current_file else ""
        folder_name = self.current_file.parent.name if self.current_file else ""
        mode_note = "Permanent" if PERMANENT_DELETE else "Trash (_deleted_backup)"
        self.status_label.config(
            text=(
                f"Current: {folder_name}/{current_name}  |  Remaining: {remaining}  |  Delete mode: {mode_note}\n"
                f"Delete (←): {self.deleted_count}  |  Keep (→): {self.kept_count}"
            )
        )

    def _unique_backup_path(self, orig_path: Path) -> Path:
        try:
            rel = orig_path.relative_to(CROPPED_DIR)
            candidate = TRASH_DIR / rel
        except ValueError:
            candidate = TRASH_DIR / orig_path.name

        candidate.parent.mkdir(parents=True, exist_ok=True)
        if not candidate.exists():
            return candidate

        stem = candidate.stem
        suffix = candidate.suffix
        counter = 1
        while True:
            alt = candidate.parent / f"{stem}_{counter}{suffix}"
            if not alt.exists():
                return alt
            counter += 1

    def handle_choice(self, action: str) -> None:
        if self.current_file is None or not self.current_file.exists() or self.current_idx is None:
            self.load_next()
            return

        orig_path = self.current_file

        if action == "keep":
            self.kept_count += 1
            self.history.append(("keep", orig_path, None))
            print(f"Keep -> {orig_path}")
            self.load_next()

        elif action == "delete":
            if PERMANENT_DELETE:
                orig_path.unlink()
                self.deleted_count += 1
                self.history.append(("delete", orig_path, None))
                print(f"Deleted (permanent) -> {orig_path}")
            else:
                backup_path = self._unique_backup_path(orig_path)
                shutil.move(str(orig_path), str(backup_path))
                self.deleted_count += 1
                self.history.append(("delete", orig_path, backup_path))
                print(f"Deleted (moved to backup) -> {orig_path} -> {backup_path}")
            self.load_next()

    def undo_last(self) -> None:
        if not self.history:
            return

        action, orig_path, backup_path = self.history.pop()

        if action == "keep":
            self.kept_count = max(0, self.kept_count - 1)
            restore_target = orig_path
        elif action == "delete":
            self.deleted_count = max(0, self.deleted_count - 1)
            if backup_path is not None and backup_path.exists():
                orig_path.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(backup_path), str(orig_path))
            restore_target = orig_path
        else:
            return

        try:
            slot = self.files.index(restore_target)
        except ValueError:
            slot = max(0, self.index - 1)
            self.files[slot] = restore_target

        self.index = slot
        self.load_next()
        print(f"Undid last '{action}' -> {restore_target}")


def main() -> None:
    SETH_DIR.mkdir(parents=True, exist_ok=True)
    OTHER_DIR.mkdir(parents=True, exist_ok=True)

    seth_files = sorted(
        p for p in SETH_DIR.iterdir()
        if p.is_file() and p.suffix.lower() == ".png"
    )
    other_files = sorted(
        p for p in OTHER_DIR.iterdir()
        if p.is_file() and p.suffix.lower() == ".png"
    )

    all_files = sorted(seth_files + other_files, key=lambda p: p.name)

    if not all_files:
        print(f"No PNG files found in {SETH_DIR} or {OTHER_DIR}")
        return

    root = tk.Tk()
    root.title("Face Keep / Delete Reviewer — Delete (←) / Keep (→) / Undo (Z)")
    FaceReviewApp(root, all_files)
    root.mainloop()


if __name__ == "__main__":
    main()