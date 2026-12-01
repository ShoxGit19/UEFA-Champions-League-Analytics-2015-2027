DROP VIEW IF EXISTS public.vw_dim_seasons;

CREATE VIEW public.vw_dim_seasons AS
SELECT
    "SEASON_ID",
    "SEASON"
FROM public.dim_seasons;
