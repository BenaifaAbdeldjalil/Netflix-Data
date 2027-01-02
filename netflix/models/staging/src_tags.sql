{{ config(materialized='view') }}
WITH raw_tags as (
    select * from movielens.raw.raw_tags
)
SELECT
    USERID as user_id,
	MOVIEID as movie_id,
	TAG as tag,
	to_timestamp_ltz(timestamp) as tags_timestamp
FROM raw_tags
