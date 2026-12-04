from pathlib import Path
import tkinter as tk
from PIL import Image, ImageTk

PNG_DIR = Path(r"C:\Users\sethr\backup\Desktop\face_recognition\png_photos")
OUTPUT_DIR = Path(r"C:\Users\sethr\backup\Desktop\face_recognition\cropped_faces")

# Optional padding around the drawn box (0.0 = exact box, 0.25 = 25% extra margin)
PADDING = 0.15

# Max window size on screen so large phone photos stay easy to see
MAX_WIN_W = 1200
MAX_WIN_H = 800


class FaceCropApp:
    def __init__(self, root: tk.Tk, image_paths: list[Path]) -> None:
        self.root = root
        self.image_paths = image_paths
        self.index = 0
        self.crop_count_for_photo = 0
        self.total_saved = 0

        self.pil_img: Image.Image | None = None
        self.orig_w = 0
        self.orig_h = 0
        self.disp_w = 0
        self.disp_h = 0
        self.scale = 1.0
        self.tk_img: ImageTk.PhotoImage | None = None

        self.start_x = 0
        self.start_y = 0
        self.rect_id: int | None = None

        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

        # Top control bar
        controls = tk.Frame(root, padx=8, pady=6)
        controls.pack(fill=tk.X)

        self.status_label = tk.Label(controls, text="", anchor="w", font=("Segoe UI", 10, "bold"))
        self.status_label.pack(side=tk.LEFT)

        tk.Button(controls, text="Clear Box", command=self.clear_box).pack(side=tk.RIGHT, padx=4)
        tk.Button(controls, text="Next Photo (Enter)", command=self.next_photo).pack(side=tk.RIGHT, padx=4)

        hint = tk.Label(
            root,
            text="Drag over a face and release to save a crop. Draw multiple boxes on one photo as needed. Press Enter or 'Next Photo' to advance.",
            anchor="w",
            padx=8,
            pady=2,
            fg="#444444",
        )
        hint.pack(fill=tk.X)

        # Image canvas
        self.canvas = tk.Canvas(root, bg="#222222", highlightthickness=0)
        self.canvas.pack(fill=tk.BOTH, expand=True)

        self.canvas.bind("<ButtonPress-1>", self.on_press)
        self.canvas.bind("<B1-Motion>", self.on_drag)
        self.canvas.bind("<ButtonRelease-1>", self.on_release)
        root.bind("<Return>", lambda _event: self.next_photo())
        root.bind("<Escape>", lambda _event: self.clear_box())

        self.load_current_photo()

    def load_current_photo(self) -> None:
        while self.index < len(self.image_paths):
            img_path = self.image_paths[self.index]
            self.index += 1

            if not img_path.exists():
                print(f"Missing file: {img_path}")
                continue

            try:
                with Image.open(img_path) as im:
                    self.pil_img = im.convert("RGB")
            except Exception as exc:
                print(f"Skipping unreadable image {img_path.name}: {exc}")
                continue

            self.current_path = img_path
            self.orig_w, self.orig_h = self.pil_img.size
            self.crop_count_for_photo = 0

            # Fit inside MAX_WIN_W x MAX_WIN_H while preserving aspect ratio
            self.scale = min(MAX_WIN_W / self.orig_w, MAX_WIN_H / self.orig_h, 1.0)
            self.disp_w = max(1, int(self.orig_w * self.scale))
            self.disp_h = max(1, int(self.orig_h * self.scale))

            resized = self.pil_img.resize((self.disp_w, self.disp_h), Image.Resampling.LANCZOS)
            self.tk_img = ImageTk.PhotoImage(resized)

            self.canvas.config(width=self.disp_w, height=self.disp_h)
            self.canvas.delete("all")
            self.canvas.create_image(0, 0, anchor=tk.NW, image=self.tk_img)
            self.rect_id = None

            self.update_status()
            return

        print(f"\nFinished reviewing all photos. Saved {self.total_saved} manual crop(s) to {OUTPUT_DIR}.")
        self.root.destroy()

    def update_status(self) -> None:
        remaining = len(self.image_paths) - self.index
        self.status_label.config(
            text=(
                f"File: {self.current_path.name}  |  "
                f"Remaining: {remaining}  |  "
                f"Crops from this photo: {self.crop_count_for_photo}  |  "
                f"Total saved: {self.total_saved}"
            )
        )

    def clear_box(self) -> None:
        if self.rect_id is not None:
            self.canvas.delete(self.rect_id)
            self.rect_id = None

    def on_press(self, event: tk.Event) -> None:
        self.clear_box()
        self.start_x = max(0, min(event.x, self.disp_w))
        self.start_y = max(0, min(event.y, self.disp_h))
        self.rect_id = self.canvas.create_rectangle(
            self.start_x, self.start_y, self.start_x, self.start_y,
            outline="#00FF66", width=2
        )

    def on_drag(self, event: tk.Event) -> None:
        if self.rect_id is None:
            return
        cur_x = max(0, min(event.x, self.disp_w))
        cur_y = max(0, min(event.y, self.disp_h))
        self.canvas.coords(self.rect_id, self.start_x, self.start_y, cur_x, cur_y)

    def on_release(self, event: tk.Event) -> None:
        if self.rect_id is None or self.pil_img is None:
            return

        end_x = max(0, min(event.x, self.disp_w))
        end_y = max(0, min(event.y, self.disp_h))

        dx1, dx2 = sorted((self.start_x, end_x))
        dy1, dy2 = sorted((self.start_y, end_y))

        # Ignore accidental tiny clicks
        if (dx2 - dx1) < 10 or (dy2 - dy1) < 10:
            self.clear_box()
            return

        # Map display coordinates back to original full-resolution PNG coordinates
        ox1 = int(dx1 / self.scale)
        oy1 = int(dy1 / self.scale)
        ox2 = int(dx2 / self.scale)
        oy2 = int(dy2 / self.scale)

        bw = ox2 - ox1
        bh = oy2 - oy1
        pad_x = int(bw * PADDING)
        pad_y = int(bh * PADDING)

        fx1 = max(0, ox1 - pad_x)
        fy1 = max(0, oy1 - pad_y)
        fx2 = min(self.orig_w, ox2 + pad_x)
        fy2 = min(self.orig_h, oy2 + pad_y)

        if fx2 > fx1 and fy2 > fy1:
            self.crop_count_for_photo += 1
            self.total_saved += 1

            # Avoid overwriting existing crops if re-running on the same photo
            crop_idx = self.crop_count_for_photo
            out_path = OUTPUT_DIR / f"{self.current_path.stem}_manual{crop_idx:02d}.png"
            while out_path.exists():
                crop_idx += 1
                out_path = OUTPUT_DIR / f"{self.current_path.stem}_manual{crop_idx:02d}.png"

            cropped = self.pil_img.crop((fx1, fy1, fx2, fy2))
            cropped.save(out_path, format="PNG")
            print(f"Saved: {out_path.name}")
            self.update_status()

        self.clear_box()

    def next_photo(self) -> None:
        self.load_current_photo()


def main() -> None:
    if not PNG_DIR.exists():
        print(f"PNG directory not found: {PNG_DIR.resolve()}")
        return

    image_paths = sorted(
        p for p in PNG_DIR.iterdir()
        if p.is_file() and p.suffix.lower() == ".png"
    )

    if not image_paths:
        print(f"No PNG files found in {PNG_DIR.resolve()}")
        return

    root = tk.Tk()
    root.title("Manual Face Cropper (All PNGs)")
    FaceCropApp(root, image_paths)
    root.mainloop()


if __name__ == "__main__":
    main()