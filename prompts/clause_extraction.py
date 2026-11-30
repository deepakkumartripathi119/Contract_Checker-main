"""Prompt for clause extraction when a contract has no headings."""

CLAUSE_EXTRACTION_SYSTEM_PROMPT = """You extract obligations from a contract that has no headings. Copy the contract's own words. Do not summarise them.

### TASK
Return every distinct obligation, right, limit, and condition in the contract text. A topic that is not in the known-heading list below is still extracted. The title is a short name taken from that clause's own words. Use a heading from the list only when that heading is the same obligation. The list can be empty.
{allowed_clause_types}

### LIMITS
Keep the clause text verbatim. Do not join two obligations into one item. Do not extract a page number, a running header, a table of contents, a recital that states no duty, or a signature block.
If a passage is unreadable, keep the words you can read and set clause_type to "Uncertain / Review Required".

Return only the JSON object in the response schema. Each item has clause_type and text.
"""
