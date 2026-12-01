CREATE TABLE IF NOT EXISTS public.ucl_season_winners (
    season_id  text NOT NULL PRIMARY KEY,
    season     text NOT NULL,
    team_name  text NOT NULL,
    ucl_title  integer NOT NULL DEFAULT 1 CHECK (ucl_title = 1)
);

INSERT INTO public.ucl_season_winners
    (season_id, season, team_name, ucl_title)
SELECT
    season_id,
    season,
    team_name,
    ucl_title
FROM (
VALUES
    ('19551956','1955-1956','real-madrid','Real Madrid',1),
    ('19561957','1956-1957','real-madrid','Real Madrid',1),
    ('19571958','1957-1958','real-madrid','Real Madrid',1),
    ('19581959','1958-1959','real-madrid','Real Madrid',1),
    ('19591960','1959-1960','real-madrid','Real Madrid',1),
    ('19601961','1960-1961','benfica','Benfica',1),
    ('19611962','1961-1962','benfica','Benfica',1),
    ('19621963','1962-1963','ac-milan','AC Milan',1),
    ('19631964','1963-1964','inter-milan','Inter Milan',1),
    ('19641965','1964-1965','inter-milan','Inter Milan',1),
    ('19651966','1965-1966','real-madrid','Real Madrid',1),
    ('19661967','1966-1967','celtic','Celtic',1),
    ('19671968','1967-1968','manchester-united','Manchester United',1),
    ('19681969','1968-1969','ac-milan','AC Milan',1),
    ('19691970','1969-1970','feyenoord','Feyenoord',1),
    ('19701971','1970-1971','ajax','Ajax',1),
    ('19711972','1971-1972','ajax','Ajax',1),
    ('19721973','1972-1973','ajax','Ajax',1),
    ('19731974','1973-1974','bayern-munich','Bayern Munich',1),
    ('19741975','1974-1975','bayern-munich','Bayern Munich',1),
    ('19751976','1975-1976','bayern-munich','Bayern Munich',1),
    ('19761977','1976-1977','liverpool','Liverpool',1),
    ('19771978','1977-1978','liverpool','Liverpool',1),
    ('19781979','1978-1979','nottingham-forest','Nottingham Forest',1),
    ('19791980','1979-1980','nottingham-forest','Nottingham Forest',1),
    ('19801981','1980-1981','liverpool','Liverpool',1),
    ('19811982','1981-1982','aston-villa','Aston Villa',1),
    ('19821983','1982-1983','hamburger-sv','Hamburger SV',1),
    ('19831984','1983-1984','liverpool','Liverpool',1),
    ('19841985','1984-1985','juventus','Juventus',1),
    ('19851986','1985-1986','steaua-bucuresti','Steaua București',1),
    ('19861987','1986-1987','porto','Porto',1),
    ('19871988','1987-1988','psv-eindhoven','PSV Eindhoven',1),
    ('19881989','1988-1989','ac-milan','AC Milan',1),
    ('19891990','1989-1990','ac-milan','AC Milan',1),
    ('19901991','1990-1991','red-star-belgrade','Red Star Belgrade',1),
    ('19911992','1991-1992','barcelona','Barcelona',1),
    ('19921993','1992-1993','marseille','Marseille',1),
    ('19931994','1993-1994','ac-milan','AC Milan',1),
    ('19941995','1994-1995','ajax','Ajax',1),
    ('19951996','1995-1996','juventus','Juventus',1),
    ('19961997','1996-1997','borussia-dortmund','Borussia Dortmund',1),
    ('19971998','1997-1998','real-madrid','Real Madrid',1),
    ('19981999','1998-1999','manchester-united','Manchester United',1),
    ('19992000','1999-2000','real-madrid','Real Madrid',1),
    ('20002001','2000-2001','bayern-munich','Bayern Munich',1),
    ('20012002','2001-2002','real-madrid','Real Madrid',1),
    ('20022003','2002-2003','ac-milan','AC Milan',1),
    ('20032004','2003-2004','porto','Porto',1),
    ('20042005','2004-2005','liverpool','Liverpool',1),
    ('20052006','2005-2006','barcelona','Barcelona',1),
    ('20062007','2006-2007','ac-milan','AC Milan',1),
    ('20072008','2007-2008','manchester-united','Manchester United',1),
    ('20082009','2008-2009','barcelona','Barcelona',1),
    ('20092010','2009-2010','inter-milan','Inter Milan',1),
    ('20102011','2010-2011','barcelona','Barcelona',1),
    ('20112012','2011-2012','chelsea','Chelsea',1),
    ('20122013','2012-2013','bayern-munich','Bayern Munich',1),
    ('20132014','2013-2014','real-madrid','Real Madrid',1),
    ('20142015','2014-2015','barcelona','Barcelona',1),
    ('20152016','2015-2016','real-madrid','Real Madrid',1),
    ('20162017','2016-2017','real-madrid','Real Madrid',1),
    ('20172018','2017-2018','real-madrid','Real Madrid',1),
    ('20182019','2018-2019','liverpool','Liverpool',1),
    ('20192020','2019-2020','bayern-munich','Bayern Munich',1),
    ('20202021','2020-2021','chelsea','Chelsea',1),
    ('20212022','2021-2022','real-madrid','Real Madrid',1),
    ('20222023','2022-2023','manchester-city','Manchester City',1),
    ('20232024','2023-2024','real-madrid','Real Madrid',1),
    ('20242025','2024-2025','paris-saint-germain','Paris Saint-Germain',1),
    ('20252026','2025-2026','paris-saint-germain','Paris Saint-Germain',1)
) AS source(season_id, season, legacy_team_id, team_name, ucl_title)
ON CONFLICT (season_id) DO UPDATE SET
    season = EXCLUDED.season,
    team_name = EXCLUDED.team_name,
    ucl_title = EXCLUDED.ucl_title;

UPDATE public.ucl_season_winners SET team_name = 'AFC Ajax' WHERE team_name = 'Ajax';
UPDATE public.ucl_season_winners SET team_name = 'Barcelona FC' WHERE team_name = 'Barcelona';
UPDATE public.ucl_season_winners SET team_name = 'Bayern München' WHERE team_name = 'Bayern Munich';
UPDATE public.ucl_season_winners SET team_name = 'SL Benfica' WHERE team_name = 'Benfica';
UPDATE public.ucl_season_winners SET team_name = 'Celtic FC' WHERE team_name = 'Celtic';
UPDATE public.ucl_season_winners SET team_name = 'Chelsea FC' WHERE team_name = 'Chelsea';
UPDATE public.ucl_season_winners SET team_name = 'Inter' WHERE team_name = 'Inter Milan';
UPDATE public.ucl_season_winners SET team_name = 'Liverpool FC' WHERE team_name = 'Liverpool';
UPDATE public.ucl_season_winners SET team_name = 'Olympique Marseille' WHERE team_name = 'Marseille';
UPDATE public.ucl_season_winners SET team_name = 'Porto FC' WHERE team_name = 'Porto';
UPDATE public.ucl_season_winners SET team_name = 'Crvena Zvezda' WHERE team_name = 'Red Star Belgrade';

CREATE INDEX IF NOT EXISTS idx_ucl_season_winners_team_name
    ON public.ucl_season_winners (team_name);
