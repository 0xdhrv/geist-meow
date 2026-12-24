import phrasebook from '../../font/phrasebook.toml?raw';

/** The font's own table of sounds: "me(o)w" = "tm" means words starting with t or m. */
export const sounds = [...phrasebook.split('[pounce]')[0]!.matchAll(/^"(\w+)\((\w+)\)(\w)" = "(\w+)"/gm)].map(
  ([, start, loop, end, keys]) => ({ id: `${start}(${loop})${end}`, text: `${start}${loop}${end}`, keys: [...keys!] }),
);
