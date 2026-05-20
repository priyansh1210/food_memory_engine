{{ config(materialized='table') }}

with s as (
    select * from {{ ref('stg_surveys') }}
),
e as (
    select employee_id, department, level, is_active from {{ ref('stg_employees') }}
)
select
    e.department,
    date_trunc('month', s.survey_date)::date as month,
    count(*) as n_responses,
    avg(s.engagement_score)::numeric(4,2) as avg_engagement,
    avg(s.satisfaction_score)::numeric(4,2) as avg_satisfaction,
    avg(s.nps)::numeric(4,2) as avg_nps,
    sum(case when s.engagement_score <= 4 then 1 else 0 end) as detractors,
    sum(case when s.engagement_score >= 8 then 1 else 0 end) as promoters
from s
join e on s.employee_id = e.employee_id
group by 1, 2
