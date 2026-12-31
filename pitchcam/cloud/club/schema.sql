-- The clubs, their people and their matches. Times are milliseconds. Run again without harm.
CREATE TABLE IF NOT EXISTS users (id TEXT PRIMARY KEY, email TEXT NOT NULL UNIQUE, name TEXT NOT NULL, made INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS sessions (hash TEXT PRIMARY KEY, user TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE, until INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS codes (email TEXT PRIMARY KEY, hash TEXT NOT NULL, at INTEGER NOT NULL, tries INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS knocks (who TEXT NOT NULL, at INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS clubs (id TEXT PRIMARY KEY, name TEXT NOT NULL, colour INTEGER NOT NULL DEFAULT 0, plan TEXT, games INTEGER NOT NULL DEFAULT 0, paid INTEGER NOT NULL DEFAULT 0, customer TEXT, sub TEXT, made INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS admins (club TEXT NOT NULL REFERENCES clubs(id) ON DELETE CASCADE, user TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE, PRIMARY KEY (club, user));
CREATE TABLE IF NOT EXISTS teams (id TEXT PRIMARY KEY, club TEXT NOT NULL REFERENCES clubs(id) ON DELETE CASCADE, name TEXT NOT NULL, parents INTEGER NOT NULL DEFAULT 1, first INTEGER NOT NULL DEFAULT 1, made INTEGER NOT NULL, open INTEGER NOT NULL DEFAULT 0);
-- "open": the club shows the matches of this team to everybody, also without an account. Off until an admin says so, these are often children.
CREATE TABLE IF NOT EXISTS follows (user TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE, team TEXT NOT NULL REFERENCES teams(id) ON DELETE CASCADE, PRIMARY KEY (user, team));
CREATE TABLE IF NOT EXISTS squad (id TEXT PRIMARY KEY, team TEXT NOT NULL REFERENCES teams(id) ON DELETE CASCADE, no TEXT NOT NULL, name TEXT NOT NULL, pos TEXT NOT NULL DEFAULT '');
CREATE TABLE IF NOT EXISTS people (team TEXT NOT NULL REFERENCES teams(id) ON DELETE CASCADE, user TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE, role TEXT NOT NULL CHECK (role IN ('coach','player','parent')), no TEXT NOT NULL DEFAULT '', ok INTEGER NOT NULL DEFAULT 0, PRIMARY KEY (team, user));
CREATE TABLE IF NOT EXISTS invites (code TEXT PRIMARY KEY, club TEXT NOT NULL REFERENCES clubs(id) ON DELETE CASCADE, team TEXT REFERENCES teams(id) ON DELETE CASCADE, role TEXT, email TEXT, until INTEGER);
CREATE TABLE IF NOT EXISTS matches (id TEXT PRIMARY KEY, team TEXT NOT NULL REFERENCES teams(id) ON DELETE CASCADE, club TEXT NOT NULL REFERENCES clubs(id) ON DELETE CASCADE, opp TEXT NOT NULL, at INTEGER NOT NULL, home INTEGER NOT NULL DEFAULT 1, comp TEXT NOT NULL DEFAULT '', us INTEGER, them INTEGER, done INTEGER NOT NULL DEFAULT 0, yt TEXT, live INTEGER NOT NULL DEFAULT 0, open INTEGER NOT NULL DEFAULT 1);
-- A match is public when its team is ("open" there, only an admin switches it) and the match itself was not set to "Only the team".
CREATE TABLE IF NOT EXISTS films (id TEXT PRIMARY KEY, match TEXT NOT NULL REFERENCES matches(id) ON DELETE CASCADE, n INTEGER NOT NULL, size INTEGER NOT NULL, seconds INTEGER NOT NULL, upload TEXT NOT NULL, ready INTEGER NOT NULL DEFAULT 0, UNIQUE (match, n));
-- The own live of Hauk: "at" is when the last piece of the match arrived, "done" that it is over. The pieces themselves are in the storage, under l/<match>/.
CREATE TABLE IF NOT EXISTS airs (match TEXT PRIMARY KEY REFERENCES matches(id) ON DELETE CASCADE, at INTEGER NOT NULL, done INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS reports (match TEXT NOT NULL REFERENCES matches(id) ON DELETE CASCADE, user TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE, PRIMARY KEY (match, user));
-- One line per match that used up a game of the plan. It stays when the match is deleted: deleting does not give games back.
CREATE TABLE IF NOT EXISTS used (match TEXT PRIMARY KEY, club TEXT NOT NULL REFERENCES clubs(id) ON DELETE CASCADE, at INTEGER NOT NULL);
CREATE INDEX IF NOT EXISTS teams_club ON teams(club);
CREATE INDEX IF NOT EXISTS squad_team ON squad(team);
CREATE INDEX IF NOT EXISTS people_user ON people(user);
CREATE INDEX IF NOT EXISTS matches_team ON matches(team);
CREATE INDEX IF NOT EXISTS used_club ON used(club, at);
CREATE INDEX IF NOT EXISTS knocks_who ON knocks(who, at);
-- The private link of a match: whoever has it can watch, without an account. The app makes the key; without a line here there is no link.
CREATE TABLE IF NOT EXISTS links (match TEXT PRIMARY KEY REFERENCES matches(id) ON DELETE CASCADE, key TEXT NOT NULL UNIQUE);
-- Who is watching right now ("who" is a random number, no person), and how many have watched.
CREATE TABLE IF NOT EXISTS views (match TEXT NOT NULL REFERENCES matches(id) ON DELETE CASCADE, who TEXT NOT NULL, at INTEGER NOT NULL, PRIMARY KEY (match, who));
CREATE TABLE IF NOT EXISTS totals (match TEXT PRIMARY KEY REFERENCES matches(id) ON DELETE CASCADE, n INTEGER NOT NULL);
CREATE INDEX IF NOT EXISTS views_now ON views(match, at);
CREATE INDEX IF NOT EXISTS views_old ON views(at);
