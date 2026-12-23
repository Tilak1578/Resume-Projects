def assemble_context(chunks):
    """Format a list of retrieved chunk dicts into a numbered context block
    the LLM can read and cite from."""
    blocks = []
    for i, c in enumerate(chunks, start=1):
        pages = f"p.{c['page_start']}" if c['page_start'] == c['page_end'] else f"pp.{c['page_start']}-{c['page_end']}"
        section = f"Section {c['section_number']}" if c.get('section_number') else "Preamble"
        header = f"[Source {i}] Document: {c['document_id']} | {section} ({c.get('section_title', '')}) | {pages}"
        blocks.append(f"{header}\n{c['text']}")
    return "\n\n---\n\n".join(blocks)


if __name__ == "__main__":
    from day14_rerank import search_with_rerank

    query = "What are the NAV computation norms for mutual funds?"
    chunks = search_with_rerank(query, candidate_k=20, final_k=5)
    context = assemble_context(chunks)

    print(context[:1500])
    print(f"\n... (total context length: {len(context)} characters)")