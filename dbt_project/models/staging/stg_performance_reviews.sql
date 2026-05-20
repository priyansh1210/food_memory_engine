select
    employee_id,
    review_date::date as review_date,
    rating,
    reviewer_id,
    promotion_recommended,
    comments
from {{ source('raw', 'performance_reviews') }}
