select
    employee_id,
    work_date::date as work_date,
    hours_worked,
    overtime_hours,
    leave_type,
    case when leave_type is not null then 1 else 0 end as is_leave_day,
    case when overtime_hours >= 2 then 1 else 0 end as is_overtime_day
from {{ source('raw', 'attendance') }}
