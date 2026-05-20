{{ config(materialized='table') }}

with e as (
    select * from {{ ref('stg_employees') }}
),
mgr as (
    select employee_id as manager_id, full_name as manager_name from e
),
latest_review as (
    select
        employee_id,
        max(review_date) as latest_review_date,
        max(rating) filter (where review_date = max_rd) as latest_rating
    from (
        select employee_id, review_date, rating,
               max(review_date) over (partition by employee_id) as max_rd
        from {{ ref('stg_performance_reviews') }}
    ) z
    group by employee_id
),
avg_rating as (
    select employee_id, avg(rating)::numeric(3,2) as avg_rating, count(*) as n_reviews
    from {{ ref('stg_performance_reviews') }}
    group by employee_id
),
latest_survey as (
    select
        employee_id,
        avg(engagement_score)::numeric(4,2) as avg_engagement,
        avg(satisfaction_score)::numeric(4,2) as avg_satisfaction,
        avg(nps)::numeric(4,2) as avg_nps,
        max(survey_date) as latest_survey_date
    from {{ ref('stg_surveys') }}
    group by employee_id
)
select
    e.employee_id,
    e.full_name,
    e.email,
    e.gender,
    e.age,
    e.department,
    e.role,
    e.level,
    e.location,
    e.hire_date,
    e.tenure_days,
    round(e.tenure_days / 365.0, 2) as tenure_years,
    e.manager_id,
    mgr.manager_name,
    e.salary_inr,
    e.is_active,
    e.exit_date,
    coalesce(ar.avg_rating, 3.0) as avg_rating,
    coalesce(ar.n_reviews, 0) as n_reviews,
    lr.latest_rating,
    ls.avg_engagement,
    ls.avg_satisfaction,
    ls.avg_nps
from e
left join mgr on e.manager_id = mgr.manager_id
left join latest_review lr on e.employee_id = lr.employee_id
left join avg_rating ar on e.employee_id = ar.employee_id
left join latest_survey ls on e.employee_id = ls.employee_id
