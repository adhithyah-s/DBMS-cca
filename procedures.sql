DELIMITER $$

CREATE TRIGGER check_play BEFORE INSERT ON Game_Session FOR EACH ROW
BEGIN
    DECLARE v_status VARCHAR(16);
    DECLARE v_cost, v_balance INT;
    -- Lock the cabinet price and serialize spending on the same card.
    SELECT status, cost_per_play INTO v_status, v_cost FROM Machine
        WHERE machine_id = NEW.machine_id FOR SHARE;
    SELECT card_balance INTO v_balance FROM Player
        WHERE player_id = NEW.player_id FOR UPDATE;
    IF v_status = 'maintenance' THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'This machine is under maintenance.';
    ELSEIF v_balance < v_cost THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Insufficient tokens. Top up the card first.';
    END IF;
    SET NEW.tokens_charged = v_cost;
END$$

CREATE TRIGGER settle_play AFTER INSERT ON Game_Session FOR EACH ROW
BEGIN
    UPDATE Player SET card_balance = card_balance - NEW.tokens_charged,
                      total_tickets = total_tickets + NEW.tickets_won
    WHERE player_id = NEW.player_id;
END$$

CREATE TRIGGER check_prize_stock BEFORE INSERT ON Redemption_Item FOR EACH ROW
BEGIN
    DECLARE v_stock, v_cost INT;
    SELECT stock_qty, ticket_cost INTO v_stock, v_cost FROM Prize
        WHERE prize_id = NEW.prize_id FOR UPDATE;
    IF NEW.quantity > v_stock THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Insufficient stock for that quantity.';
    END IF;
    SET NEW.unit_ticket_cost = v_cost;
END$$

CREATE PROCEDURE redeem_prize(IN p_player_id INT, IN p_staff_id INT, IN p_prize_id INT, IN p_qty INT)
BEGIN
    DECLARE v_tickets, v_cost, v_receipt INT;
    DECLARE v_total BIGINT;
    DECLARE EXIT HANDLER FOR SQLEXCEPTION
    BEGIN
        ROLLBACK;
        RESIGNAL;
    END;
    START TRANSACTION;
    IF p_qty IS NULL OR p_qty < 1 THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Choose a positive quantity.';
    END IF;
    SELECT total_tickets INTO v_tickets FROM Player WHERE player_id = p_player_id FOR UPDATE;
    SELECT ticket_cost INTO v_cost FROM Prize WHERE prize_id = p_prize_id FOR UPDATE;
    IF v_tickets IS NULL OR v_cost IS NULL THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Player or prize could not be found.';
    END IF;
    SET v_total = CAST(v_cost AS SIGNED) * p_qty;
    IF v_tickets < v_total THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Insufficient tickets for this redemption.';
    END IF;
    UPDATE Player SET total_tickets = total_tickets - v_total WHERE player_id = p_player_id;
    INSERT INTO Redemption (player_id, staff_id) VALUES (p_player_id, p_staff_id);
    SET v_receipt = LAST_INSERT_ID();
    -- The item trigger checks the original stock. Its SIGNAL undoes the debit and header.
    INSERT INTO Redemption_Item (redemption_id, prize_id, quantity) VALUES (v_receipt, p_prize_id, p_qty);
    UPDATE Prize SET stock_qty = stock_qty - p_qty WHERE prize_id = p_prize_id;
    COMMIT;
END$$

CREATE PROCEDURE buy_tokens(IN p_player_id INT, IN p_staff_id INT, IN p_amount_paid DECIMAL(10,2))
BEGIN
    DECLARE v_tokens INT;
    DECLARE EXIT HANDLER FOR SQLEXCEPTION
    BEGIN
        ROLLBACK;
        RESIGNAL;
    END;
    START TRANSACTION;
    IF p_amount_paid IS NULL OR p_amount_paid <= 0 OR MOD(p_amount_paid, 10) <> 0 THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Enter a positive multiple of Rs 10.';
    END IF;
    SET v_tokens = p_amount_paid DIV 10;
    UPDATE Player SET card_balance = card_balance + v_tokens WHERE player_id = p_player_id;
    INSERT INTO Token_Purchase (player_id, staff_id, amount_paid, tokens_bought)
        VALUES (p_player_id, p_staff_id, p_amount_paid, v_tokens);
    COMMIT;
END$$

DELIMITER ;

CREATE VIEW leaderboard AS
SELECT player_id, name, total_tickets FROM Player ORDER BY total_tickets DESC, player_id;

CREATE VIEW machine_revenue AS
SELECT m.machine_id, m.name, COUNT(g.session_id) AS plays,
       COALESCE(SUM(g.tokens_charged), 0) * 10 AS revenue_rs
FROM Machine m LEFT JOIN Game_Session g ON g.machine_id = m.machine_id
GROUP BY m.machine_id, m.name;

CREATE VIEW low_stock_prizes AS
SELECT prize_id, name, stock_qty FROM Prize WHERE stock_qty < 5;

CREATE VIEW popular_prizes AS
SELECT p.prize_id, p.name, SUM(i.quantity) AS units_redeemed
FROM Prize p JOIN Redemption_Item i ON i.prize_id = p.prize_id
GROUP BY p.prize_id, p.name HAVING SUM(i.quantity) >= 1;
