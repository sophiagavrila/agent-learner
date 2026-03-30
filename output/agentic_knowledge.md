# Agentic Engineering in Action with Mitchell Hashimoto

> Source: https://www.youtube.com/watch?v=XyQ4ZTS5dGw (youtube)
> Distilled on: 2026-03-30

## Summary
Mitchell Hashimoto shares his workflow for using AI coding agents (primarily Claude Code) on the Ghostty terminal emulator. The core thesis is that developers should act as architects who give well-scoped, implementation-guided prompts to AI agents — treating them like junior engineers who need guardrails — rather than issuing vague high-level requests. Code quality, maintainability, and human oversight remain the developer's responsibility.

## Principles
1. Always provide the architectural shape of the solution in your prompt — specify data flow, state location, and code structure — rather than just describing the desired end behavior
2. When prompting an agent for a bug fix, describe the implementation approach (collect states, sort by index, restore one at a time) not just the bug symptom
3. Run the generated code first to verify it works before reviewing code quality — verify behavior, then inspect implementation
4. After the agent produces working code, do a separate pass focused solely on code quality: extract functions, clean up conditionals, remove over-commenting
5. Always diff the output before running it to ensure nothing dangerous was introduced (e.g., unexpected subprocess calls or file deletions)
6. When the agent produces a function that's too long (e.g., 30 lines ballooning to 200), explicitly ask it to extract logic into dedicated private methods with specific names
7. Create manual git snapshots mid-session so you can revert the agent's work to a known-good state instead of asking it to undo
8. After completing any piece of work, always prompt the agent to review the last commit for suggestions — it catches typos, mismatched comments, and forgotten code updates
9. Only assign mid-to-junior level problems to AI agents — senior-level problems involving custom data structures, performance-critical code, or novel architecture should remain human-driven
10. When the agent can't write code in your target language well, have it write the solution in a language it's strong at (Python, C, Rust) and manually port it yourself
11. Disable the agent's self-testing capabilities when it cannot reliably build or run the project — don't let it waste cycles on tests it can't verify
12. Keep related context close together in your codebase — same file when possible — because agent tooling grabs nearest lines for context
13. Use descriptive file names that help the agent navigate your codebase since its first action is often traversing directory trees and reading file names
14. When doing refactors, keep the old implementation alongside the new one until the refactor is complete — this gives the agent a working reference to follow and lets you ask it to diff for missing functionality

## Patterns
1. Architect-then-delegate workflow: Think through the solution architecture yourself, write a paragraph describing the implementation shape, then send the agent off to implement it — like giving a well-scoped task to a junior engineer with bowling-bumper guardrails
2. Parallel competition pattern: Maintain multiple checkouts of the same project (ghost1, ghost2, ghost3), run different models or agents on the same task with the same prompt, and pick the best result
3. Concurrent QA pattern: While the agent processes cleanup prompts, manually run and stress-test the application to find edge cases — the agent handles routine code improvements while you do exploratory testing in parallel
4. Iterative refinement loop: First prompt produces working but messy code → ask for specific extractions → ask for conditional cleanup → ask for open-ended improvements → manually tweak remaining issues → ask agent to review final commit
5. Hail Mary triage pattern: For issue triage, give the agent an issue number and ask 'why does this issue exist, do you see a solution?' across multiple issues simultaneously — not expecting the answer, just using it to narrow down which file the bug is probably in
6. Graduated specificity pattern: Be very specific when you know exactly what you want ('extract into a private method called X'), be vague when you know the agent can figure it out ('these conditionals are messy, clean them up'), and learn which is which through experience with the tool
7. Dual-implementation refactor pattern: Copy the old implementation, keep both working, modify only the new one, ask the agent to compare old vs new folder to find missing functionality, then delete the old one as the final step
8. Comment-as-invariant pattern: Write comments describing every code block's intent so that during reviews, a mismatch between comment and code signals a bug on one side — LLMs amplify this by catching cross-file comment-code mismatches

## Anti-Patterns
1. Vibe coding without review: Going from feature to feature just describing desired behavior without reviewing generated code leads to 'driving into mud' — each iteration gets slower as changes break previous work and the codebase becomes unmaintainable
2. Vague open-ended prompts for implementation: Saying 'this feature doesn't work, please fix it' produces hammer-meets-nail solutions that aren't maintainable long-term — always provide implementation guidance
3. Letting the agent run too long unsupervised: The more vague the prompt and the longer you let AI spend on something, the more of a mess it makes — it often reaches the goal but in a way that's impossible to iterate on
4. Dismissing AI tools after shallow attempts: Trying one zero-shot prompt with no project context, no agent setup, and no experience, then concluding 'AI doesn't work' — every tool has a learning curve where you're slower before you're faster
5. Using agents for performance-critical data structure work: LLMs don't understand custom data structures in context (offset pointers, cache-friendly layouts, fixed-size memory pages) — they'll rewrite your optimized structures into naive implementations that destroy performance
6. Trusting agent-written tests you haven't read character by character: Agent-generated tests may not actually reproduce the issue or may pass for wrong reasons — always verify test correctness manually
7. Skipping the architectural thinking phase: Even when using AI, you must still come up with the code structure, data flow, and state management yourself — delegating architecture to the agent produces technically functional but unmaintainable code

## Key Quotes
- I feel like I'm more or less the architect of the software project. I still like to come up with the code structure, the expected data flow through the app, where state lives
- The more vague and the longer you let AI spend on something, the more of a mess it's going to make to get to the end goal, but it does a surprising amount of time reach that end goal by some definition
- I find that when I have junior engineers, sending them off on open-ended problems to start is a disaster and AI is sort of in that state right now
- It's sort of like bowling with bumpers so that they could reach the pins and you sort of put the guardrails along the way
- What tool have you ever adopted where you were immediately faster? You always have that period where it was easier to not use it because you know your old workflow
- I only find it effective and efficient to use these agentic processes for mid to junior level problems
- I had a good understanding of the bug but I just didn't want to write it. This is kind of boring to me. It was much easier and faster to write this paragraph and send it off
- It'll find references to what just changed in another file in a comment... and I'm like oh yeah that would have been out of date
- I always want to reference the old stuff without jumping through git hoops... with LLMs I found it works a lot better when it already has patterns that you previously had
- There's nothing that makes me more uncomfortable than that feeling when you enter a codebase and you have no idea how anything works

## Tools & Technologies
Claude Code, Claude Opus, Claude Sonnet, Neovim, Xcode, jj (Jujutsu version control), Ghostty terminal, Zed editor, Code Companion (Neovim plugin), Gemini, Nix, SwiftUI, Git, React

## When to Apply
Using AI coding agents for bug fixes in large codebases, Refactoring AI-generated code to meet senior engineering standards, Managing parallel AI agent sessions across multiple repository checkouts, Triaging GitHub issues with AI assistance, Doing UI implementation from screenshots using multimodal LLMs, Working with AI on languages poorly represented in training data, Writing prompts for code changes in low-level systems programming, Reviewing and cleaning up agent-generated code before committing, Structuring codebases to be more AI-agent-friendly, Performing large-scale refactors with old and new implementations coexisting
