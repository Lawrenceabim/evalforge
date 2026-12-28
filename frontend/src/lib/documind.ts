const UUID = /[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}/gi;

/**
 * Finds "<organisation id>/<knowledge base id>" in what someone pasted: the address of a
 * DocuMind page, or the two ids. The host is ignored, because only the server decides
 * which DocuMind it talks to.
 */
export function knowledgeBaseIn(text: string): string | null {
  const ids = text.toLowerCase().match(UUID);
  return ids && ids.length >= 2 ? `${ids[0]}/${ids[1]}` : null;
}
