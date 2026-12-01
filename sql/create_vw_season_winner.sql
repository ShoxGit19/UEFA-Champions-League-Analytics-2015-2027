CREATE OR REPLACE VIEW public.vw_season_winner AS
WITH final_matches AS (
    SELECT DISTINCT ON (m."SEASON_ID")
        m."MATCH_ID",
        m."SEASON_ID",
        m."SEASON",
        m."DATE_TIME",
        m."HOME_MANAGER_ID",
        m."AWAY_MANAGER_ID",
        m."STADIUM",
        m."HOME_TEAM_SCORE",
        m."AWAY_TEAM_SCORE",
        m."ALL_GOALS",
        m."HOME_POINT",
        m."AWAY_POINT",
        m."PENALTY_GOALS_TOTAL",
        m."HOME_TEAM_PENALTY",
        m."AWAY_TEAM_PENALTY",
        m."ATTENDANCE",
        m."MATCH_DATE",
        m."RESULT_STRING",
        m."STAGE",
        m."WIN_TEAM",
        m."STAGE_ORDER",
        m."HOME_TEAM_ID",
        m."AWAY_TEAM_ID",
        m."WIN_TEAM_ID",
        CASE
            WHEN m."WIN_TEAM_ID" IS NOT NULL THEN m."WIN_TEAM_ID"
            WHEN m."HOME_TEAM_SCORE" > m."AWAY_TEAM_SCORE" THEN m."HOME_TEAM_ID"
            WHEN m."AWAY_TEAM_SCORE" > m."HOME_TEAM_SCORE" THEN m."AWAY_TEAM_ID"
            ELSE NULL
        END AS champion_team_id
    FROM public.matches AS m
    WHERE LOWER(TRIM(m."STAGE")) = 'final'
    ORDER BY m."SEASON_ID", m."MATCH_DATE" DESC NULLS LAST, m."MATCH_ID" DESC
),
ucl_cumulative AS (
    SELECT
        u."TEAM_ID",
        u."season_id" AS season_id,
        SUM(u."ucl_title") OVER (
            PARTITION BY u."TEAM_ID"
            ORDER BY u."season_id"
            ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
        ) AS ucl_titles
    FROM public.ucl_season_winners AS u
),
goal_counts AS (
    SELECT
        g."SEASON_ID",
        g."PID" AS player_id,
        COUNT(*) AS goal_count,
        ROW_NUMBER() OVER (
            PARTITION BY g."SEASON_ID"
            ORDER BY COUNT(*) DESC,
                     COALESCE(p."FULL_NAME", TRIM(p."FIRST_NAME" || ' ' || p."LAST_NAME")) ASC,
                     g."PID" ASC
        ) AS rn
    FROM public.goals AS g
    LEFT JOIN public.players AS p ON p."PLAYER_ID" = g."PID"
    GROUP BY g."SEASON_ID", g."PID", p."FULL_NAME", p."FIRST_NAME", p."LAST_NAME"
),
assist_counts AS (
    SELECT
        g."SEASON_ID",
        g."ASSIST" AS player_id,
        COUNT(*) AS assist_count,
        ROW_NUMBER() OVER (
            PARTITION BY g."SEASON_ID"
            ORDER BY COUNT(*) DESC,
                     COALESCE(p."FULL_NAME", TRIM(p."FIRST_NAME" || ' ' || p."LAST_NAME")) ASC,
                     g."ASSIST" ASC
        ) AS rn
    FROM public.goals AS g
    LEFT JOIN public.players AS p ON p."PLAYER_ID" = g."ASSIST"
    WHERE NULLIF(TRIM(g."ASSIST"), '') IS NOT NULL
    GROUP BY g."SEASON_ID", g."ASSIST", p."FULL_NAME", p."FIRST_NAME", p."LAST_NAME"
),
season_goal_totals AS (
    SELECT g."SEASON_ID", COUNT(*) AS all_goals
    FROM public.goals AS g
    GROUP BY g."SEASON_ID"
)
SELECT
    sw."SEASON_ID",
    sw."SEASON",
    COALESCE(final_team."TEAM_NAME", sw."CHAMPION_NAME") AS "CHAMPION_NAME",
    COALESCE(final_team."TEAM_URL", sw."CHAMPION_LOGO") AS "CHAMPION_LOGO",
    COALESCE(final_team."HOME_STADIUM", sw."CHAMPION_STADIUM") AS "CHAMPION_STADIUM",
    COALESCE(st."CITY", sw."CHAMPION_CITY") AS "CHAMPION_CITY",
    COALESCE(final_team."COUNTRY", sw."CHAMPION_COUNTRY") AS "CHAMPION_COUNTRY",
    COALESCE(uc."ucl_titles", sw."UCL_TITLES") AS "UCL_TITLES",
    COALESCE(fm."RESULT_STRING", sw."FINAL_RESULT") AS "FINAL_RESULT",
    sw."FINAL_PHOTO",
    COALESCE(fm."STADIUM", sw."FINAL_STADIUM") AS "FINAL_STADIUM",
    CASE
        WHEN fm."WIN_TEAM_ID" = fm."HOME_TEAM_ID" THEN fm."HOME_MANAGER_ID"
        WHEN fm."WIN_TEAM_ID" = fm."AWAY_TEAM_ID" THEN fm."AWAY_MANAGER_ID"
        WHEN fm.champion_team_id = fm."HOME_TEAM_ID" THEN fm."HOME_MANAGER_ID"
        WHEN fm.champion_team_id = fm."AWAY_TEAM_ID" THEN fm."AWAY_MANAGER_ID"
        ELSE NULL
    END AS "CHAMPION_MANAGER_ID",
    COALESCE(
        NULLIF(TRIM(manager."FIRST_NAME" || ' ' || manager."LAST_NAME"), ''),
        sw."MANAGER_NAME"
    ) AS "MANAGER_NAME",
    COALESCE(manager."manager_url", sw."MANAGER_PHOTO") AS "MANAGER_PHOTO",
    sw."BALLONDOR_ID",
    sw."BALLONDOR_NAME",
    sw."BALLONDOR_COUNT",
    sw."BALLONDOR_PHOTO",
    gc.player_id AS "SCORER_ID",
    COALESCE(scorer."FULL_NAME", TRIM(scorer."FIRST_NAME" || ' ' || scorer."LAST_NAME"), sw."SCORER_NAME") AS "SCORER_NAME",
    COALESCE(gc.goal_count, sw."SCORER_COUNT") AS "SCORER_COUNT",
    COALESCE(scorer."player_url", sw."SCORER_PHOTO") AS "SCORER_PHOTO",
    ac.player_id AS "ASSIST_ID",
    COALESCE(assist_player."FULL_NAME", TRIM(assist_player."FIRST_NAME" || ' ' || assist_player."LAST_NAME"), sw."ASSIST_NAME") AS "ASSIST_NAME",
    COALESCE(ac.assist_count, sw."ASSIST_COUNT") AS "ASSIST_COUNT",
    COALESCE(assist_player."player_url", sw."ASSIST_PHOTO") AS "ASSIST_PHOTO",
    sw."GOALKEEPER_NAME",
    sw."GOALKEEPER_SAVE_COUNT",
    sw."GOALKEEPER_PHOTO",
    COALESCE(sgt.all_goals, sw."ALL_GOALS_ALL_SEASON") AS "ALL_GOALS_ALL_SEASON",
    ROUND(
        COALESCE(sgt.all_goals, sw."ALL_GOALS_ALL_SEASON")::numeric
        / NULLIF((SELECT COUNT(*) FROM public.matches mx WHERE mx."SEASON_ID" = sw."SEASON_ID"), 0),
        2
    ) AS "GPM"
