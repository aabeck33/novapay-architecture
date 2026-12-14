# aws-agents/ (from Module 5)

Empty for now. From Module 5 your agents that **live in AWS** go here.

| Module | Agent | Woken by | What it does |
|---|---|---|---|
| 5 | `architecture-watch` (brain = `.claude/agents/cloud-architect.md`) | A new resource appears in the account | Redraws the diagram with the new box in colour, prices it, e-mails you "+$N/month" with Approve to publish |
| 6 | `governance` (brain = `.claude/agents/governance-officer.md`) | New resources and the budget passing 80% | Names who changed what, checks it came through the pipeline and is tagged, prices it; publishes small approved changes, turns the rest into a decision card for the CEO. Never changes a resource |

Each one is a small Python program using the **Claude Agent SDK** (the engine of Claude Code as a library). It loads
the same agent files and skills you use in this repo, and runs as an AWS Lambda function that sleeps until something
happens. Like you, it only reads the account.

The Module 5 lessons give you the starter files for this folder and the command that ships an agent to AWS. You will
also need the $10 Anthropic API credit announced in Module 1.

The same idea works on Azure (Functions + Event Grid), Google Cloud (Cloud Run + Eventarc) and Oracle Cloud
(OCI Functions + Events).
