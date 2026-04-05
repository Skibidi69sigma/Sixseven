INSERT OR IGNORE INTO roles(name) VALUES ('player');
INSERT OR IGNORE INTO roles(name) VALUES ('admin');

INSERT OR IGNORE INTO users(username, password_hash) VALUES
('Petr', '8e5a3c750eaa7ff95c801b5f8db5bfd0069982dff855899081f090b1ffdc54ec'),
('Petr2', '0c991c641777897162c0af9065d9e1d5610e27d34add77f67eb74691397165f0');

INSERT OR IGNORE INTO game_runs(user_id, kills)
SELECT id, 3 FROM users WHERE username = 'Petr';

INSERT OR IGNORE INTO game_runs(user_id, kills)
SELECT id, 5 FROM users WHERE username = 'Petr2';