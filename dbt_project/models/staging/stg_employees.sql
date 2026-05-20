with src as (
    select * from {{ source('raw', 'employees') }}
)
select
    employee_id,
    full_name,
    email,
    gender,
    age,
    department,
    role,
    level,
    location,
    hire_date::date as hire_date,
    manager_id,
    salary_inr,
    is_active,
    exit_date::date as exit_date,
    case when is_active then null
         else (exit_date::date - hire_date::date) end as tenure_days_at_exit,
    (coalesce(exit_date::date, current_date) - hire_date::date) as tenure_days
from src
