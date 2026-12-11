-- One-time demo fixture for a fresh schema. Start all cards at zero.
INSERT INTO Player (name,phone,email) VALUES
('Mira Rao','9000000001','mira@example.test'),
('Kabir Shah','9000000002','kabir@example.test'),
('Nila Das','9000000003','nila@example.test'),
('Aryan Paul','9000000004','aryan@example.test'),
('Tara Sen','9000000005','tara@example.test'),
('Ishan Lal','9000000006','ishan@example.test'),
('Diya Nair','9000000007','diya@example.test'),
('Rohan Bose','9000000008','rohan@example.test'),
('Anika Roy','9000000009','anika@example.test'),
('Dev Patel','9000000010','dev@example.test'),
('Leena Ali','9000000011','leena@example.test'),
('Arjun Jain','9000000012','arjun@example.test'),
('Zoya Khan','9000000013','zoya@example.test'),
('Neel Sethi','9000000014','neel@example.test'),
('Sara George','9000000015','sara@example.test');
INSERT INTO Staff (name,role,shift) VALUES
('Asha Rao','cashier','Morning'),('Sid Kapoor','cashier','Evening'),
('Vikram Dutt','technician','Morning'),('Ria Shah','technician','Evening'),('Manu Roy','manager','Day');

INSERT INTO Machine (name,type,cost_per_play,status,location) VALUES
('Space Blaster','Shooter',3,'active','Galaxy row'),
('Hoop Shot','Basketball',2,'active','Sports corner'),
('Whack-a-Mole','Reflex',2,'active','Garden row'),
('Neon Drift','Racing',4,'active','Speedway'),
('Beat Circuit','Rhythm',3,'active','Sound stage'),
('Pixel Pinball','Pinball',2,'active','Retro row'),
('Skee Galaxy','Skee-ball',2,'active','Galaxy row'),
('Claw Lagoon','Crane',3,'maintenance','Prize alley');

INSERT INTO Prize (name,category,ticket_cost,stock_qty) VALUES
('Orbit Sticker','Stationery',10,40),('Pixel Eraser','Stationery',15,25),
('Comet Keyring','Accessories',30,18),('Glow Wristband','Accessories',20,30),
('Mini Slime','Toys',35,12),('Rocket Pencil','Stationery',10,45),
('Star Spinner','Toys',40,15),('Moon Magnet','Accessories',25,10),
('Alien Plush','Plush',150,4),('Disco Duck','Toys',70,3),
('Retro Mug','Home',120,8),('Neon Yo-Yo','Toys',50,12),
('Galaxy Tote','Accessories',180,6),('Rainbow Spring','Toys',45,9),
('Last Life Pin','Accessories',5,0);

CALL buy_tokens(1, 1, 150);
CALL buy_tokens(2, 2, 200);
CALL buy_tokens(3, 1, 250);
CALL buy_tokens(4, 2, 300);
CALL buy_tokens(5, 1, 150);
CALL buy_tokens(6, 2, 200);
CALL buy_tokens(7, 1, 250);
CALL buy_tokens(8, 2, 300);
CALL buy_tokens(9, 1, 150);
CALL buy_tokens(10, 2, 200);
CALL buy_tokens(11, 1, 250);
CALL buy_tokens(12, 2, 300);
CALL buy_tokens(13, 1, 150);
CALL buy_tokens(14, 2, 200);
CALL buy_tokens(15, 1, 250);

-- Two plays per card. Both seed and app award 50 bonus tickets at 1,000 points.
INSERT INTO Game_Session (player_id, machine_id, score, tickets_won)
SELECT player_id, machine_id, score, (score DIV 10) + IF(score >= 1000,50,0)
FROM (
    SELECT 1 AS player_id, 1 AS machine_id, 440 AS score
    UNION ALL
    SELECT 2, 2, 463
    UNION ALL
    SELECT 3, 3, 486
    UNION ALL
    SELECT 4, 4, 509
    UNION ALL
    SELECT 5, 5, 532
    UNION ALL
    SELECT 6, 6, 555
    UNION ALL
    SELECT 7, 7, 578
    UNION ALL
    SELECT 8, 1, 601
    UNION ALL
    SELECT 9, 2, 624
    UNION ALL
    SELECT 10, 3, 647
    UNION ALL
    SELECT 11, 4, 670
    UNION ALL
    SELECT 12, 5, 693
    UNION ALL
    SELECT 13, 6, 716
    UNION ALL
    SELECT 14, 7, 739
    UNION ALL
    SELECT 15, 1, 762
    UNION ALL
    SELECT 1, 2, 785
    UNION ALL
    SELECT 2, 3, 808
    UNION ALL
    SELECT 3, 4, 831
    UNION ALL
    SELECT 4, 5, 854
    UNION ALL
    SELECT 5, 6, 877
    UNION ALL
    SELECT 6, 7, 900
    UNION ALL
    SELECT 7, 1, 923
    UNION ALL
    SELECT 8, 2, 946
    UNION ALL
    SELECT 9, 3, 969
    UNION ALL
    SELECT 10, 4, 992
    UNION ALL
    SELECT 11, 5, 1015
    UNION ALL
    SELECT 12, 6, 1038
    UNION ALL
    SELECT 13, 7, 1061
    UNION ALL
    SELECT 14, 1, 1084
    UNION ALL
    SELECT 15, 2, 1107
) AS demo_rounds;

CALL redeem_prize(1, 1, 1, 1);
CALL redeem_prize(2, 2, 2, 2);
CALL redeem_prize(3, 1, 3, 1);
CALL redeem_prize(4, 2, 4, 2);
CALL redeem_prize(5, 1, 5, 1);
CALL redeem_prize(6, 2, 6, 2);
CALL redeem_prize(7, 1, 1, 1);
CALL redeem_prize(8, 2, 2, 2);

INSERT INTO Maintenance_Log (machine_id,staff_id,issue,log_date,resolved) VALUES
(2,3,'Replaced hoop sensor',CURRENT_DATE - INTERVAL 5 DAY,TRUE),
(3,4,'Reseated mallet cable',CURRENT_DATE - INTERVAL 4 DAY,TRUE),
(4,3,'Calibrated steering',CURRENT_DATE - INTERVAL 3 DAY,TRUE),
(6,4,'Cleaned left flipper contact',CURRENT_DATE - INTERVAL 2 DAY,TRUE),
(8,3,'Claw motor stalls during lift',CURRENT_DATE,FALSE);
