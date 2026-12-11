-- Run in an empty MySQL 8.0.16+ database. All financial records use InnoDB.
CREATE TABLE Player (
    player_id INT PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(80) NOT NULL,
    phone VARCHAR(20) NOT NULL UNIQUE,
    email VARCHAR(254),
    card_balance INT NOT NULL DEFAULT 0 CHECK (card_balance >= 0),
    total_tickets INT NOT NULL DEFAULT 0 CHECK (total_tickets >= 0)
) ENGINE=InnoDB;

CREATE TABLE Machine (
    machine_id INT PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(80) NOT NULL UNIQUE,
    type VARCHAR(40) NOT NULL,
    cost_per_play INT NOT NULL CHECK (cost_per_play > 0),
    status ENUM('active','maintenance') NOT NULL DEFAULT 'active',
    location VARCHAR(60) NOT NULL
) ENGINE=InnoDB;

CREATE TABLE Staff (
    staff_id INT PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(80) NOT NULL,
    role ENUM('cashier','technician','manager') NOT NULL,
    shift VARCHAR(40) NOT NULL
) ENGINE=InnoDB;

CREATE TABLE Game_Session (
    session_id INT PRIMARY KEY AUTO_INCREMENT,
    player_id INT NOT NULL,
    machine_id INT NOT NULL,
    play_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    score INT NOT NULL CHECK (score >= 0),
    tickets_won INT NOT NULL CHECK (tickets_won >= 0),
    tokens_charged INT NOT NULL DEFAULT 0 CHECK (tokens_charged > 0),
    FOREIGN KEY (player_id) REFERENCES Player(player_id) ON DELETE RESTRICT ON UPDATE CASCADE,
    FOREIGN KEY (machine_id) REFERENCES Machine(machine_id) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB;

CREATE TABLE Token_Purchase (
    purchase_id INT PRIMARY KEY AUTO_INCREMENT,
    player_id INT NOT NULL,
    staff_id INT NOT NULL,
    amount_paid DECIMAL(10,2) NOT NULL CHECK (amount_paid > 0),
    tokens_bought INT NOT NULL CHECK (tokens_bought > 0),
    purchase_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (player_id) REFERENCES Player(player_id) ON DELETE RESTRICT ON UPDATE CASCADE,
    FOREIGN KEY (staff_id) REFERENCES Staff(staff_id) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB;

CREATE TABLE Prize (
    prize_id INT PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(80) NOT NULL UNIQUE,
    category VARCHAR(40) NOT NULL,
    ticket_cost INT NOT NULL CHECK (ticket_cost > 0),
    stock_qty INT NOT NULL CHECK (stock_qty >= 0)
) ENGINE=InnoDB;

CREATE TABLE Redemption (
    redemption_id INT PRIMARY KEY AUTO_INCREMENT,
    player_id INT NOT NULL,
    staff_id INT NOT NULL,
    redeemed_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (player_id) REFERENCES Player(player_id) ON DELETE RESTRICT ON UPDATE CASCADE,
    FOREIGN KEY (staff_id) REFERENCES Staff(staff_id) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB;

CREATE TABLE Redemption_Item (
    redemption_id INT NOT NULL,
    prize_id INT NOT NULL,
    quantity INT NOT NULL CHECK (quantity > 0),
    unit_ticket_cost INT NOT NULL DEFAULT 0 CHECK (unit_ticket_cost > 0),
    PRIMARY KEY (redemption_id, prize_id),
    FOREIGN KEY (redemption_id) REFERENCES Redemption(redemption_id) ON DELETE RESTRICT ON UPDATE CASCADE,
    FOREIGN KEY (prize_id) REFERENCES Prize(prize_id) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB;

CREATE TABLE Maintenance_Log (
    log_id INT PRIMARY KEY AUTO_INCREMENT,
    machine_id INT NOT NULL,
    staff_id INT NOT NULL,
    issue VARCHAR(255) NOT NULL,
    log_date DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    resolved BOOLEAN NOT NULL DEFAULT FALSE CHECK (resolved IN (0,1)),
    FOREIGN KEY (machine_id) REFERENCES Machine(machine_id) ON DELETE RESTRICT ON UPDATE CASCADE,
    FOREIGN KEY (staff_id) REFERENCES Staff(staff_id) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB;
