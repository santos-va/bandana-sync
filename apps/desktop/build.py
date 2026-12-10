#!/usr/bin/python3
"""Build a relocatable Debian package from explicitly selected application files."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]
FILES = ("apps/desktop/widget.py", "packages/widget/index.html",
         "packages/widget/widget.css", "packages/widget/view.mjs",
         "packages/core/session.mjs")


def build(output):
    with tempfile.TemporaryDirectory() as temporary:
        root = Path(temporary)
        app = root / "usr/share/bandana-sync"
        for name in FILES:
            target = app / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, target)
        launcher = root / "usr/bin/bandana-sync"
        launcher.parent.mkdir(parents=True)
        launcher.symlink_to("../share/bandana-sync/apps/desktop/widget.py")
        (app / FILES[0]).chmod(0o755)
        entry = root / "usr/share/applications/bandana-sync.desktop"
        entry.parent.mkdir()
        entry.write_text("[Desktop Entry]\nType=Application\nName=Bandana Sync\n"
                         "Exec=bandana-sync\nIcon=audio-input-microphone\n"
                         "Terminal=false\nCategories=Utility;\n")
        control = root / "DEBIAN/control"
        control.parent.mkdir()
        control.write_text("Package: bandana-sync\nVersion: 0.1.0~dev1\nArchitecture: all\n"
                           "Maintainer: Bandana Sync contributors <noreply@github.com>\n"
                           "Depends: python3-gi, gir1.2-gtk-3.0, gir1.2-webkit2-4.1, "
                           "gir1.2-ayatanaappindicator3-0.1\n"
                           "Description: Local Bandana Sync desktop widget\n")
        root.chmod(0o755)
        subprocess.run(["dpkg-deb", "--root-owner-group", "--build", root, output], check=True)


if __name__ == "__main__":
    os.umask(0o022)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    build(parser.parse_args().output.resolve())
