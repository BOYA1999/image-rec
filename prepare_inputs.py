"""Create a private working copy with numerical inputs from Online Resource 2."""

import argparse
import hashlib
from pathlib import Path, PurePosixPath
import shutil
from zipfile import ZipFile


HERE = Path(__file__).resolve().parent
SUFFIXES = {".csv", ".xlsx", ".json", ".tsv", ".tcia"}
LICENSE_FILES = {"DATA_LICENSE.md", "Qian_DATA_LICENSE.md", "LICENSE_Qian.txt", "CITATION_Qian.cff"}
EXCLUDED = {"publishing", "supplement", "dependencies", "figures", "case_figures", "sci_figures",
            "sci_paper", "clinical_examples", "manuscript", "report", "revision_r2_cases"}


def prepare(archive_path, workdir):
    workdir = workdir.resolve()
    if workdir.is_relative_to(HERE) or HERE.is_relative_to(workdir):
        raise ValueError("Choose a private working directory outside the code checkout.")
    if workdir.exists() and (not workdir.is_dir() or any(workdir.iterdir())):
        raise ValueError("The output directory must be new or empty.")
    with ZipFile(archive_path) as archive:
        expected = {}
        for line in archive.read("SHA256SUMS.txt").decode("utf-8-sig").splitlines():
            digest, name = line.split(None, 1)
            expected[name.strip()] = digest
        prefix = "CT_Protocol_Pilot/"
        if prefix + "sources/pone.0166550.s003.xlsx" not in expected:
            raise ValueError("The archive does not contain the expected primary workbook.")
        for name, digest in expected.items():
            if not name.startswith(prefix):
                continue
            relative = PurePosixPath(name[len(prefix):])
            if "\\" in name or relative.is_absolute() or ".." in relative.parts or any(":" in s for s in relative.parts):
                raise ValueError("Invalid archive path.")
            if not EXCLUDED.isdisjoint(relative.parts):
                continue
            if relative.suffix.lower() not in SUFFIXES and relative.name not in LICENSE_FILES:
                continue
            data = archive.read(name)
            if hashlib.sha256(data).hexdigest() != digest:
                raise ValueError(f"Input checksum mismatch for {relative}")
            dest = workdir / relative
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(data)
    for source in sorted((HERE / "CT_Protocol_Pilot").rglob("*")):
        if source.is_file() and (source.suffix == ".py" or source.name == "LICENSE"):
            dest = workdir / source.relative_to(HERE / "CT_Protocol_Pilot")
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, dest)
    print(f"Private numerical working copy: {workdir}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("online_resource_2", type=Path)
    parser.add_argument("workdir", type=Path)
    args = parser.parse_args()
    prepare(args.online_resource_2, args.workdir)
