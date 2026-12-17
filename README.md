# Offline dictionaries / Offline-Wörterbücher / Офлайн-словари

Small SQLite dictionaries for a reading app. One file per language pair, for example `de-fr.db.gz` is German ↔ French.
`list.json` holds the word count, size and SHA-256 of every file. `packs.py` is the script that builds them.

## Source and licence

The content comes from [Wiktionary](https://www.wiktionary.org/) and its contributors:

- German: [de.wiktionary.org](https://de.wiktionary.org/)
- English: [en.wiktionary.org](https://en.wiktionary.org/)
- German → Kurdish (Kurmanji): also [ku.wiktionary.org](https://ku.wiktionary.org/)

It was extracted with [wiktextract](https://github.com/tatuylonen/wiktextract) and downloaded from [kaikki.org](https://kaikki.org/).

Changes: translations were selected, regrouped, shortened and reversed to build the opposite direction.

Licence: [Creative Commons Attribution-ShareAlike 4.0](https://creativecommons.org/licenses/by-sa/4.0/) (CC BY-SA 4.0), the same as Wiktionary.

## Format

Table `w(pair, key, word, body)` holds the entries, table `form(lang, form, lemma)` maps inflected forms to the base word.
