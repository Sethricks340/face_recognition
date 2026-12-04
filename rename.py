from pathlib import Path

CROPPED_DIR = Path(r"C:\Users\sethr\backup\Desktop\face_recognition\cropped_faces")

FOLDERS_AND_PREFIXES: list[tuple[Path, str]] = [
    (CROPPED_DIR / "seth", "seth"),
    (CROPPED_DIR / "other", "other"),
]


def rename_folder_sequentially(folder: Path, prefix: str) -> int:
    """Rename all PNG files in `folder` to `<prefix>_001.png`, `<prefix>_002.png`, ..."""
    if not folder.exists():
        print(f"Folder not found, skipping: {folder}")
        return 0

    png_files = sorted(
        (p for p in folder.iterdir() if p.is_file() and p.suffix.lower() == ".png"),
        key=lambda p: p.name.lower(),
    )

    if not png_files:
        print(f"No PNG files found in {folder}")
        return 0

    # Step 1: Move to unique temporary names first to avoid collisions (e.g. seth_002 -> seth_001)
    temp_entries: list[tuple[Path, Path]] = []
    for idx, src_path in enumerate(png_files, start=1):
        temp_path = folder / f"__tmp_rename_{idx:05d}_{src_path.name}"
        src_path.replace(temp_path)
        temp_entries.append((temp_path, src_path))

    # Step 2: Rename to clean sequential <prefix>_xxx.png names
    for idx, (temp_path, orig_path) in enumerate(temp_entries, start=1):
        dest_path = folder / f"{prefix}_{idx:03d}.png"
        temp_path.replace(dest_path)
        print(f"{folder.name}/{orig_path.name}  ->  {folder.name}/{dest_path.name}")

    return len(temp_entries)


def main() -> None:
    total_renamed = 0
    for folder, prefix in FOLDERS_AND_PREFIXES:
        count = rename_folder_sequentially(folder, prefix)
        total_renamed += count

    print(f"\nDone. Renamed {total_renamed} PNG file(s) across seth and other.")


if __name__ == "__main__":
    main()