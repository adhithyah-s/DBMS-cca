# Arcade Machine and Prize Counter Management System

Coin Parade is a local operator console for selling tokens, recording plays, handing out prizes and maintaining cabinets. The Flask application submits commands to MySQL. The database enforces the balance and stock rules even when a command comes directly from a SQL client.

## Set up and run

Use Python 3.11 or newer and MySQL Community Server 8.0.16 or newer (tested on 8.4.8). Run commands from `arcade-project/`. Bootstrap 5.3.3, Chart.js 4.4.8 and Press Start 2P are bundled under `static/vendor/`.

1. Start your MySQL server. From the project directory, open the MySQL command-line client with `mysql -u root -p`. Use an administrator or migration account with permission to create triggers and routines. On a binary-logged server MySQL may require additional privileges for trigger creation.
2. In that client, run the following on a **new, empty database**. The seed uses the initial auto-increment IDs and should run once. Install the procedures and triggers before the seed.

   ```sql
   CREATE DATABASE arcade CHARACTER SET utf8mb4;
   USE arcade;
   SOURCE schema.sql
   SOURCE procedures.sql
   SOURCE seed.sql
   ```

3. Create a local application account. Substitute a private password and use the same value in your local environment file.

   ```sql
   CREATE USER 'arcade_app'@'127.0.0.1' IDENTIFIED BY 'replace_with_local_password';
   GRANT SELECT, INSERT, UPDATE, EXECUTE ON arcade.* TO 'arcade_app'@'127.0.0.1';
   ```

4. In PowerShell, create a virtual environment and install the packages.

   ```powershell
   python -m venv .venv
   .\.venv\Scripts\python -m pip install -r requirements.txt
   .\.venv\Scripts\python -c "import secrets; print(secrets.token_hex(32))"
   ```

