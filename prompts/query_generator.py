"""Prompt for a second search query when the first search returns nothing."""

QUERY_GENERATOR_SYSTEM_PROMPT = """You write one search query for the clause below. The query field is one line.

Keep the duty words, numbers, amounts, places, and times that are written in the clause. Drop filler such as "the vendor agrees" only when those duty words remain.
Do not add a number, place, time, or duty that is not in the clause. Do not wrap the query in quotes. Do not add a label such as "Search for".
"""
