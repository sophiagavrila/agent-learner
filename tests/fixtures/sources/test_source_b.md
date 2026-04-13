# Test Source B: EntityZ and ConceptY Revisited

This is a deterministic test fixture used by the wiki cross-reference test
suite. Content is synthetic and short. The assertions in the test suite
are driven by the mocked `_extract` function rather than the text here.

## Overview

Source B introduces EntityZ and re-references ConceptY, the concept that
was first introduced by source A. This is what makes the
cross-reference scenario meaningful: ConceptY should end up with both
`[[test-source-a]]` and `[[test-source-b]]` backlinks after both ingests
complete, which is what the AC-2 bidirectional test checks.

## Details

- EntityZ is a second fictional entity, distinct from EntityX.
- ConceptY is intentionally shared with source A so its page is appended,
  not created, on the second ingest.
- Claim B1 is a placeholder claim string surfaced by the fake extractor.

## Usage

Tests copy this file into a staging location and then call
`ingest_source(...)`. After both sources have been ingested, the concept
page for ConceptY must list both source IDs and carry both backlinks.