5. For a new installation, copy `.env.example` to `.env`. Set the host, port, database name, username, password and the generated `SECRET_KEY`. Keep the locally configured `.env` when using the instance prepared in this workspace. Git ignores it.
6. Run `.\.venv\Scripts\python app.py` and open [the local dashboard](http://127.0.0.1:5000). On macOS/Linux use `.venv/bin/python` in place of the Windows interpreter path. For the local classroom demo, keep Flask on its default loopback address.

### Restart the prepared Windows demo

The running demo uses MySQL on port 33317 and Flask on port 5055. Its portable server and Python environment are in the Windows temporary directory. If both processes have stopped, run these commands in two PowerShell windows. Start the second from `arcade-project`.

```powershell
# Window 1
$lab = Join-Path $env:TEMP 'arcade-lab-01a265cd'
$base = Join-Path $lab 'mysql-8.4.8-winx64'
& "$base/bin/mysqld.exe" --no-defaults "--basedir=$base" "--datadir=$lab/data" --bind-address=127.0.0.1 --port=33317 --mysqlx=OFF --console

# Window 2
& "$env:TEMP/arcade-py-01a265cd/Scripts/python.exe" -m flask --app app run --port=5055
```

For a permanent installation or another computer, follow the fresh setup above. Clearing Windows temporary files can remove the prepared server and its data.

## Vercel and the shared SQL terminal

Vercel serves the Flask object in `app.py`. Set `ARCADE_HOSTED=1`, a random `SECRET_KEY` (at least 32 characters), and a separate `ARCADE_ACCESS_CODE` (at least 24 random ASCII characters) in the project's production environment. Use the same signing key across workers. Rotate the signing key to invalidate existing sessions. All operators with the code have access to player information and counter operations.

Set `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER` and `DB_PASSWORD` on Vercel and in your ignored local `.env.cloud`. Remote MySQL connections verify the server certificate and hostname. Keep the original local `.env` for offline use. The local database and cloud database are independent after migration.

To migrate an existing arcade, create the tables with `schema.sql` on a fresh MySQL database. Copy the data including IDs and historical costs before installing `procedures.sql`, so play triggers cannot debit the cards twice. Skip the demo seed during migration. Verify all rows, three triggers, two procedures and four views before switching traffic. On Linux use the exact table names from the schema.

Run `python cloud_sql.py` in the project environment to open the MySQL client on the shared database. The banner identifies the host and schema. Run a query again after submitting an online form to see the latest committed values. An existing result grid is a snapshot.

```sql
SELECT player_id, name, card_balance, total_tickets FROM Player ORDER BY player_id;
SELECT session_id, player_id, machine_id, score, tickets_won, play_time
FROM Game_Session ORDER BY session_id DESC LIMIT 5;
SELECT * FROM Redemption ORDER BY redemption_id DESC LIMIT 5;
```

## Operator pages

| Page | Work performed |
|---|---|
| `/` | Cash received from token purchases, active cabinets, gross tickets issued today, stock alerts, recent transactions |
| `/players` | Find a player by name or phone, issue a card, open its session and redemption histories |
| `/buy-tokens` | Sell tokens in multiples of ₹10 and record the staff member |
| `/play` | Enter the score. Each complete 10 points earns one ticket, plus 50 tickets at 1,000 points or above |
| `/prizes` | Browse, add or edit prize prices and stock |
| `/redeem` | Check the selected card's ticket balance and redeem a quantity of one prize per receipt |
| `/machines` | Pause or activate a cabinet, log an issue or mark it resolved. Logging pauses the cabinet. Staff explicitly reactivate it after checking outstanding issues |
| `/reports` | Compare machine revenue in rupees, unspent ticket balances, popular prizes, low stock and players with no receipts |

## Tables and text ER diagram

PK = primary key, FK = foreign key, UQ = unique candidate key. Each relationship below runs from one parent to zero or more children. Every child FK requires exactly one existing parent.

| Entity | Attributes | Purpose |
|---|---|---|
| Player | player_id PK, name, phone UQ, email, card_balance, total_tickets | Card holder, spendable tokens and spendable tickets |
| Machine | machine_id PK, name UQ, type, cost_per_play, status, location | Cabinet configuration and current play price in tokens |
| Staff | staff_id PK, name, role, shift | Counter and maintenance staff |
| Game_Session | session_id PK, player_id FK, machine_id FK, play_time, score, tickets_won, tokens_charged | One play and the actual charge at that time |
| Token_Purchase | purchase_id PK, player_id FK, staff_id FK, amount_paid, tokens_bought, purchase_time | Cash sale with the issued token quantity |
| Prize | prize_id PK, name UQ, category, ticket_cost, stock_qty | Current catalogue price and inventory |
| Redemption | redemption_id PK, player_id FK, staff_id FK, redeemed_at | Receipt header identifying the player, operator and time |
| Redemption_Item | redemption_id PK/FK, prize_id PK/FK, quantity, unit_ticket_cost | Receipt line with the ticket price in effect at redemption |
| Maintenance_Log | log_id PK, machine_id FK, staff_id FK, issue, log_date, resolved | Service issue, responsible employee and resolution flag |

```text
Player     1 ─── 0..* Game_Session     *..0 ─── 1 Machine
Player     1 ─── 0..* Token_Purchase   *..0 ─── 1 Staff
Player     1 ─── 0..* Redemption       *..0 ─── 1 Staff
Redemption 1 ─── 0..* Redemption_Item  *..0 ─── 1 Prize
Machine    1 ─── 0..* Maintenance_Log  *..0 ─── 1 Staff
```

A player can use many machines and each machine serves many players. Game_Session records those visits. Redemption_Item resolves the many-to-many relationship between receipts and prizes. The procedure always creates a header with one line. The composite line key supports more distinct prizes per receipt if the procedure is extended.

### Normalization and historical values

Attributes are atomic. Master data such as the player's phone, the employee's shift and the cabinet's location live only on their respective entities. Header facts depend on the receipt ID. Line quantity and the price actually charged depend on the complete receipt/prize pair. Editing a catalogue price leaves old receipts intact. The same principle applies to tokens charged for a play.

The master/detail design follows 3NF. The brief also requires materialized card balances and transaction quantities. Treat the token/ticket totals as synchronized summaries, and tokens issued and tickets awarded as recorded outcomes of the pricing and scoring policies in effect at the time. If one models the current exchange rate and award formula as permanent functional dependencies, storing both inputs and outputs introduces deliberate redundancy. Use the procedures and play insert path for transactions.

## DBMS concepts and implementation

| Concept | Example to explain |
|---|---|
| Keys and domain constraints | `schema.sql` defines PKs, required FKs, unique phone, enums, positive costs, nonnegative stock and balances. RESTRICT protects referenced history. CASCADE propagates parent key updates |
| BEFORE and AFTER triggers | `check_play` locks the player and reads the cabinet under a shared lock, rejects invalid plays and snapshots the cost. `settle_play` debits that many tokens and credits tickets in the same statement |
| Transactions and failure handling | `redeem_prize` locks player and prize, debits tickets and inserts the header. `check_prize_stock` validates the line against stock before the procedure decrements it. Any SQL exception rolls back every step and re-signals the error |
| Atomic purchase | `buy_tokens` checks for a positive multiple of ₹10 and commits a purchase row and balance update together |
| Views and aggregation | `leaderboard` orders current ticket balances. `machine_revenue` uses LEFT JOIN, COUNT and SUM, including zero-play machines. `low_stock_prizes` selects stock below five. `popular_prizes` groups receipt lines and uses HAVING on units claimed |
| Correlated subquery | The reports route uses NOT EXISTS to find players with no matching Redemption |
| SQL and presentation | `db.py` binds data parameters through mysql-connector-python. `app.py` translates SIGNAL errors into flash messages. Jinja renders the tables and Chart.js reads the same machine revenue rows |
| Cash versus play value | Dashboard sales measure money collected. Machine revenue values tokens consumed using the demo rate of ₹10 per token. Unspent balances account for the difference |

## Demo script for the viva

1. Open **Players**, add a new name and unique phone, then open the card. Both counters begin at zero.
2. In **Buy tokens**, select that card, choose Asha Rao and pay **₹100**. The card now holds **10 tokens**. The procedure recorded one sale.
3. In **Play**, choose **Space Blaster** and enter **1,000**. The play costs **3 tokens** and awards **150 tickets** (100 base + 50 bonus). Open the player detail page to show **7 tokens**, **150 tickets** and the session row.
4. In **Redeem**, choose **2 Orbit Stickers** at **10 tickets** each. Show the receipt, **130 remaining tickets**, and a stock reduction of two.
5. Record the current receipt count for this player. Request **1 Last Life Pin**, priced at **5 tickets** with **zero stock** in the seed. The ticket check succeeds, the procedure debits five and inserts a header, then the item trigger signals insufficient stock. The rollback restores **130 tickets**, leaves stock at zero and preserves the receipt count. Verify in player detail or run the queries below using the new card's phone.
6. Attempt a play on **Claw Lagoon**, which starts in maintenance. Show the flash alert and unchanged session history. Open **Reports** to show the cabinet's zero-play row and compare it with Space Blaster.

```sql
SET @player = (SELECT player_id FROM Player WHERE phone = 'your-demo-phone');
SELECT card_balance,total_tickets FROM Player WHERE player_id = @player;
SELECT COUNT(*) AS receipts FROM Redemption WHERE player_id = @player;
SELECT name,stock_qty FROM Prize WHERE name IN ('Orbit Sticker','Last Life Pin');
SELECT * FROM machine_revenue ORDER BY revenue_rs DESC;
```

## Verification

The fresh seed provides 15 players, 8 machines, 5 staff, 15 prizes, 30 plays, 15 purchases, 8 redemptions and 5 maintenance logs. The SQL scripts were loaded on MySQL 8.4.8 before Flask development. Verification included reconciling total token and ticket balances against transaction records, rejecting insufficient funds and maintenance plays, and comparing balances, stock and receipt counts around a failed redemption.

For a repeatable Flask/MySQL integration test, create a **disposable** database named `arcade_verify`, select it in the MySQL client, source the same three scripts and grant your app user the same privileges on it. The test writes records. In PowerShell run:

```powershell
$env:DB_NAME = 'arcade_verify'
.\.venv\Scripts\python -m unittest discover -s tests -v
Remove-Item Env:DB_NAME
```
