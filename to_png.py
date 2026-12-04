from pathlib import Path
from PIL import Image, ImageOps
import pillow_heif

INPUT_DIR = Path(r"C:\Users\sethr\backup\Desktop\face_recognition\pictures")
OUTPUT_DIR = Path(r"C:\Users\sethr\backup\Desktop\face_recognition\png_photos")

HEIC_EXTENSIONS = {".heic", ".heif"}


def main() -> None:
    pillow_heif.register_heif_opener()
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    heic_files = sorted(
        p for p in INPUT_DIR.iterdir()
        if p.is_file() and p.suffix.lower() in HEIC_EXTENSIONS
    )

    if not heic_files:
        print(f"No HEIC/HEIF files found in {INPUT_DIR.resolve()}")
        return

    converted = 0
    deleted = 0

    for idx, heic_path in enumerate(heic_files, start=1):
        out_path = OUTPUT_DIR / f"picture_{idx:03d}.png"
        try:
            with Image.open(heic_path) as img:
                img = ImageOps.exif_transpose(img)
                img.save(out_path, format="PNG")
            print(f"Converted: {heic_path.name} -> {out_path.name}")
            converted += 1

            # Delete original only after the new PNG is successfully written
            heic_path.unlink()
            print(f"Deleted original: {heic_path.name}")
            deleted += 1
        except Exception as exc:
            print(f"Failed to convert {heic_path.name} (kept original): {exc}")

    print(
        f"\nDone. Converted {converted} of {len(heic_files)} file(s) to {OUTPUT_DIR} "
        f"and deleted {deleted} converted original(s)."
    )


if __name__ == "__main__":
    main()