# ASD-STE100 Simplified Technical English — rights and source record

## Source identity

- Work: ASD-STE100 Simplified Technical English, Standard for Technical Documentation
- Edition: Issue 9
- Release date: January 2025
- Rights holder: Aerospace, Security and Defence Industries Association of Europe (ASD)
- Registered mark: ASD-STE100
- Official source: https://www.asd-ste100.org/assets/files/ASD-STE100_ISSUE9.pdf
- Official copy request: https://www.asd-ste100.org/STE_downloads.html

“Issue 9” identifies the ninth edition of the standard. It is an edition/version label.

## Rights statement

The Issue 9 copyright notice states that the document is ASD property and that possession or receipt does not express a license or imply usage rights. It reserves reproduction or publication, in whole or in part, absent written authority from an ASD officer.

The same notice grants irrevocable free use, reproduction, and publication rights to the following categories:

1. ASD national-association members and their member companies.
2. Aerospace Industries Association of America (AIA) and Aerospace Industries Association of Canada (AIAC) members.
3. Other International Coordinating Council of Aerospace Industries Associations (ICCAIA) members.
4. Customers of companies in categories 1–3.
5. Ministries of Defense of ASD, AIA, and AIAC member countries.
6. Airlines for America (A4A).
7. Airworthiness authorities.
8. Universities and research institutes for educational purposes.

The official site offers a free official-copy request. A free copy request and receipt are separate from the rights categories above.

## Repository integration policy

- Keep the standard's full dictionary, examples, page extracts, and normalized lexical rows in the authorized user's Termux-local data store.
- Keep the public repository limited to source metadata, schema, importer, tests, and this rights record.
- Keep the Linguist Panel projection count-only; publish zero lexical rows and no dictionary examples.
- Require the local importer to record one of the listed special-usage-rights categories or a written ASD authority reference.
- Require a reference identifier for written ASD authority.
- Keep source page labels and PDF page numbers with every local lexical record.
- Preserve approved/unapproved status, part of speech, approved meaning, alternatives, and examples as distinct fields.
- Treat every imported term as a lexical record. Linguist review governs concept mappings and Siglary class assignment.

## Local execution

The Termux importer writes to:

~/.local/share/termux-monorepo/linguist/asd-ste100-issue9.json

Install the PDF parser in the Termux Python environment:

    python3 -m pip install -r scripts/linguist/requirements-asd-ste100.txt

Fetch the official PDF and import through the existing Matrice CLI:

    python3 scripts/linguist/matrice_search.py import-asd-ste100 \
      --fetch-official \
      --rights-basis <applicable-rights-category>

The importer downloads only from the official Issue 9 PDF URL and stores the PDF
in Termux-local application data. A local official copy can also be supplied
through --pdf "$HOME/storage/shared/ASD-STE100_ISSUE9.pdf".
    python3 scripts/linguist/matrice_search.py validate
    python3 scripts/linguist/matrice_search.py vocabulary-stats

To rebuild the SQLite Matrice from the normalized local corpus after a schema update:

    python3 scripts/linguist/matrice_search.py matrix-rebuild

Select the rights basis that applies to the organization or use case. For written authority, add --authority-reference with the approval identifier. The importer checks the extracted unique-word counts against the Issue 9 dictionary introduction (875 approved; 1,274 unapproved) before it accepts a production import. --allow-count-mismatch produces a diagnostic local corpus for parser refinement.

The queue task kind linguist-matrice-asd-ste100 invokes the same wrapper with either the official-source fetch flag or a validated local PDF path and the rights basis.

## Primary references

- ASD-STE100 Issue 9 copyright and special-usage-rights notice, PDF front matter, page 2.
- ASD-STE100 Issue 9 dictionary introduction, Part 2, page 2-0-3.
- ASD-STE100 official downloads page and official copy request.

This record describes source terms and repository handling. It does not grant rights or establish that a particular user or organization qualifies for a listed category.
