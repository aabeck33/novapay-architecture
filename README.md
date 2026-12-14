# NovaPay · Architecture & Leadership

**AI Agents Bootcamp · Track 4 · The Cloud Bootcamp**

> NovaPay is a fictional fintech created for this bootcamp. The AWS account, the app and the work are real.

## Your story

Imagine your first days working in the **Architecture & Leadership team** at NovaPay, a payments company in Austin,
Texas, for small businesses like **Bean & Bloom Coffee**. You join as a senior member of the team.

Two months ago NovaPay's architects and engineering leaders quit, all in the same month. They took everything in their
heads with them. There is no diagram, no decision written down, no idea what anything costs. Nothing.

**Dana Brooks** just arrived as CTO, and she is your manager. The board meets at the end of the bootcamp. Her first
words to you:

> "Nobody here knows how NovaPay works. Find out, draw it, price it, and explain it to me."

It is detective work. You and your **team of AI agents** (each one a file in `.claude/agents/`) rebuild NovaPay's
architecture knowledge from the account itself, then decide where it goes next. Your team only **reads** the account:
a guard blocks every AWS command that would change something. You change minds, not servers.

## The six modules

| Module | NovaPay asks | Your agents do | What you SEE |
|---|---|---|---|
| **1 · Rebuild what was lost** | Dana: "Find out, draw it, price it, explain it." | `cloud-architect` discovers NovaPay from the account and draws it as code; `cost-analyst` prices it from the AWS Price List; the risks marked in red; a one-page `ARCHITECTURE.md` for Dana | The diagram appearing box by box as the agent discovers; the risks glowing red; the price table |
| **2 · Design for 10×** | Dana: "10× more merchants. Options, with prices." | Three designs, each drawn and priced at today's size and at 10×; a one-page decision record | Three diagrams side by side; the cost chart |
| **3 · The CTO cockpit** | "Live, not in a document." | Your agent plugs into the Price List, Cost Explorer and GitHub through MCP and builds a one-page cockpit | The cockpit with real numbers |
| **4 · Review board + CEO** | Olivia (CEO): "A recommendation for the board." | `cost-analyst`, `security-architect` and `reliability-architect` review the design and disagree; you decide; `ceo-challenger` asks the hard questions | Four agents arguing; your deck; your answers |
| **5 · The living diagram** | "When something appears, I want the picture and the price." | An agent in AWS (`architecture-watch`, brain = `cloud-architect.md`) wakes up on every new resource, redraws and reprices, and e-mails you to approve | The "+$N/month" e-mail; the cockpit updating |
| **6 · Governance + the board** | "Who changed what, and what did it cost?" | An agent in AWS (`governance`, brain = `governance-officer.md`) flags unapproved changes with their cost; you present to the board | The decision card; the board deck |

Azure, Google Cloud and Oracle Cloud publish price lists too, and the same discover-draw-price method works there:
only the service names change.

### Portfolio lines

| Module | Portfolio line |
|---|---|
| 1 | NovaPay: Rebuilding Lost Architecture Knowledge (Discovered, Drawn and Priced) of a Live AWS App with AI Agents using Claude Code |
| 2 | NovaPay: Designing and Pricing Three Architectures for 10× Growth, Including Retiring a Legacy Server, with AI Agents using Claude Code |
| 3 | NovaPay: A Live CTO Cockpit from Real Cost and Delivery Data with AI Agents using Claude Code and MCP |
| 4 | NovaPay: An Architecture Review Board of AI Agents and a CEO Presentation, Built with AI Agents using Claude Code |
| 5 | NovaPay: An Event-Driven AI Agent on AWS that Redraws and Reprices the Architecture on Every Change, Built with AI Agents using Claude Code and the Claude Agent SDK |
| 6 | NovaPay: An Autonomous Governance AI Agent on AWS that Flags Unapproved Changes and Their Cost, Built with AI Agents using Claude Code |

## What is in this repo

| Path | What it is |
|---|---|
| `POLICY.md` | NovaPay's rules for AI agents. Every agent reads it first |
| `.claude/agents/` | Your team: `cloud-architect`, `cost-analyst`, `security-architect` (Module 4), `reliability-architect` (Module 4), `ceo-challenger` (Module 4), `governance-officer` (Module 6) |
| `.claude/skills/` | Saved recipes: `novapay-cli` (the helper command), `draw-and-price` (discover, draw as code, price) |
| `.claude/settings.json` + `.claude/hooks/guard.py` | The guard: blocks every AWS command that changes something, plus the few commands no agent may run |
| `architecture/` | Diagrams, price tables, decision records, decks, the cockpit |
| `aws-agents/` | Your agents that live in AWS, from Module 5 |
| `CLAUDE.md` | **Not here yet.** Your agent writes it in Module 1: it is the agent's memory of this project |

