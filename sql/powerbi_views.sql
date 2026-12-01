-- Stable Power BI Import-mode sources.
-- The base public tables remain the source of truth.
CREATE OR REPLACE VIEW public.vw_powerbi_matches AS
SELECT * FROM public.matches;

CREATE OR REPLACE VIEW public.vw_powerbi_goals AS
SELECT * FROM public.goals;

CREATE OR REPLACE VIEW public.vw_powerbi_players AS
SELECT * FROM public.players;

CREATE OR REPLACE VIEW public.vw_powerbi_managers AS
SELECT * FROM public.managers;
