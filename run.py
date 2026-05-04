#!/usr/bin/env python3
"""
Usage:
    python run.py --config configs/shopify.yaml --input data/sites.txt
    python run.py --config configs/woocommerce.yaml --input data/sites.txt --output data/output/woo.csv
    python run.py --config configs/shopify.yaml --input data/sites.txt --concurrent 30 --timeout 25
"""
import argparse
import asyncio
import os
import sys
import yaml


def parse_args():
    parser = argparse.ArgumentParser(
        description="Generic tech-stack detector — detect any technology across a list of URLs."
    )
    parser.add_argument("--config",     required=True,  help="Path to a YAML detection config (e.g. configs/shopify.yaml)")
    parser.add_argument("--input",      required=True,  help="Path to input file with one URL per line")
    parser.add_argument("--output",     default=None,   help="Output CSV path (default: data/output/<tech>.csv)")
    parser.add_argument("--concurrent", type=int, default=20, help="Max parallel requests (default: 20)")
    parser.add_argument("--timeout",    type=int, default=20, help="Per-site timeout in seconds (default: 20)")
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

    tech_name = config.get("name", "unknown").lower().replace(" ", "_")
    output = args.output or f"data/output/{tech_name}.csv"

    from engine.core import run
    asyncio.run(run(
        config=config,
        urls=urls,
        output_path=output,
        concurrent=args.concurrent,
        timeout=args.timeout,
    ))


if __name__ == "__main__":
    main()
