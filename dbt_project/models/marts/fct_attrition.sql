{{ config(materialized='table') }}

with e as (
    select * from {{ ref('stg_employees') }}
),
exits as (
    select * from {{ ref('stg_exit_interviews') }}
),
last3m_attendance as (
    select
        employee_id,
        avg(overtime_hours) as last3m_avg_ot
    from {{ ref('stg_attendance') }}
    where work_date >= current_date - interval '90 days'
    group by employee_id
)
select
    e.employee_id,
    e.full_name,
    e.department,
    e.role,
    e.level,
    e.location,
    e.hire_date,
    e.exit_date,
    e.is_active,
    e.tenure_days,
    case when e.is_active then 0 else 1 end as has_exited,
    x.primary_reason as exit_reason,
    x.would_recommend,
    x.comment as exit_comment,
    coalesce(a.last3m_avg_ot, 0)::numeric(5,2) as last3m_avg_ot
from e
left join exits x on e.employee_id = x.employee_id
left join last3m_attendance a on e.employee_id = a.employee_id
