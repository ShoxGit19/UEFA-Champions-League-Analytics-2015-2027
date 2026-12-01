DROP VIEW IF EXISTS public.vw_goals;

CREATE VIEW public.vw_goals AS
SELECT
    "GOAL_ID",
    "MATCH_ID",
    "PID",
    "DURATION",
    "ASSIST",
    "GOAL_DESC",
    "SEASON_ID",
    "SEASON"
FROM public.goals;
