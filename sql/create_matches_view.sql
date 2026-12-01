DROP VIEW IF EXISTS public.vw_matches;

CREATE VIEW public.vw_matches AS
SELECT
    m."MATCH_ID",
    m."SEASON_ID",
    m."SEASON",
    m."MATCH_DATE",
    m."DATE_TIME",

    m."HOME_TEAM_ID",
    m."AWAY_TEAM_ID",

    m."HOME_MANAGER_ID",
    m."AWAY_MANAGER_ID",

    m."STADIUM",

    m."STAGE",
    m."STAGE_ORDER",
    m."HOME_TEAM_SCORE",
    m."AWAY_TEAM_SCORE",
    m."HOME_TEAM_PENALTY",
    m."AWAY_TEAM_PENALTY",

    COALESCE(m."HOME_TEAM_SCORE", 0)
        + COALESCE(m."AWAY_TEAM_SCORE", 0) AS "ALL_GOALS",

    COALESCE(m."PENALTY_GOALS_TOTAL", 0) AS "PENALTY_GOALS_TOTAL",

    CASE
        WHEN COALESCE(m."HOME_TEAM_SCORE", 0) + COALESCE(m."HOME_TEAM_PENALTY", 0)
           > COALESCE(m."AWAY_TEAM_SCORE", 0) + COALESCE(m."AWAY_TEAM_PENALTY", 0) THEN 3
        WHEN COALESCE(m."HOME_TEAM_SCORE", 0) + COALESCE(m."HOME_TEAM_PENALTY", 0)
           = COALESCE(m."AWAY_TEAM_SCORE", 0) + COALESCE(m."AWAY_TEAM_PENALTY", 0)
             AND m."WIN_TEAM_ID" IS NULL THEN 1
        ELSE 0
    END AS "HOME_POINT",

    CASE
        WHEN COALESCE(m."AWAY_TEAM_SCORE", 0) + COALESCE(m."AWAY_TEAM_PENALTY", 0)
           > COALESCE(m."HOME_TEAM_SCORE", 0) + COALESCE(m."HOME_TEAM_PENALTY", 0) THEN 3
        WHEN COALESCE(m."HOME_TEAM_SCORE", 0) + COALESCE(m."HOME_TEAM_PENALTY", 0)
           = COALESCE(m."AWAY_TEAM_SCORE", 0) + COALESCE(m."AWAY_TEAM_PENALTY", 0)
             AND m."WIN_TEAM_ID" IS NULL THEN 1
        ELSE 0
    END AS "AWAY_POINT",

    CONCAT(
        home_team."TEAM_NAME", ' ',
        COALESCE(m."HOME_TEAM_SCORE", 0), ' : ',
        COALESCE(m."AWAY_TEAM_SCORE", 0), ' ',
        away_team."TEAM_NAME"
    ) AS "RESULT_STRING",

    CASE
        WHEN m."WIN_TEAM_ID" = m."HOME_TEAM_ID" THEN home_team."TEAM_NAME"
        WHEN m."WIN_TEAM_ID" = m."AWAY_TEAM_ID" THEN away_team."TEAM_NAME"
        WHEN m."HOME_TEAM_SCORE" > m."AWAY_TEAM_SCORE" THEN home_team."TEAM_NAME"
        WHEN m."AWAY_TEAM_SCORE" > m."HOME_TEAM_SCORE" THEN away_team."TEAM_NAME"
        ELSE 'Draw'
    END AS "WIN_TEAM_NAME",

    m."ATTENDANCE"
FROM public.matches AS m
LEFT JOIN public.teams AS home_team
    ON home_team."TEAM_ID" = m."HOME_TEAM_ID"
LEFT JOIN public.teams AS away_team
    ON away_team."TEAM_ID" = m."AWAY_TEAM_ID"
