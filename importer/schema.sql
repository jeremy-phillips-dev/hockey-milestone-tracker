CREATE TABLE source(key TEXT PRIMARY KEY, url TEXT, retrieved_utc TEXT);
CREATE TABLE season(id TEXT PRIMARY KEY, label TEXT, scope TEXT, start_year INTEGER,
                    team TEXT, division TEXT, decision TEXT);
CREATE TABLE player(id TEXT PRIMARY KEY, name TEXT);
CREATE VIEW named_player AS SELECT * FROM player
    WHERE lower(name) NOT IN ('delete delete', 'default game', 'defaulted game');
CREATE TABLE roster(season TEXT, pid TEXT, jersey TEXT, role TEXT, PRIMARY KEY(season,pid));
CREATE TABLE skater(season TEXT, pid TEXT, gp INTEGER, g INTEGER, a INTEGER, pts INTEGER,
                    pim INTEGER, sh INTEGER, pp INTEGER);
CREATE TABLE goalie(season TEXT, pid TEXT, gp INTEGER, w INTEGER, l INTEGER, t INTEGER,
                    ga INTEGER, so INTEGER);
CREATE TABLE standing(season TEXT, gp INTEGER, w INTEGER, l INTEGER, t INTEGER,
                      pts INTEGER, gf INTEGER, ga INTEGER);
CREATE TABLE game(season TEXT, id TEXT PRIMARY KEY, day TEXT, clock TEXT, rink TEXT,
                  side TEXT, opponent TEXT, status TEXT, result TEXT, gf INTEGER, ga INTEGER);
CREATE TABLE line(game TEXT, pid TEXT, g INTEGER, a INTEGER, pts INTEGER, pim INTEGER,
                  PRIMARY KEY(game,pid));
CREATE TABLE goalie_line(game TEXT, pid TEXT, sa INTEGER, ga INTEGER, saves INTEGER, minutes TEXT,
                         PRIMARY KEY(game,pid));
CREATE VIEW record AS SELECT season, count(*) gp, sum(result LIKE '%W') w,
    sum(result LIKE '%L') l, sum(result='T') t, sum(gf) gf, sum(ga) ga
    FROM game WHERE gf IS NOT NULL GROUP BY season;
