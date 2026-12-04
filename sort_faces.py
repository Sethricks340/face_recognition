from pathlib import Path
import tkinter as tk
from PIL import Image, ImageTk

CROPPED_DIR = Path(r"C:\Users\sethr\backup\Desktop\face_recognition\cropped_faces")

SETH_DIR = CROPPED_DIR / "seth"
OTHER_DIR = CROPPED_DIR / "other"

MAX_PREVIEW_W = 600
MAX_PREVIEW_H = 420


def next_available_index(target_dir: Path, prefix: str, start: int = 1) -> int:
    """Find the next unused 3-digit index for <prefix>_xxx.png in target_dir."""
    idx = start
    while (target_dir / f"{prefix}_{idx:03d}.png").exists():
        idx += 1
    return idx


class FaceSorterApp:
    def __init__(self, root: tk.Tk, files: list[Path]) -> None:
        self.root = root
        self.files = files
        # index points to the next item to load; current_idx tracks the displayed item
        self.index = 0
        self.current_idx: int | None = None

        self.seth_next = next_available_index(SETH_DIR, "seth")
        self.other_next = next_available_index(OTHER_DIR, "other")

        self.seth_count = 0
        self.other_count = 0

        # Stack of (original_path, dest_path, category, prev_seth_next, prev_other_next)
        self.history: list[tuple[Path, Path, str, int, int]] = []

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
            text="← Other (Left)",
            width=15,
            height=2,
            bg="#1565C0",
            fg="white",
            font=("Segoe UI", 10, "bold"),
            command=lambda: self.handle_choice("other"),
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
            text="Seth (Right) →",
            width=15,
            height=2,
            bg="#2E7D32",
            fg="white",
            font=("Segoe UI", 10, "bold"),
            command=lambda: self.handle_choice("seth"),
        ).pack(side=tk.LEFT, padx=8)

        # Top status bar
        self.status_label = tk.Label(root, text="", font=("Segoe UI", 10, "bold"), pady=6)
        self.status_label.pack(side=tk.TOP)

        # Image display label
        self.img_label = tk.Label(root, bg="#222222")
        self.img_label.pack(padx=12, pady=4, expand=True)

        # Keybindings: Left = Other, Right = Seth, Z / BackSpace = Undo
        root.bind("<Left>", lambda _e: self.handle_choice("other"))
        root.bind("<Right>", lambda _e: self.handle_choice("seth"))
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

        print(f"\nDone re-sorting. Seth: {self.seth_count} | Other: {self.other_count}")
        self.root.destroy()

    def update_status(self) -> None:
        remaining = max(0, len(self.files) - self.index)
        current_name = self.current_file.name if self.current_file else ""
        self.status_label.config(
            text=(
                f"Current: {current_name}  |  Remaining: {remaining}\n"
                f"Other (←): {self.other_count} (next: other/{self.other_next:03d}.png)  |  "
                f"Seth (→): {self.seth_count} (next: seth/{self.seth_next:03d}.png)"
            )
        )

    def handle_choice(self, category: str) -> None:
        if self.current_file is None or not self.current_file.exists() or self.current_idx is None:
            self.load_next()
            return

        orig_path = self.current_file
        prev_seth_next = self.seth_next
        prev_other_next = self.other_next

        if category == "seth":
            target_dir = SETH_DIR
            prefix = "seth"
            idx = self.seth_next
            while (target_dir / f"{prefix}_{idx:03d}.png").exists() and (
                target_dir / f"{prefix}_{idx:03d}.png"
            ) != orig_path:
                idx += 1
            dest = target_dir / f"{prefix}_{idx:03d}.png"
            if dest != orig_path:
                orig_path.replace(dest)
            self.files[self.current_idx] = dest
            self.seth_next = idx + 1
            self.seth_count += 1
            print(f"Seth -> {dest}")

        elif category == "other":
            target_dir = OTHER_DIR
            prefix = "other"
            idx = self.other_next
            while (target_dir / f"{prefix}_{idx:03d}.png").exists() and (
                target_dir / f"{prefix}_{idx:03d}.png"
            ) != orig_path:
                idx += 1
            dest = target_dir / f"{prefix}_{idx:03d}.png"
            if dest != orig_path:
                orig_path.replace(dest)
            self.files[self.current_idx] = dest
            self.other_next = idx + 1
            self.other_count += 1
            print(f"Other -> {dest}")

        else:
            return

        self.history.append((orig_path, dest, category, prev_seth_next, prev_other_next))
        self.load_next()

    def undo_last(self) -> None:
        if not self.history:
            return

        orig_path, dest_path, category, prev_seth_next, prev_other_next = self.history.pop()

        if dest_path.exists() and dest_path != orig_path:
            # Ensure parent exists and restore original path
            orig_path.parent.mkdir(parents=True, exist_ok=True)
            dest_path.replace(orig_path)

        if category == "seth":
            self.seth_count = max(0, self.seth_count - 1)
            self.seth_next = prev_seth_next
        elif category == "other":
            self.other_count = max(0, self.other_count - 1)
            self.other_next = prev_other_next

        # Find the slot for this file and step back to show it again
        try:
            slot = self.files.index(dest_path)
            self.files[slot] = orig_path
        except ValueError:
            slot = max(0, self.index - 1)
            self.files[slot] = orig_path

        self.index = slot
        self.load_next()
        print(f"Undid last '{category}' -> restored {orig_path}")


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
    root.title("Face Re-Sorter — Other (←) / Seth (→) / Undo (Z)")
    FaceSorterApp(root, all_files)
    root.mainloop()


if __name__ == "__main__":
    main()