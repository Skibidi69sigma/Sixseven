-- Leaderboard
SELECT
    u.username AS name,
    COALESCE(MAX(gr.kills), 0) AS kills
FROM users u
LEFT JOIN game_runs gr ON gr.user_id = u.id
GROUP BY u.id, u.username
ORDER BY kills DESC, u.username ASC;

-- Seznam uživatelů včetně rolí
SELECT
    u.username,
    u.created_at,
    r.name AS role_name
FROM users u
LEFT JOIN user_roles ur ON ur.user_id = u.id
LEFT JOIN roles r ON r.id = ur.role_id
ORDER BY u.username ASC, r.name ASC;

-- UPDATE příklad
UPDATE users
SET username = 'NewName'
WHERE username = 'OldName';

-- DELETE příklad
DELETE FROM users
WHERE username = 'Petr2';