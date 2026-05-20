{{ config(materialized='table') }}

with p as (
    select * from {{ ref('stg_hiring_pipeline') }}
),
agg as (
    select
        department,
        role,
        count(*) as total_applied,
        sum(case when stage in ('Screen','Interview','Offer','Hired') then 1 else 0 end) as reached_screen,
        sum(case when stage in ('Interview','Offer','Hired') then 1 else 0 end) as reached_interview,
        sum(case when stage in ('Offer','Hired') then 1 else 0 end) as offers_extended,
        sum(case when stage = 'Hired' then 1 else 0 end) as hires,
        avg(days_to_decision)::numeric(5,1) as avg_days_to_decision
    from p
    group by 1, 2
)
select
    department,
    role,
    total_applied,
    reached_screen,
    reached_interview,
    offers_extended,
    hires,
    avg_days_to_decision,
    case when total_applied > 0
         then round(100.0 * hires / total_applied, 2)
         else 0 end as hire_rate_pct,
    case when offers_extended > 0
         then round(100.0 * hires / offers_extended, 2)
         else 0 end as offer_acceptance_pct
from agg
