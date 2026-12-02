import argparse
import csv
from pathlib import Path


def generate_users(output_path: Path, count: int) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["username", "email", "password"])
        for i in range(1, count + 1):
            username = f"perfuser_{i:03d}"
            email = f"perfuser_{i:03d}@example.com"
            password = f"Pass@word{i:03d}"
            writer.writerow([username, email, password])


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate test users CSV for JMeter")
    parser.add_argument("--count", type=int, default=100, help="Number of users to generate")
    parser.add_argument("--out", type=Path, default=Path("data/users.csv"), help="Output CSV path")
    args = parser.parse_args()

    generate_users(args.out, args.count)
    print(f"Generated {args.count} users in {args.out}")


if __name__ == "__main__":
    main()
