"""Open the MySQL CLI on the same remote database used by Vercel."""
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

import certifi
from dotenv import dotenv_values


def main():
    config = dotenv_values(Path(__file__).with_name(".env.cloud"), interpolate=False)
    required = ("DB_HOST", "DB_PORT", "DB_NAME", "DB_USER", "DB_PASSWORD")
    if any(not config.get(key) for key in required):
        raise SystemExit("Set the cloud MySQL connection details in .env.cloud first.")
    mysql = shutil.which("mysql")
    if not mysql:
        portable = Path(tempfile.gettempdir()) / "arcade-lab-01a265cd/mysql-8.4.8-winx64/bin/mysql.exe"
        if not portable.is_file():
            raise SystemExit("Install the MySQL 8 client and add mysql to PATH.")
        mysql = str(portable)

    args = [
        mysql, "--no-defaults", "--no-login-paths", "--protocol=TCP",
        "--ssl-mode=VERIFY_IDENTITY", "--ssl-ca=" + certifi.where(),
        "--host=" + config["DB_HOST"], "--port=" + str(int(config["DB_PORT"])),
        "--user=" + config["DB_USER"], "--database=" + config["DB_NAME"],
        "--prompt=cloud [\\d] > ", "--init-command=SET SESSION autocommit=1",
    ]
    print("Cloud MySQL", config["DB_HOST"], config["DB_NAME"], flush=True)
    return subprocess.call(args, env={**os.environ, "MYSQL_PWD": config["DB_PASSWORD"]})


if __name__ == "__main__":
    raise SystemExit(main())
