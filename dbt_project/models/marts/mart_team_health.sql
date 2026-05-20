{{ config(materialized='table') }}

-- "Team" = (department, manager) pair. Flags toxic / declining patterns.
with d as (
    select * from {{ ref('dim_employee') }}
),
team_stats as (
    select
        manager_id,
        manager_name,
        department,
        count(*) as team_size,
        sum(case when is_active = false then 1 else 0 end) as exits,
        avg(avg_engagement)::numeric(4,2) as avg_engagement,
        avg(avg_satisfaction)::numeric(4,2) as avg_satisfaction,
        avg(avg_nps)::numeric(4,2) as avg_nps,
        avg(avg_rating)::numeric(3,2) as avg_perf_rating
    from d
    where manager_id is not null
    group by 1, 2, 3
),
with_pct as (
    select
        *,
        case when team_size > 0
             then round(100.0 * exits / team_size, 2)
             else 0 end as attrition_pct
    from team_stats
)
select
    manager_id,
    manager_name,
    department,
    team_size,
    exits,
    attrition_pct,
    avg_engagement,
    avg_satisfaction,
    avg_nps,
    avg_perf_rating,
    case
        when team_size >= 4
             and (coalesce(avg_engagement, 5) < 5.0 or attrition_pct > 25)
            then true
        else false
    end as is_at_risk_team
from with_pct
