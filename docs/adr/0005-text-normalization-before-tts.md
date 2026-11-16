# 0005. Normalize text before TTS, with explicit reading rules

- Status: accepted
- Date: 2026-11-16

## Context

Candidate TTS engines read numbers, Roman numerals and abbreviations
inconsistently, especially in Italian. A misread chapter number or "sig." is
very audible, and engine behaviour may change when we switch engines.

## Decision

Normalize text in `read_core.normalize`, before chunking and synthesis, with
pure per-language rules and golden-file tests. Number words come from
`num2words`. Reading conventions:

- Roman numerals are expanded only in chapter headings (in running text "I" is
  usually a pronoun). Italian reads them as ordinals agreeing with the noun
  ("Capitolo dodicesimo", "Parte prima"); English as cardinals ("Chapter twelve").
- English four-digit numbers between 1100 and 2099 are read as years.
- Italian decimals are read as a number after "virgola", English digit by digit
  after "point".

## Consequences

- The audio is engine-independent for these cases, and every rule change shows
  up as a reviewable golden-file diff.
- Rules are heuristics ("No. 3", "1500 men" read as a year); the pronunciation
  dictionary will handle words, not these rules.
