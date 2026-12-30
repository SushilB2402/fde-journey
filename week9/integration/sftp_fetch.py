import os
from pathlib import Path

import paramiko

from sftp_ingest import ingest_csv_to_sqlite

HOST = "127.0.0.1"
PORT = 2222
USERNAME = "demo"
REMOTE_DIR = "upload"
INCOMING = Path("incoming")


def connect() -> paramiko.SSHClient:
    client = paramiko.SSHClient()
    client.load_host_keys("known_hosts")
    client.set_missing_host_key_policy(paramiko.RejectPolicy())
    client.connect(
        HOST,
        port=PORT,
        username=USERNAME,
        password=os.environ["SFTP_PASSWORD"],
        look_for_keys=False,
        allow_agent=False,
        timeout=10,
    )
    return client


def download_csv_files() -> list[Path]:
    INCOMING.mkdir(exist_ok=True)
    downloaded = []
    with connect() as client, client.open_sftp() as sftp:
        for name in sorted(sftp.listdir(REMOTE_DIR)):
            if not name.endswith(".csv"):
                continue
            local = INCOMING / Path(name).name
            sftp.get(f"{REMOTE_DIR}/{name}", str(local))
            downloaded.append(local)
    return downloaded


def main() -> None:
    db_path = Path(os.environ.get("WEEK9_DB_PATH", "orders.db"))
    files = download_csv_files()
    if not files:
        print("No .csv files found")
    for csv_path in files:
        rejects_path = csv_path.with_suffix(".rejects.json")
        summary = ingest_csv_to_sqlite(csv_path, db_path, rejects_path)
        if summary.skipped_duplicate_file:
            print(f"{csv_path.name}: already loaded, skipped")
            continue
        print(
            f"{csv_path.name}: {summary.valid_rows} valid, "
            f"{len(summary.rejected_rows)} rejected, "
            f"{summary.upserted_orders} written"
        )
        for row in summary.rejected_rows:
            print(f"  row {row['row']}: {', '.join(row['reasons'])}")


if __name__ == "__main__":
    main()
