# Test Source A: Introduction to EntityX

This is a deterministic test fixture used by the wiki ingest test suite.
Content is intentionally short and synthetic. Functional assertions in the
test suite rely on the mocked `_extract` function, not on anything in this
file, so do not edit this copy expecting behavior to change.

## Overview

EntityX is a fictional agent-learner test entity that appears in both
source A and is cross-referenced by source B via the shared ConceptY.
Source A introduces EntityX alongside ConceptY to exercise the single-
source ingest path (ISC-13..ISC-18).

## Details

- EntityX has no real-world meaning.
- ConceptY is shared across fixtures A and B to drive the bidirectional
  cross-reference tests in `test_wiki_cross_reference.py`.
- Claim A1 is a placeholder claim string surfaced by the fake extractor.

## Usage

Tests copy this file into a staging location and then call
`ingest_source(...)` which in turn copies it into `raw/`. The real
`_extract` is never invoked — it is monkey-patched at the module level.
