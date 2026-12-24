import { deflate, inflate } from 'pako';

export const LONGEST = 1000;

/** Text to a short string that is safe in a URL. */
export function pack(text: string) {
  const bytes = deflate(new TextEncoder().encode(text), { level: 9 });
  return btoa(String.fromCharCode(...bytes)).replaceAll('+', '-').replaceAll('/', '_').replace(/=+$/, '');
}

/** The text of a link, or null when the link is cut short or changed. Zlib's checksum catches both. */
export function unpack(packed: string) {
  if (packed.length > LONGEST * 5) return null;
  try {
    const bytes = Uint8Array.from(atob(packed.replaceAll('-', '+').replaceAll('_', '/')), (c) => c.charCodeAt(0));
    const text = new TextDecoder('utf-8', { fatal: true }).decode(inflate(bytes));
    return text.trim() && text.length <= LONGEST ? text : null;
  } catch {
    return null;
  }
}
