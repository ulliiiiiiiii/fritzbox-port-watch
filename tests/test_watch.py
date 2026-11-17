import os
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "fritzbox-port-watch.sh"


def entry(proto, port, client, desc):
    return (f"<NewRemoteHost></NewRemoteHost><NewExternalPort>{port}</NewExternalPort><NewProtocol>{proto}</NewProtocol>"
            f"<NewInternalPort>{port}</NewInternalPort><NewInternalClient>{client}</NewInternalClient>"
            f"<NewEnabled>1</NewEnabled><NewPortMappingDescription>{desc}</NewPortMappingDescription>")


def run(tmp_path, entries, reachable=True):
    box = tmp_path / "box"
    box.mkdir(exist_ok=True)
    for old in box.iterdir():
        old.unlink()
    for i, text in enumerate(entries):
        (box / f"{i}.xml").write_text(text)
    fakebin = tmp_path / "bin"
    fakebin.mkdir(exist_ok=True)
    (fakebin / "curl").write_bytes((ROOT / "tests" / "fakebin" / "curl").read_bytes())
    (fakebin / "curl").chmod(0o755)
    (fakebin / "logger").write_text('#!/bin/sh\necho "$@" >> "$FAKE_LOG"\n')
    (fakebin / "logger").chmod(0o755)
    (fakebin / "notify-capture").write_text('#!/bin/sh\necho "$@" >> "$FAKE_NOTIFIED"\n')
    (fakebin / "notify-capture").chmod(0o755)
    env = {**os.environ, "PATH": f"{fakebin}:{os.environ['PATH']}", "FAKE_BOX": str(box),
           "FAKE_REACHABLE": "0" if reachable else "7", "FAKE_LOG": str(tmp_path / "logger.txt"),
           "FRITZBOX_WATCH_DIR": str(tmp_path / "state"),
           "FAKE_NOTIFIED": str(tmp_path / "notified.txt"), "FRITZBOX_WATCH_NOTIFY": "notify-capture --urgent"}
    return subprocess.run(["bash", str(SCRIPT)], env=env, capture_output=True, text=True, check=False)


def test_first_run_records_the_forwardings(tmp_path):
    result = run(tmp_path, [entry("TCP", 3074, "192.168.1.20", "console"), entry("UDP", 3478, "192.168.1.20", "voice")])
    assert result.returncode == 0
    assert (tmp_path / "state" / "forwardings.txt").read_text().splitlines() == [
        "TCP 3074 -> 192.168.1.20 (console)", "UDP 3478 -> 192.168.1.20 (voice)"]
    assert "first run: 2 forwarding(s)" in (tmp_path / "state" / "changes.log").read_text()
    assert not (tmp_path / "notified.txt").exists()


def test_unchanged_list_stays_quiet_and_a_new_forwarding_is_reported(tmp_path):
    console = entry("TCP", 3074, "192.168.1.20", "console")
    run(tmp_path, [console])
    run(tmp_path, [console])
    assert "changed" not in (tmp_path / "state" / "changes.log").read_text()
    run(tmp_path, [console, entry("TCP", 8080, "192.168.1.66", "something")])
    log = (tmp_path / "state" / "changes.log").read_text()
    assert "port forwardings changed" in log and "TCP 8080 -> 192.168.1.66 (something)" in log
    assert (tmp_path / "notified.txt").read_text().startswith("--urgent FRITZ!Box port forwardings changed")
    assert "fritzbox-port-watch" in (tmp_path / "logger.txt").read_text()


def test_unreachable_box_reports_nothing(tmp_path):
    run(tmp_path, [entry("TCP", 3074, "192.168.1.20", "console")])
    result = run(tmp_path, [], reachable=False)
    assert result.returncode == 0
    assert "changed" not in (tmp_path / "state" / "changes.log").read_text()
    assert not (tmp_path / "notified.txt").exists()
