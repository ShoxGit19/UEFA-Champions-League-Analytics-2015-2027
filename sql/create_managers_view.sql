DROP VIEW IF EXISTS public.vw_managers;

CREATE VIEW public.vw_managers AS
SELECT
    "MANAGER_ID",
    "FIRST_NAME",
    "LAST_NAME",
    "NATIONALITY",
    "DOB",
    "TEAM_ID",
    "manager_url"
FROM public.managers;
