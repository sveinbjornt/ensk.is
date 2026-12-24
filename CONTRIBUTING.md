# Contributing to ensk.is

Thank you for your interest in contributing to the [ensk.is](https://ensk.is) English-Icelandic dictionary project. We welcome corrections, new words, and improvements to the codebase.

## How to Contribute

1. **Report Issues:** Use the GitHub issue tracker to report errors, missing words, or bugs.
2. **Pull Requests:** Submit pull requests for code changes or dictionary additions.

## Which file to edit

The plain text files under [`data/dict/`](data/dict/) are the **source of truth**. Everything
else — the SQLite database, JSON, CSV and PDF exports — is generated from them by
`gen/gen.py`. Never edit a generated artifact; your change will be overwritten.

There are two kinds of dictionary file, and which one you edit depends on what you are doing:

| What you are doing | Where it goes |
| --- | --- |
| Adding a word that is not in the dictionary | Append to [`data/dict/_add.txt`](data/dict/_add.txt) |
| Correcting an entry that already exists in `a.txt`–`z.txt` | Edit it in place, in that letter file |
| Correcting an entry in `_add.txt` | Edit it in place |

The letter files `a.txt`–`z.txt` hold the original 1932 Zoëga dictionary; `_add.txt` holds
everything added since. Keeping that split intact is what lets us tell the two apart.

Entry ordering within a file is not enforced, so append new entries at the end of `_add.txt`.

## Entry format

One entry per line:

```
WORD CATEGORY. skilgreining á íslensku
```

For example:

```
bank run n. bankaáhlaup
```

### Category tags

Every entry needs at least one category tag. The full list lives in
[`data/catwords.txt`](data/catwords.txt):

| Tag | Icelandic | English |
| --- | --- | --- |
| `n.` | nafnorð | noun |
| `nft.` | nafnorð (í fleirtölu) | plural noun |
| `l.` | lýsingarorð | adjective |
| `s.` | sagnorð | verb |
| `ao.` | atviksorð | adverb |
| `fs.` | forsetning | preposition |
| `st.` | samtenging | conjunction |
| `fn.` | fornafn | pronoun |
| `gr.` | greinir | article |
| `uh.` | upphrópun | interjection |
| `fsk.` | forskeyti | prefix |
| `vsk.` | viðskeyti | suffix |
| `stytt.` | stytting | abbreviation |
| `sks.` | skammstöfun | acronym |

The category must match the part of speech of the Icelandic gloss. An adjective entry takes
an adjectival gloss, a verb entry a verbal one. This is the single most common mistake.

A word that belongs to more than one category gets one tag per sense group:

```
bankroll s. fjármagna; n. seðlabúnt
```

### Senses and synonyms

Separate **distinct senses** with a semicolon, and **synonyms within a sense** with a comma:

```
endpoint n. endapunktur; endastöð
whiner n. vælukjói, kvartari, kveinari
```

### Usage examples

Bracketed text gives a usage example or clarification. Inside brackets, `~` stands in for
the headword:

```
lull s. svæfa (með því að raula) ([~ a child to sleep]); lægja, lægjast ([the wind ~s])
```

Write `[~ a child to sleep]`, not `[lull a child to sleep]`.

### Cross-references

`%[word]%` links to another headword. Use `sjá %[word]%` for an entry that is purely a
pointer — typically a spelling variant:

```
colorless l. sjá %[colourless]%
```

The target must exist, or `gen/verify.py` will fail. A cross-reference must point at a
*different* entry; pointing at itself creates a dead link that verification cannot detect.

### Register and usage labels

Mark anything that is not neutral standard English, in parentheses at the end of the sense:

| Label | Use for |
| --- | --- |
| `(óforml.)` | informal |
| `(forn.)` | archaic |
| `(úrelt)` | obsolete |
| `(niðrandi)` | derogatory |

These combine, and can be qualified: `(óforml. breskt slangur)`, `(mjög niðrandi)`,
`(BNA)` for American usage. Slurs and offensive terms are included in the dictionary, but
they must always be labelled.

### Conventions

A few house conventions that are not obvious from the format alone:

- **Placeholders are abbreviated.** Use `e-ð` (eitthvað), `e-n` (einhvern), `e-m` (einhverjum)
  and `e-s` (einhvers) rather than writing them out:
  `outsmart s. leika á (e-n), skáka`
- **Adjective glosses take the masculine singular** — `óljós, dularfullur`, not the neuter
  `óljóst, dularfullt`.
- **Genus and taxon names are capitalised**, as in English: `Morchella`, not `morchella`.
- **Prefer a cross-reference to a duplicate.** If a new entry would carry the same gloss as
  an existing one, consider `sjá %[...]%` instead. `tools/find_duplicate_definitions.py`
  lists entries that already share a definition.

## Before you submit

Run the verifier. It checks syntax, bracket and cross-reference integrity, category tags
and more:

```bash
python gen/verify.py
```

It must exit cleanly — CI runs it on every pull request, and a warning fails the build.

If you changed code rather than data, also run the linters and tests:

```bash
ruff check *.py routes/*.py gen/*.py tests/*.py
pyright *.py routes/*.py gen/*.py tests/*.py
python -m pytest
```

See the [README](README.md) for how to set up a development environment and build the
dictionary data files.

## Legal & Copyright Policy

**Important:** Please read this carefully before contributing.

By submitting a contribution (including but not limited to dictionary entries, code, documentation, or other content) to this project, you agree to the following terms:

1. **Relinquishment of copyright:** You certify that you are the author of the contribution or have the necessary rights to submit it. You hereby dedicate your contribution to the **public domain**.
2. **Waiver of rights:** To the fullest extent permitted by law, you waive all copyright and related or neighboring rights to your contribution. You understand that your contribution may be used, modified, distributed, or sold by anyone for any purpose, commercial or non-commercial, without attribution or restriction.

If you do not agree to these terms, please do not submit contributions to this repository.
