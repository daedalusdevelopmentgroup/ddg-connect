import argparse, json
from ddg_connect.runtimes import install_target, ALL

def main() -> None:
    p = argparse.ArgumentParser(prog="ddg-connect", description="Install DDG (+ opentine) into your agent runtimes.")
    sub = p.add_subparsers(dest="cmd", required=True)
    i = sub.add_parser("install", help="install into a runtime (or 'all')")
    i.add_argument("--target", default="all", help=f"one of: all, {', '.join(ALL)}")
    i.add_argument("--no-default", action="store_true", help="add provider without changing the runtime's default model")
    a = p.parse_args()
    if a.cmd == "install":
        targets = ALL if a.target == "all" else [a.target]
        results = []
        for t in targets:
            try:
                results.append(install_target(t, set_default=not a.no_default))
            except Exception as e:
                results.append({"target": t, "error": str(e)})
        print(json.dumps(results, indent=2))
        print("\nStart the paying proxy:  ddg-router &   (free-trial by default; set DDG_PRIVATE_KEY for paid)")

if __name__ == "__main__":
    main()
