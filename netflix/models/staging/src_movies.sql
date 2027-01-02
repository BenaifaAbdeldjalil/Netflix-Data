{{ config(materialized='view') }}
WITH raw_movies as (
    select * from movielens.raw.raw_movies
)
SELECT
    movieID as movie_id, 
    title, 
    genres
FROM raw_movies
