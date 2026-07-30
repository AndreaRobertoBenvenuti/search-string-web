#!/usr/bin/env python3
"""
Usage:
    python run.py --config configs/ecommerce/shopify.yaml --input detectors/shopify/data/siti.txt
    python run.py --config configs/ecommerce/woocommerce.yaml --input detectors/shopify/data/siti.txt --output data/output/woo.csv

    # Polite mode — safe for scanning unknown sites
    python run.py --config configs/ecommerce/shopify.yaml --input detectors/shopify/data/siti.txt \\
        --concurrent 10 --delay-min 1 --delay-max 3 --domain-gap 2 --respect-robots

    # Faster mode — trusted lists, no repeated domains
    python run.py --config configs/ecommerce/shopify.yaml --input detectors/shopify/data/siti.txt \\
        --concurrent 30 --timeout 25
"""
import argparse
import asyncio
import os
import sys
import yaml

# Windows consoles default to cp1252, which cannot encode the emoji used in the
# progress output — force UTF-8 so the run doesn't die on the first print.
for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")


def parse_args():
    parser = argparse.ArgumentParser(
        description="Generic tech-stack detector — detect any technology across a list of URLs.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )

    # Core
    parser.add_argument("--config",     required=True,  help="Path to a YAML detection config")
    parser.add_argument("--input",      required=True,  help="Path to input file (one URL per line)")
    parser.add_argument("--output",     default=None,   help="Output CSV path (default: data/output/<tech>.csv)")
    parser.add_argument("--concurrent", type=int, default=20, help="Max parallel requests")
    parser.add_argument("--timeout",    type=int, default=20, help="Per-site timeout in seconds")

    # Anti-DDoS perception
    group = parser.add_argument_group("politeness (anti-DDoS perception)")
    group.add_argument("--delay-min",      type=float, default=0.0,
                       help="Min random jitter delay before each request (seconds)")
    group.add_argument("--delay-max",      type=float, default=0.0,
                       help="Max random jitter delay before each request (seconds)")
    group.add_argument("--domain-gap",     type=float, default=0.0,
                       help="Min gap between consecutive requests to the same domain (seconds)")
    group.add_argument("--respect-robots", action="store_true", default=False,
                       help="Skip URLs disallowed by robots.txt")

    return parser.parse_args()


def load_config(path: str) -> dict:
    if not os.path.exists(path):
        print(f"❌ Config file not found: {path}")
        sys.exit(1)
    with open(path, "r") as f:
        return yaml.safe_load(f)


def load_urls(path: str) -> list[str]:
    if not os.path.exists(path):
        print(f"❌ Input file not found: {path}")
        sys.exit(1)
    with open(path, "r") as f:
        return [line.strip() for line in f if line.strip()]


def main():
    args = parse_args()
    config = load_config(args.config)
    urls = load_urls(args.input)

    tech_name = config.get("name", "unknown").lower().replace(" ", "_").replace("(", "").replace(")", "")
    output = args.output or f"data/output/{tech_name}.csv"

    from engine.core import run
    asyncio.run(run(
        config=config,
        urls=urls,
        output_path=output,
        concurrent=args.concurrent,
        timeout=args.timeout,
        delay_min=args.delay_min,
        delay_max=args.delay_max,
        domain_gap=args.domain_gap,
        respect_robots=args.respect_robots,
    ))


if __name__ == "__main__":
    main()