## Before you start (once, in the Module 1 lessons)

1. **Launch Stack.** Click the Launch Stack button in the lesson. It creates NovaPay in your AWS account (stack name
   `novapay`, region `us-east-1`), the agent's own user `novapay-agent` with its limited permissions, and a **$50
   budget with a hard stop**.
2. **Copy the agent's key.** In the stack's **Outputs** tab, open the link to the secret `novapay-agent-key` in
   Secrets Manager and click **Retrieve secret value**.
3. **Put it in HQ.** In AI Workforce One HQ, open **Team Secrets** and add `AWS_ACCESS_KEY_ID` and
   `AWS_SECRET_ACCESS_KEY` (as secrets) and `AWS_DEFAULT_REGION` = `us-east-1` (as a variable).
4. **Restart the HQ session.** Secrets only reach the session when it starts.
5. **Install the helper.** In the session: `curl -fsSL https://novapayus.com/install.sh | bash`, then
   `novapay status` to see NovaPay's address.

## How to start

1. On GitHub, click **Use this template** → create your own copy of `novapay-architecture`.
2. Create a GitHub token limited to that one repo and add it to HQ Team Secrets as `GH_TOKEN`. Restart the session.
3. In your HQ session, ask the agent to clone your repo into your home folder (`~/novapay-architecture`).
4. **Connect your repo's agents to HQ** (once): ask the agent to run `bash ~/novapay-architecture/setup.sh`, then click **Restart**
   on the session. Why: HQ starts Claude Code in your home folder, and Claude Code reads agents, skills and the guard
   from the folder it starts in or from `~/.claude`. The script links this repo's `.claude/agents`, `.claude/skills` and
   the guard hook into `~/.claude`, and installs the GitHub CLI (`gh`) if it is missing. After the restart, `/agents`
   lists your team.
5. Open `.claude/agents/` together and read `cloud-architect.md` and `cost-analyst.md`: these are the job
   descriptions your agents read every time.
6. Make your first request (type it, or dictate it with Wispr Flow):

> Use the cloud-architect agent. Read POLICY.md, then write a CLAUDE.md for this repo that explains NovaPay, my team,
> who we write for (the CTO) and how we work. Plan first and wait for my OK.

## The Module 1 project: "Rebuild what was lost"

1. **Your repo, your agents, the agent's memory.** Clone the repo, read the agent files, let the agent write
   `CLAUDE.md`. The audience for everything you write is Dana, the CTO.
2. **Look at NovaPay as a customer.** `novapay status`, open the address, buy a coffee on your phone with the test card
   `4242 4242 4242 4242`, open `/status`.
3. **The detective work, plan first.** Ask `cloud-architect` for a read-only plan to discover what NovaPay is made of,
   from the account itself (the `draw-and-price` skill).
4. **Draw it, box by box.** As the agent discovers each piece, it adds it to the diagram (as code, with real AWS icons).
   Ask it why each piece exists.
5. **Challenge it.** Point at each box and ask: "What happens if this one dies?" Let the agent redraw.
6. **Price it.** Ask `cost-analyst` for a price table (`architecture/PRICES.md`) from the AWS Price List: per piece, per month, and which piece
   costs the most.
7. **The risks in red.** Every risk you found, marked in red on the diagram, with one sentence on what it would cost
   NovaPay if it happened.
8. **One page for Dana.** `architecture/ARCHITECTURE.md`: how NovaPay works, what it costs, what worries you, in
   words a CTO in her first month can read in five minutes.
9. **Save your work.** The agent commits and pushes to your repo, explaining each Git step.

**Done means:** the diagram (PNG + editable file), `architecture/PRICES.md` and `ARCHITECTURE.md` are in your GitHub repo,
every risk is marked and explained, and nothing in AWS was changed.

**Looking ahead:** in Module 2 you design three options for 10× growth, priced side by side. In the end you present
to the CEO and the board.

## If you get stuck

- Press **Esc** to stop the agent at any time (stuck, slow, wrong direction). Then ask again or correct it.
- To start fresh, create a **new session in HQ**. Your repo and files are still there.

#GoForIT
