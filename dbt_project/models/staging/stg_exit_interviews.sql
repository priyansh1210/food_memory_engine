select
    employee_id,
    exit_date::date as exit_date,
    primary_reason,
    would_recommend,
    comment
from {{ source('raw', 'exit_interviews') }}
