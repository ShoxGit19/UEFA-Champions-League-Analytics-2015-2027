DROP VIEW IF EXISTS public.vw_stadiums;

CREATE VIEW public.vw_stadiums AS
SELECT
    "NAME",
    "CITY",
    "COUNTRY",
    "CAPACITY"
FROM public.stadiums;
