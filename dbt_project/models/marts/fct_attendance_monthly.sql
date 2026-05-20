{{ config(materialized='table') }}

with a as (
    select * from {{ ref('stg_attendance') }}
)
select
    employee_id,
    date_trunc('month', work_date)::date as month,
    count(*) as work_days,
    sum(hours_worked) as total_hours,
    sum(overtime_hours) as overtime_hours,
    avg(hours_worked)::numeric(4,2) as avg_hours_per_day,
    avg(overtime_hours)::numeric(4,2) as avg_overtime_per_day,
    sum(is_leave_day) as leave_days,
    sum(is_overtime_day) as overtime_days
from a
group by 1, 2
