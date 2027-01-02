{{ config(materialized='view') }}
WITH raw_links as (
    select * from movielens.raw.raw_links
)
SELECT
	MOVIEID as movie_id,
	IMDBID ,
	TMDBID 
FROM raw_links
