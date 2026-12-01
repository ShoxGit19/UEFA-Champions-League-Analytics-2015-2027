DROP VIEW IF EXISTS public.vw_final_match_player;
DROP VIEW IF EXISTS public.vw_final_match_team;
DROP VIEW IF EXISTS public.vw_bracket_progression;
DROP VIEW IF EXISTS public.vw_ucl_season_winners;

CREATE VIEW public.vw_final_match_player AS
SELECT *
FROM public.final_match_player;

CREATE VIEW public.vw_final_match_team AS
SELECT *
FROM public.final_match_team;

CREATE VIEW public.vw_bracket_progression AS
SELECT *
FROM public.bracket_progression;

CREATE VIEW public.vw_ucl_season_winners AS
SELECT *
FROM public.ucl_season_winners;
