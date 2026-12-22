"""Command line entry point."""
import argparse
import json
from pathlib import Path
import sys
from . import __version__, scan_video

def main(argv=None):
    parser = argparse.ArgumentParser(prog="afterbell-framecheck",
        description="Read-only local video checks for dark flashes, dark spans and possible freezes.")
    parser.add_argument("video", type=Path)
    parser.add_argument("--json", action="store_true", help="Print the report as JSON.")
    parser.add_argument("--report", type=Path, help="Also write JSON to a report file (will not overwrite existing files).")
    parser.add_argument("--max-seconds", type=int, default=180, help="Maximum permitted clip duration, 1–300 seconds.")
    parser.add_argument("--fail-on-findings", action="store_true", help="Exit 2 when any candidates are found.")
    parser.add_argument("--version", action="version", version=__version__)
    args = parser.parse_args(argv)
    try:
        if args.report and args.report.resolve() == args.video.resolve():
            raise ValueError("Report path must differ from the input video.")
        report = scan_video(args.video, max_seconds=args.max_seconds)
        serialized = json.dumps(report, indent=2, ensure_ascii=False)
        if args.report:
            with args.report.open("x", encoding="utf-8") as output:
                output.write(serialized + "\n")
        if args.json:
            print(serialized)
        else:
            print(f"{report['file_name']} | {report['frame_count']} frames | {report['duration_seconds']} s | {report['timing']}")
            if not report["findings"]:
                print("No candidates found by these checks.")
            for item in report["findings"]:
                print(f"{item['start_seconds']:8.3f}s–{item['end_seconds']:.3f}s  {item['kind']}: {item['reason']}")
            print(report["note"])
        return 2 if report["findings"] and args.fail_on_findings else 0
    except (ValueError, OSError) as exc:
        print(f"FrameCheck: {exc}", file=sys.stderr)
        return 1

if __name__ == "__main__":
    raise SystemExit(main())
