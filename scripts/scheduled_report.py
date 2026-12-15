import os
import sys
import tomllib
from pathlib import Path


SETTINGS = Path(__file__).resolve().parents[1] / "deploy/cron/settings.toml"
REPORTS = {"institutional_flows", "foreign_rankings", "margin_balances"}


def load_switches():
    with SETTINGS.open("rb") as stream:
        settings = tomllib.load(stream)
    reports = settings.get("reports")
    if set(settings) != {"enabled", "reports"} or not isinstance(settings["enabled"], bool):
        raise ValueError("請設定布林值 enabled 和 [reports] 區段")
    if not isinstance(reports, dict) or reports.keys() != REPORTS:
        raise ValueError("[reports] 須包含且僅包含 " + ", ".join(sorted(REPORTS)))
    if not all(isinstance(value, bool) for value in reports.values()):
        raise ValueError("日報開關只接受 true 或 false")
    return {name: settings["enabled"] and value for name, value in reports.items()}


def main():
    try:
        switches = load_switches()
    except (OSError, ValueError) as exc:
        sys.exit(f"排程設定 {SETTINGS} 讀取失敗，停止執行。{exc}")
    if sys.argv[1:] == ["--check"]:
        return
    if len(sys.argv) < 2 or sys.argv[1] not in switches:
        sys.exit("請指定有效的排程日報名稱")
    name = sys.argv[1]
    if not switches[name]:
        print(f"{name} 排程已停用，跳過本次日報")
        return
    os.execv(sys.executable, [sys.executable, "-m", f"scripts.tw_{name}", *sys.argv[2:]])


if __name__ == "__main__":
    main()