FROM public.season_winners AS sw
LEFT JOIN final_matches AS fm ON fm."SEASON_ID" = sw."SEASON_ID"
LEFT JOIN public.teams AS final_team ON final_team."TEAM_ID" = fm.champion_team_id
LEFT JOIN public.stadiums AS st ON st."NAME" = final_team."HOME_STADIUM"
LEFT JOIN public.managers AS manager ON manager."MANAGER_ID" = CASE
    WHEN fm."WIN_TEAM_ID" = fm."HOME_TEAM_ID" THEN fm."HOME_MANAGER_ID"
    WHEN fm."WIN_TEAM_ID" = fm."AWAY_TEAM_ID" THEN fm."AWAY_MANAGER_ID"
    WHEN fm.champion_team_id = fm."HOME_TEAM_ID" THEN fm."HOME_MANAGER_ID"
    WHEN fm.champion_team_id = fm."AWAY_TEAM_ID" THEN fm."AWAY_MANAGER_ID"
    ELSE NULL
END
LEFT JOIN ucl_cumulative AS uc
    ON uc."TEAM_ID" = fm.champion_team_id
   AND uc.season_id = sw."SEASON_ID"
LEFT JOIN goal_counts AS gc ON gc."SEASON_ID" = sw."SEASON_ID" AND gc.rn = 1
LEFT JOIN public.players AS scorer ON scorer."PLAYER_ID" = gc.player_id
LEFT JOIN assist_counts AS ac ON ac."SEASON_ID" = sw."SEASON_ID" AND ac.rn = 1
LEFT JOIN public.players AS assist_player ON assist_player."PLAYER_ID" = ac.player_id
LEFT JOIN season_goal_totals AS sgt ON sgt."SEASON_ID" = sw."SEASON_ID";
