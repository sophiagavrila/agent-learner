# https://en.wikipedia.org/wiki/Test-driven_development

> Source: https://en.wikipedia.org/wiki/Test-driven_development (web)
> Distilled on: 2026-03-30

## Summary
Test-driven development is a disciplined cycle of writing a failing test, writing minimal code to pass it, then refactoring — repeated in small increments. The methodology forces design-through-testing, ensures comprehensive coverage, and produces modular, loosely-coupled code by making testability a first-class architectural constraint.

## Principles
1. Always write the test before writing the production code — this forces you to think about requirements and interface design before implementation
2. Write the simplest code that passes the new test — inelegant code and hard coding are acceptable at this stage because refactoring comes next
3. Run all tests after every change, not just the new one — this catches unexpected regressions from the latest modification
4. When a test fails unexpectedly, prefer reverting to the last green state over extensive debugging
5. Never write more production code than is necessary to pass a failing test case — no speculative features
6. Always verify that a new test fails before writing the implementation — a test that passes immediately proves nothing
7. Treat test code with the same rigor as production code: it must be readable, maintainable, and correct for both positive and negative cases
8. When code depends on external systems (databases, networks, APIs), use test doubles to keep unit tests fast and isolated, then supplement with separate integration tests
9. Fix failing tests individually rather than deleting, disabling, or rashly altering them — each disabled test is an undetectable hole in coverage
10. Keep units small (a class or a small module) to reduce debugging effort when tests fail
11. Always start a unit test from a known, pre-configured state — never depend on state left behind by a previously executed test
12. When adding an else branch or new code path, first write a failing test that motivates that branch
13. Refactor only when all tests are green — never refactor and add behavior at the same time
14. Maximize testing at the unit level while minimizing slower integration tests to keep the feedback loop fast

## Patterns
1. Red/Green/Refactor cycle: write a failing test (red), write minimal code to pass (green), then refactor while keeping all tests green — repeat
2. List-first planning: before coding, enumerate all expected behavioral variants (basic case, edge cases, error conditions) as a test list, then implement one test at a time
3. Setup/Execution/Validation/Cleanup test structure: configure the unit under test, trigger the target behavior, assert results, restore to pre-test state
4. Fake it till you make it: start with hard-coded return values to pass the test, then incrementally replace with real logic in the refactoring step
5. Scenario modeling for complex systems: construct sequence diagrams for system-level execution scenarios, then derive TDD tests from the interactions each component must support
6. Acceptance test-driven development (ATDD) wrapping TDD: define customer-facing acceptance tests first, then use those to drive the inner unit-test TDD cycle

## Anti-Patterns
1. Testing implementation details instead of behavior — leads to brittle tests that break on every refactor without catching real bugs
2. Building all-knowing test oracles that inspect more than necessary — they become expensive and fragile over time, creating a pervasive time sink
3. Creating dependencies between test cases where execution order matters — causes cascading false negatives and makes the suite brittle and unmaintainable
4. Testing precise execution timing or performance in unit tests — produces false negatives on non-real-time systems and flaky CI
5. Writing tests so small they only test the external library rather than your code — wastes effort unless you suspect the library is buggy
6. Allowing a high number of passing tests to create false security — skipping integration testing, compliance testing, or manual exploratory testing because unit tests pass
7. Neglecting overall system design by focusing too narrowly on passing individual tests — TDD guides local design but you still need architectural thinking
8. Hard-coding error strings and expected values in tests rather than reusing constants — makes tests fragile and expensive to maintain

## Key Quotes
- TDD encourages simple designs and inspires confidence. — Kent Beck
- You take the input tape, manually type in the output tape you expect, then program until the actual output tape matches the expected output. — Kent Beck
- Inelegant code and hard coding is acceptable. The code will be honed in Step 6. No code should be added beyond the tested functionality.
- Comparing TDD to the non-test-driven development approach, you're replacing all the mental checking and debugger stepping with code that verifies that your program does exactly what you intended it to do.
- Test-driven development offers more than just simple validation of correctness, but can also drive the design of a program.
- If a poor architecture, a poor design, or a poor testing strategy leads to a late change that makes dozens of existing tests fail, then it is important that they are individually fixed.

## Tools & Technologies
xUnit, SUnit, JBehave, Cucumber, Mspec, Specflow, pytest, version control system

## When to Apply
writing new features from scratch (greenfield development), improving and debugging legacy code, code refactoring while maintaining correctness, API and interface design — TDD forces you to design the interface before the implementation, complex system architecture — TDD requires modular design with high cohesion and low coupling, continuous integration pipelines — TDD produces automated test suites that integrate naturally, code review — TDD-produced tests document expected behavior and edge cases, onboarding to unfamiliar codebases — existing TDD tests serve as executable specifications
