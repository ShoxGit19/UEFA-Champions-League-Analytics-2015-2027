DROP VIEW IF EXISTS public.vw_teams;

CREATE VIEW public.vw_teams AS
SELECT
    "TEAM_ID",
    "TEAM_NAME",
    "COUNTRY",
    "HOME_STADIUM",
    "TEAM_URL"
FROM public.teams;
