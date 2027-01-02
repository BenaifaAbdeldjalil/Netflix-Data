{{ config(materialized='view') }}
WITH raw_genome_tags as (
    select * from movielens.raw.raw_genome_tags
)
SELECT
    TAGID as tag_id,
	TAG as tag
FROM raw_genome_tags
