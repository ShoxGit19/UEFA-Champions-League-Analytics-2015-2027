DROP VIEW IF EXISTS public.vw_players;

CREATE VIEW public.vw_players AS
SELECT
    "PLAYER_ID",
    "FIRST_NAME",
    "LAST_NAME",
    "FULL_NAME",
    "DOB",
    "NATIONALITY",
    "HEIGHT",
    "WEIGHT",
    "POSITION",
    "FOOT",
    "TEAM",
    "player_url"
FROM public.players;
