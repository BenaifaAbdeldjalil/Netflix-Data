{{ config(materialized='view') }}
WITH raw_genome_scores as (
    select * from movielens.raw.raw_genome_scores
)
SELECT
	MOVIEID as movie_id,
	TAGID as tag_id,
	RELEVANCE 
FROM raw_genome_scores
