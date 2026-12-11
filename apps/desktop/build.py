#!/usr/bin/python3
"""Build a relocatable Debian package from explicitly selected application files."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]
FILES = ("apps/desktop/widget.py", "apps/desktop/pairing.py", "apps/desktop/audio_routes.py", "apps/mobile/pair.html",
         "apps/mobile/clipboard.js", "apps/mobile/speaker.js", "apps/mobile/voice.js", "apps/mobile/voice-worklet.js",
         "packages/widget/mic.svg", "packages/core/initial-state.json")


def build(output):
    with tempfile.TemporaryDirectory() as temporary:
        root = Path(temporary)
        app = root / "usr/share/bandana-sync"
        icon_files = [str(file.relative_to(ROOT)) for file in (ROOT / "packages/widget/icons").iterdir()
                      if file.suffix == ".svg" or file.name == "LICENSE"]
        for name in (*FILES, *icon_files):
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
        startup = root / "etc/xdg/autostart/bandana-sync.desktop"
        startup.parent.mkdir(parents=True)
        startup.write_text(entry.read_text().replace("Exec=bandana-sync\n",
                                                     "Exec=bandana-sync --background\n"))
        control = root / "DEBIAN/control"
        control.parent.mkdir()
        (control.parent / "conffiles").write_text("/etc/xdg/autostart/bandana-sync.desktop\n")
        control.write_text("Package: bandana-sync\nVersion: 0.1.0~dev15\nArchitecture: all\n"
                           "Maintainer: Bandana Sync contributors <noreply@github.com>\n"
                           "Depends: util-linux, pipewire-bin, gir1.2-soup-3.0, glib-networking, python3-qrcode, python3-pil, python3-gi, gir1.2-gtk-3.0, librsvg2-common, "
                           "gir1.2-ayatanaappindicator3-0.1\n"
                           "Description: Local Bandana Sync desktop widget\n")
        root.chmod(0o755)
        subprocess.run(["dpkg-deb", "--root-owner-group", "--build", root, output], check=True)


if __name__ == "__main__":
    os.umask(0o022)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    build(parser.parse_args().output.resolve())
