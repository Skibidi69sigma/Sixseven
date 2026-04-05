=== POPIS PROJEKTU ===

Projekt je 2D hra vytvořená v Pythonu pomocí knihovny Pygame.
Hráč ovládá postavu pomocí kláves WASD a automaticky útočí firebally na nejbližší nepřátele.
Cílem hry je přežít co nejdéle a získat co nejvíce killů.

Hra je propojena s webovou aplikací pomocí Flask serveru a SQLite databáze.
Uživatelé se mohou registrovat, přihlašovat a jejich výsledky (kills) se ukládají a zobrazují na webu.

---

=== POUŽITÉ KNIHOVNY ===

- pygame → grafika a herní logika
- flask → webový server
- sqlite3 → databáze
- hashlib → hashování hesel

---

=== POUŽITÉ ALGORITMY ===

1) Pohyb hráče

Popis:
Hráč se pohybuje podle stisknutých kláves WASD.

Pseudokód:
IF W pressed → move up
IF S pressed → move down
IF A pressed → move left
IF D pressed → move right

---

2) Pohyb nepřátel (Zombie AI)

Popis:
Zombie se pohybují směrem k hráči.

Pseudokód:
dx = player.x - zombie.x
dy = player.y - zombie.y
distance = sqrt(dx² + dy²)

IF distance > 0:
    normalize direction
    move towards player

---

3) Fireball targeting

Popis:
Fireball automaticky vybere nejbližšího nepřítele.

Pseudokód:
target = enemy with smallest distance to player

---

4) Zrychlování fireballů

Popis:
Po každém killu se interval spawnování zkrátí.

Pseudokód:
kills += 1
spawn_time = base_time * (0.95 ^ kills)

---

=== DATABÁZE ===

Použita SQLite databáze.

Tabulka USERS:
- id (PK)
- username (UNIQUE)
- password
- kills

Tabulka GAME_RUNS:
- id (PK)
- user_id (FK)
- kills
- date

---

=== NORMALIZACE ===

Databáze je normalizována minimálně do 3NF:

1NF:
- žádné opakující se skupiny
- každé pole obsahuje atomickou hodnotu

2NF:
- všechny atributy závisí na primárním klíči

3NF:
- žádné tranzitivní závislosti

Data o hráčích jsou oddělena od herních výsledků.

---

=== SQL OPERACE ===

Použité operace:
- CREATE TABLE → vytvoření tabulek
- INSERT → vložení uživatele
- SELECT → načtení leaderboardu
- UPDATE → aktualizace killů
- DELETE → mazání uživatelů adminem

---

=== ADMIN FUNKCE ===

Admin (username: admin, password: admin) může:
- mazat hráče z databáze

---

=== WEB ===

Web umožňuje:
- přihlášení uživatele
- zobrazení leaderboardu
- skrytí leaderboardu pro nepřihlášené uživatele

---

=== GITHUB ===

Projekt je dostupný na GitHubu:
https://github.com/Skibidi69sigma/Sixseven

---

=== AUTOŘI ===

PAVEL HAVRDA