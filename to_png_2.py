from pathlib import Path
from PIL import Image, ImageOps

INPUT_DIR = Path(r"C:\Users\sethr\backup\Desktop\face_recognition\pictures")
OUTPUT_DIR = Path(r"C:\Users\sethr\backup\Desktop\face_recognition\png_photos")

START_INDEX = 377
SOURCE_EXTENSIONS = {".jpg", ".jpeg", ".png"}


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    source_files = sorted(
        p for p in INPUT_DIR.iterdir()
        if p.is_file() and p.suffix.lower() in SOURCE_EXTENSIONS
    )

    if not source_files:
        print(f"No JPG, JPEG, or PNG files found in {INPUT_DIR.resolve()}")
        return

    saved = 0
    next_idx = START_INDEX

    for src_path in source_files:
        out_path = OUTPUT_DIR / f"picture_{next_idx:03d}.png"
        while out_path.exists():
            next_idx += 1
            out_path = OUTPUT_DIR / f"picture_{next_idx:03d}.png"

        try:
            with Image.open(src_path) as img:
                img = ImageOps.exif_transpose(img)
                img.save(out_path, format="PNG")
            print(f"Saved: {src_path.name} -> {out_path.name}")
            saved += 1
            next_idx += 1
        except Exception as exc:
            print(f"Failed to process {src_path.name}: {exc}")

    print(
        f"\nDone. Saved {saved} of {len(source_files)} file(s) to {OUTPUT_DIR} "
        f"(ended at picture_{next_idx - 1:03d}.png)."
    )


if __name__ == "__main__":
    main()