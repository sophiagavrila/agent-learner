import { joinSession } from "@github/copilot-sdk/extension";
import { spawn, spawnSync } from "node:child_process";
import { existsSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const EXTENSION_DIR = path.dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = path.resolve(EXTENSION_DIR, "../../..");
const MAX_OUTPUT_BYTES = 1024 * 1024;
const TOOL_TIMEOUT_MS = 240_000;

function commandExists(command) {
    const result = spawnSync(command, ["--version"], {
        stdio: "ignore",
        timeout: 5000,
    });
    return result.status === 0;
}

function resolveAgentLearnerCommand() {
    if (process.env.AGENT_LEARNER_BIN) {
        return { command: process.env.AGENT_LEARNER_BIN, args: [] };
    }

    if (
        existsSync(path.join(REPO_ROOT, "pyproject.toml"))
        && existsSync(path.join(REPO_ROOT, "agent_learner"))
        && commandExists("uv")
    ) {
        return {
            command: "uv",
            args: ["run", "--project", REPO_ROOT, "agent-learner"],
        };
    }

    if (commandExists("agent-learner")) {
        return { command: "agent-learner", args: [] };
    }

    throw new Error(
        "agent-learner is not available. Install it or set AGENT_LEARNER_BIN, "
        + "or run Copilot from a clone of sophiagavrila/agent-learner with uv installed.",
    );
}

function rejectControlChars(value, label) {
    if (typeof value !== "string" || value.trim() === "") {
        throw new Error(`${label} is required.`);
    }
    if (/[\u0000-\u001F\u007F]/u.test(value)) {
        throw new Error(`${label} cannot contain control characters.`);
    }
}

function runAgentLearner(args) {
    const resolved = resolveAgentLearnerCommand();
    const childArgs = [...resolved.args, ...args];

    return new Promise((resolve) => {
        const child = spawn(resolved.command, childArgs, {
            cwd: REPO_ROOT,
            env: process.env,
            stdio: ["ignore", "pipe", "pipe"],
        });

        let stdout = "";
        let stderr = "";
        let killedForOutput = false;

        const timer = setTimeout(() => {
            child.kill("SIGTERM");
        }, TOOL_TIMEOUT_MS);

        child.stdout.on("data", (chunk) => {
            stdout += chunk.toString("utf8");
            if (stdout.length > MAX_OUTPUT_BYTES) {
                killedForOutput = true;
                child.kill("SIGTERM");
            }
        });

        child.stderr.on("data", (chunk) => {
            stderr += chunk.toString("utf8");
        });

        child.on("close", (code) => {
            clearTimeout(timer);
            if (killedForOutput) {
                resolve({
                    resultType: "failure",
                    textResultForLlm: "agent-learner output exceeded 1 MiB and was stopped.",
                });
                return;
            }
            if (code !== 0) {
                resolve({
                    resultType: "failure",
                    textResultForLlm: stderr || stdout || `agent-learner exited with code ${code}`,
                });
                return;
            }
            resolve({
                resultType: "success",
                textResultForLlm: [stdout.trim(), stderr.trim()].filter(Boolean).join("\n\n"),
            });
        });

        child.on("error", (error) => {
            clearTimeout(timer);
            resolve({
                resultType: "failure",
                textResultForLlm: error.message,
            });
        });
    });
}

function learningHint(prompt) {
    const hasUrl = /\bhttps?:\/\/\S+/i.test(prompt);
    const hasIntent = /\b(learn|recall|remember|teach|ingest|youtube|article|blog|video)\b/i.test(prompt);
    if (!hasUrl && !hasIntent) {
        return undefined;
    }
    return [
        "Agent Learner is available.",
        "- To learn from a URL/file, call `agent_learner_learn`.",
        "- To retrieve learned context, call `agent_learner_recall`.",
        "- The learn tool returns raw transcript/content paths and an agent-ready context pack.",
    ].join("\n");
}

await joinSession({
    tools: [
        {
            name: "agent_learner_learn",
            description: "Learn from a YouTube URL, web article URL, or local file and persist raw content plus an agent context pack.",
            parameters: {
                type: "object",
                properties: {
                    source: {
                        type: "string",
                        description: "YouTube URL, web URL, or local file path to learn from.",
                    },
                    store: {
                        type: "string",
                        description: "Optional AGENT_LEARNER_HOME-compatible store path.",
                    },
                    no_ai: {
                        type: "boolean",
                        description: "Force deterministic heuristic distillation instead of Claude/Anthropic.",
                    },
                },
                required: ["source"],
            },
            handler: async (args) => {
                rejectControlChars(args.source, "source");
                const cliArgs = ["learn", args.source, "--json"];
                if (args.store) {
                    rejectControlChars(args.store, "store");
                    cliArgs.push("--store", args.store);
                }
                if (args.no_ai) {
                    cliArgs.push("--no-ai");
                }
                return await runAgentLearner(cliArgs);
            },
        },
        {
            name: "agent_learner_recall",
            description: "Recall latest or query-matching context packs from the Agent Learner knowledge store.",
            parameters: {
                type: "object",
                properties: {
                    query: {
                        type: "string",
                        description: "Optional search query. Empty returns latest learned context.",
                    },
                    store: {
                        type: "string",
                        description: "Optional AGENT_LEARNER_HOME-compatible store path.",
                    },
                    limit: {
                        type: "integer",
                        description: "Maximum context packs to return.",
                        default: 3,
                    },
                },
            },
            handler: async (args) => {
                const cliArgs = ["recall", "--json"];
                if (args.query) {
                    rejectControlChars(args.query, "query");
                    cliArgs.splice(1, 0, args.query);
                }
                if (args.store) {
                    rejectControlChars(args.store, "store");
                    cliArgs.push("--store", args.store);
                }
                if (args.limit) {
                    cliArgs.push("--limit", String(args.limit));
                }
                return await runAgentLearner(cliArgs);
            },
        },
    ],
    hooks: {
        onUserPromptSubmitted: async (input) => {
            const additionalContext = learningHint(input.prompt || "");
            return additionalContext ? { additionalContext } : undefined;
        },
    },
});
