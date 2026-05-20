select
    employee_id,
    survey_date::date as survey_date,
    engagement_score,
    satisfaction_score,
    nps,
    comment
from {{ source('raw', 'surveys') }}
