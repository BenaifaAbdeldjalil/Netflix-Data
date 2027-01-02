{{ config(materialized='view') }}
WITH raw_ratings as (
    select * from movielens.raw.raw_ratings
)
SELECT
    userId as user_id,
    movieId as movie_id,
    rating,
    to_timestamp_LTZ(timestamp) as rating_timestamp
FROM raw_ratings
