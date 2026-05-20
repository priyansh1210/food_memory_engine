select
    candidate_id,
    candidate_name,
    department,
    role,
    source,
    application_date::date as application_date,
    stage,
    decision,
    decision_date::date as decision_date,
    case when decision_date is not null then (decision_date::date - application_date::date) end as days_to_decision
from {{ source('raw', 'hiring_pipeline') }}
