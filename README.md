# DSHark

[![DSHark product tour preview](https://raw.githubusercontent.com/c47-dev/dshark-releases/f3c7555aec68f0f218af7811982b119251d73dc2/dshark-tour.webp)](https://cdn.jsdelivr.net/gh/c47-dev/dshark-releases@f3c7555aec68f0f218af7811982b119251d73dc2/dshark-tour.mp4)

[▶ Watch the full tour](https://cdn.jsdelivr.net/gh/c47-dev/dshark-releases@f3c7555aec68f0f218af7811982b119251d73dc2/dshark-tour.mp4) · 1:36 · [Download MP4](https://raw.githubusercontent.com/c47-dev/dshark-releases/f3c7555aec68f0f218af7811982b119251d73dc2/dshark-tour.mp4)

**One personal AI agent to remember the details. A team of AI agents to act on them.**

On Monday, a client asks if you can launch in Hong Kong next month. By Wednesday, you have three supplier quotes, a revised budget in a spreadsheet, and an email moving the deadline forward. On Friday, you need an answer to one question.

> Can we still launch on time? Show me what changed, what’s blocked, and which decision you need from me.

DSHark is a personal AI assistant built on DeepSeek Harness. Tell **Chief**, your personal agent, what you need. Chief can trace a deadline back to Gmail, build a Bot Team from one prompt, and bring the findings back to Chat. Keep a live dashboard on Home and let Chief flag changes that need a decision.

[Download the latest stable release](https://github.com/c47-dev/dshark-releases/releases/latest) · [Get started](#get-started) · [Private Web](web/README.md) · [Build from source](#build-from-source)

## What would you like to hand off?

| Start with a request | What DSHark can do |
| --- | --- |
| [“What do I owe people this week?”](#personal-memory-and-gmail) | Find commitments in connected Gmail threads and distinguish your next move from someone else’s. |
| [“Give me a research assistant.”](#create-a-bot-for-ongoing-work) | Create a Bot with a persistent conversation, instructions, model, and working folder. |
| [“Put a launch team together.”](#build-a-bot-team-in-one-prompt) | Create specialists, appoint a lead, and coordinate work against a shared goal. |
| [“Keep these numbers in view.”](#build-a-live-dashboard-in-chat) | Create a Home Panel with a table, chart, milestones, or progress indicators. |
| [“Check this every Monday.”](#schedule-work-and-get-proactive-updates) | Run recurring research or a reminder and bring the result back to Chat. |
| [“Turn the findings into a brief.”](#work-with-files-websites-and-apps) | Work with documents, spreadsheets, presentations, browsers, and supported desktop apps. |
| [“Use my coding agents together.”](#bring-your-own-models-and-coding-agents) | Choose different models and local agents for different Projects. |

Start in Chat. Your first task can be as small as finding the last promise you made in an email.

## Create a Bot for ongoing work

Say you publish a newsletter every Thursday. Every week, you explain the audience, paste the previous issue, remind the model to check dates, and ask it to remove the same tired phrases.

Give that job a permanent home.

> Create a Bot called Desk Editor for my weekly newsletter. Write for independent founders. Use British English, link every statistic to the original source, and flag anything you can’t verify. Keep a list of topics we’ve already covered.

In DSHark, a **Project** is where you return to ongoing work. Open **Projects → New project → Bot** to set up a specialist yourself, or describe the job to Chief. Give it a name, goal, and model. Its conversation, attachments, and history stay with the Project across restarts.

You decide how much the Bot can do. Limit a reviewer to reading the material it needs. Give an implementation Bot a working folder for code changes. Projects use the shared default workspace unless you choose another folder.

### Work directly or delegate through Chief

Open Desk Editor when you want to work line by line. Stay in Chief’s Chat when you only need a result.

> Ask Desk Editor to check this week’s draft in the newsletter folder. Bring me the three claims most likely to need a correction, with the source for each.

The Bot receives the assignment you delegate. If it needs a missing detail, it can ask the caller for clarification and continue the same task. Include the files, source links, or decisions that matter to the handoff.

### Change direction while work is running

Steer the current task with a correction, or queue a separate request for later. If a supplier sends a corrected quote halfway through a comparison, steer the Bot toward the new file. If you also need a short summary for tomorrow’s meeting, queue that as the next job.

Search earlier conversations when you need the reasoning behind a decision. You can also dictate a new instruction with voice input configured under **Settings → General → Voice**.

### Give another Bot the same starting point

Use **Duplicate project** on an eligible Bot to reuse its instructions, model, and permission settings. For example, start a second editor for a different publication, change the audience and the style rules, and choose its working folder. The new Project starts its own conversation.

## Build a Bot Team in one prompt

Back to the Hong Kong launch. Put the supplier quotes in a folder the team can read, then give Chief the brief.

> Create a Bot team called Hong Kong Launch. Create a Producer, a Researcher, and a Budget Analyst. Make the Producer the admin. Have the Researcher check delivery dates in the quotes in our workspace and the Analyst calculate the total cost in HKD, including shipping. Work in parallel. I need a recommendation by Friday. Flag missing costs and ask me before making any commitment.

Chief can create the individual Bots and assemble them into a persistent team. Set a default model for new Bots or tell Chief which model to use. If you already have the right specialists, open **Projects → New project → Bot team**, choose an administrator, and select the members.

### How multi-agent collaboration works

| Team member | Assignment | Evidence to bring back |
| --- | --- | --- |
| Researcher | Check whether each supplier can deliver before launch. | A quoted delivery window and source for each supplier. |
| Budget Analyst | Calculate the landed cost of each option. | An itemised comparison with assumptions and missing charges marked. |
| Producer · Admin | Reconcile the findings and recommend an option. | A shortlist, the trade-offs, and the decision that still needs you. |

The admin coordinates the work in **Team Chat**. Tasks in the same stage can run in parallel. When a member needs more information, the question can go back to whoever assigned the work. A status update can stay an update without starting another round of work.

You can follow the discussion or ask Chief for the result. The team has its own conversation and group memory. A Bot’s direct conversation with you stays separate from the discussion you see in Team Chat.

### Decide what counts as done

For a larger assignment, ask for a **team goal**. Specify the outcome, constraints, stages, and what the team must show before it moves forward.

> First, verify delivery dates and final prices. Then shortlist suppliers who can deliver by 12 June for under HK$80,000. Finish with a one-page recommendation. If a supplier hasn’t confirmed shipping, mark the price incomplete.

A goal gives the team a way to check its own work. The lead can review actual task results, ask for a correction, and accept a stage when the results support it. Each stage has its own completion criteria. The final recommendation needs evidence across the whole goal.

### When a single detail changes

One supplier quotes 14 days. The Researcher treats that as delivery time. You notice the small print says *14 days to dispatch*.

> Recheck that supplier’s arrival date. Keep the other two quotes and the completed cost comparison. If arrival is still uncertain, tell me what to ask the supplier.

The lead can send the affected task back for another pass and preserve the accepted work. You can pause the goal while you wait for the supplier, resume when you have an answer, or stop the remaining work. Pausing holds new assignments while work already underway may finish.

### Ask for the decision, with the evidence attached

For example, the team’s recommendation might read like this.

> **I’d choose Harbour Print.** At HK$76,400 including shipping, it’s HK$3,600 under budget. Its revised quote confirms delivery by 10 June, two days before the cutoff.
>
> Pine Press is HK$4,200 cheaper, but its quote only confirms dispatch. To keep the launch date, approve Harbour’s proof by Thursday or get a written arrival date from Pine first.

Ask Chief to show the relevant lines in both quotes. If the cheaper supplier confirms delivery later, you can reopen that single decision with the team.

### Keep the team for the next decision

The team can outlast the launch. Change the admin, add a specialist, remove a member, or update the team notice. When the next shipment comes up, reopen the team and give it the next goal.

| Another team to try | How the work fits together |
| --- | --- |
| **Engineering** | An investigator reproduces a bug, an implementer prepares a patch, and a reviewer checks the failing case against the fix. |
| **Editorial** | A researcher collects primary sources, a writer drafts the article, and a fact-checker marks unsupported claims. |
| **Customer research** | One Bot groups interview notes by theme, another looks for contradictory examples, and the lead proposes the next questions. |

For a quick question, ask Chief directly. A team earns its keep when independent checks, parallel work, or a second opinion could change the answer.

## Personal memory and Gmail

A supplier’s reply can change what you need to do even when nobody has written a new task. DSHark can use connected Gmail conversations to keep track of the people, commitments, and decisions behind your work.

Follow the [Google setup steps](#3-connect-google-if-you-want-personal-memory) and choose a compatible memory model. Initial Gmail discovery looks back 60 days, including sent mail. DSHark screens messages and reads relevant conversations. Later syncs use changes since the previous scan to update what it knows.

### Follow a commitment across replies

Consider three messages in the same thread.

| What happened | What you need to know |
| --- | --- |
| You asked for a revised quote. | You’re waiting on the supplier. |
| The supplier sent the quote and asked for approval by Thursday. | The next move is yours, with a deadline. |
| You approved it and the supplier confirmed receipt. | That approval is complete. Delivery may still need tracking. |

When the supplier asks for approval, Chief can flag the new deadline in Chat without waiting for you to ask. The Gmail follow-up panel keeps the current next step visible. You can ask about the source before deciding what to do.

> Which suppliers are waiting on me? Show the last message that changed each deadline and separate confirmed dates from estimates.

Choose **Follow Up** to continue working on an item with Chief. Choose **Ignore** to hide it from active follow-ups. You can undo that choice in **Settings → Connections → Personal memory**. Neither action sends an email.

### See what DSHark remembers

Open **Personal memory** to review saved facts, ongoing matters, recent changes, and how far the account has synced. If a fact is wrong, correct it in Chat. You can also ask Chief to forget a specific personal fact.

Different kinds of memory serve different purposes.

- **Personal memory** keeps useful context about you, your preferences, and your commitments.
- **Bot memory** keeps the working knowledge of a particular specialist, such as Desk Editor’s style rules.
- **Group memory** keeps decisions the team needs together, such as the agreed budget and launch criteria.

For Bot and group memory, **Change history** lets you inspect individual edits and undo supported changes while the entry still matches the recorded edit.

## Build a live dashboard in Chat

Home Panels put recurring questions beside the conversation. A panel can hold a simple list you maintain by hand or a view that updates from a source on a schedule.

### Create, edit, and delete panels in plain language

| Action | Ask Chief |
| --- | --- |
| Create | “Create a Launch panel with one row per supplier. Show price in HKD, arrival date, and what we’re waiting for.” |
| Edit | “Add a shipping column. Put suppliers with unconfirmed arrival dates at the top.” |
| Refine | “Show how much of the HK$80,000 budget each option would use.” |
| Delete | “Remove the Launch panel from Home.” |

Choose a view that answers the question. A table helps you compare quotes. A progress indicator shows how many reviews remain. A chart makes a change over time easier to spot. You can reorder panels on Home and expand one for a closer look.

### Give a panel a source

> Use this public JSON feed to create a service status panel. Show each service, its current state, and the time of the last update. Check every 30 minutes and notify me about status changes.

Panels can use public APIs, web searches, or available tools. Source-backed panels can refresh on a schedule. If a refresh fails, DSHark keeps the last good result visible and flags the failed update. Recurring panel refreshes must be at least 15 minutes apart.

## Schedule work and get proactive updates

Choose between a reminder, a recurring task, and a panel based on what you want back.

- **A reminder** delivers a message at a time you choose. “Remind me at 3 pm Hong Kong time on Friday to send the final artwork.”
- **A scheduled research task** runs a fresh check. “Every Monday at 9 am, review the release notes for these three libraries. List breaking changes and link to the relevant migration guides.”
- **A monitored panel** keeps the latest values visible between checks. “Refresh the service status panel hourly and flag changes in Chat.”

Manage recurring work under **Settings → General → Scheduled tasks**. A fixed reminder needs no model call. Scheduled research uses its saved model, tools, and permissions. The DSHark host needs to be running for work to execute on time.

## Work with files, websites, and apps

### From three attachments to one decision

Attach a supplier’s proposal, your budget workbook, and last month’s launch deck. Ask for a deliverable someone else can use.

> Compare the proposal with our budget. Put the calculations in an Excel workbook with editable assumptions. Draft a one-page Word brief and a three-slide PowerPoint for the decision meeting. Label every figure that still needs confirmation.

DSHark’s Office tools work with Word documents, Excel spreadsheets, and PowerPoint presentations. Preview the files, point out a specific issue, and ask for another pass. For example, “The cost chart mixes USD and HKD. Convert it to HKD, show the exchange rate, and update the slide title.”

### Browser automation with a human handoff

A useful answer is sometimes behind a sign-in screen. With **Browser Use** configured, an agent can work through a website. When the task needs you, choose **Take over**, complete the step yourself, then **Hand back** so the agent can continue.

> Check the delivery estimate in the supplier portal. Stop before placing an order. Bring me the date and the shipping method it depends on.

On supported systems, **Computer Use** extends this to desktop applications. Enable it under **Settings → Tools & Access**, review the system permissions, and decide which Bots can operate which apps.

### Connect the tools you use

Open **Settings → Connections → Connectors** to see the service catalogue. Examples include the following.

| Work | Services in the catalogue |
| --- | --- |
| Engineering and incidents | GitHub, Linear, Atlassian, Sentry |
| Notes, files, and collaboration | Notion, Slack, Dropbox, Box |
| Design and planning | Figma, Canva, Miro, Asana |
| Customer operations | HubSpot, Intercom, Attio, Stripe |

Available actions depend on the service, the connected account, and the access you grant. Manage **Model Context Protocol (MCP)** servers and skills under **Settings → Tools & Access → Capability**. Select **Configure** on a server or skill to choose which Projects can use it.

### Turn a good result into a repeatable skill

Suppose you spent an hour teaching a Bot how to reconcile two exports with different column names. With learning enabled, DSHark can propose a reusable skill or a project instruction after substantial work. Review the proposed change in Chat, then accept or decline it.

A useful distinction is what you want to carry forward. “We report in HKD” is a fact to remember. “Match invoices by order number, separate refunds, and list unmatched rows” is a procedure worth saving.

## Bring your own models and coding agents

Choose how Chief works and which model each Project uses. For example, Chief can plan with an API model, a coding Bot can use Codex CLI, and a reviewer can use Claude Code. Keep the brief in Chief’s Chat and ask each specialist for the output you need.

| Connection | Options |
| --- | --- |
| **Model providers** | Configure available providers such as DeepSeek, OpenAI, or OpenRouter under **Settings → Models**. |
| **Custom endpoints** | Connect a compatible service using OpenAI Chat Completions, OpenAI Responses, or Anthropic Messages. |
| **Local agents** | Claude Code, Codex CLI, Google Antigravity, Grok CLI, Gemini CLI, Cursor CLI, OpenCode, Devin CLI, Cline, Qwen Code, and Goose. |
| **Memory model** | Choose an eligible provider model or a supported model from Codex CLI or Google Antigravity for personal memory. |

A local agent runs through its installed command-line tool. Install and authenticate the CLI on the machine running DSHark, then open **Settings → Models → Local agents**. Available models and tools depend on the CLI and your account.

### Work across GitHub repositories

Attach repositories to an existing Chat or Project workspace. Choose the account and branch for each repository. Check progress in Settings while the checkout runs in the background.

> Compare the API response in the backend repository with the type the web client expects. Find the first incompatible field, show me both definitions, and propose the smallest change that keeps existing clients working.

Give an implementation Bot a dedicated folder and a reviewer a separate checkout. Separate folders are especially useful when two Bots might edit the same files.

### See where the tokens go

Open **Settings → Usage** to compare activity by model or by owner. Review input and output tokens, calls, and cache hits over time. If a regular report starts using more tokens, check which Project and model account for the increase before changing the schedule.

## Get started

### 1. Choose where to run DSHark

[Download the latest desktop release](https://github.com/c47-dev/dshark-releases/releases/latest) and choose the package for your computer.

| Platform | Package |
| --- | --- |
| macOS · Apple Silicon | ARM64 ZIP |
| Windows · 64-bit | x64 EXE |
| Linux · x86-64 | AppImage or Debian package |

For access through a browser, follow the [private Web setup](web/README.md). The authenticated gateway is for a single owner. Anyone with the owner’s access key can use the instance.

### 2. Choose your first model

Open **Settings → Models** to configure a provider or find a signed-in local agent. Return to Chat and use **Set up** to choose **Model** for Chief, then **Default model** for new Bots. If your Codex account offers it, `codex-cli/gpt-6-luna` is one example of a model you can select.

### 3. Connect Google if you want personal memory

Open **Settings → Connections → Google Profile** and select **Connect Google**. If the installation has no Google OAuth configuration, enter a Google Desktop OAuth client ID and client secret in the setup form. Finish signing in through your browser.

You can connect Google before choosing your model. Select a memory model to start analysis and choose how often to sync. The default is one hour.

### 4. Try one real task

Pick a decision that is still open. Attach the relevant files or connect the source, then ask Chief for something you can check.

> Read these two proposals. Which differences could change my decision? Give me the exact wording from each one, then list the questions I should ask before I sign.

### Check for updates

Open **Settings → Help & About** to check the connected instance for updates. The default channel is Release. See [desktop updates](app/README.md#updates) for how the desktop app and its connected instance update separately.

## Privacy and permissions

DSHark keeps its own application data and workspace settings. A fresh installation starts separately from other AI apps on your machine.

- **Google access.** The Google Profile connection requests read-only access to Gmail, Calendar, and Drive metadata. You choose the account and memory model.
- **Project access.** Set a working folder and permissions for each Bot. Eligible Projects can be marked **Private** with a separate folder, restricting access to their files, memory, and conversations. Private Bots cannot join a Bot team.
- **Model access.** The model or CLI you choose may process prompts, attachments, and retrieved content. Check the provider’s data policy before using sensitive material. Running a CLI locally can still involve a remote model.
- **Tool access.** Review connector grants and browser or desktop permissions before assigning work. Use the credentials and secrets settings for authentication.

Read the [security model](SECURITY_MODEL.md) for details on accounts, workspaces, permissions, and the boundaries between agents.

## Frequently asked questions

### Do I need Gmail to use DSHark?

No. You can work with Chief, create Projects and teams, attach files, and schedule tasks without connecting Google. Connect it when you want personal memory and follow-ups based on your mailbox.

### Can I use more than one AI provider at a time?

Yes. Chief and individual Projects can use different models. A team can include a Bot using an API provider and another using a local coding agent. The memory model has its own compatibility requirements.

### Can I build a team without writing code?

Yes. Describe the roles, name a lead, and tell Chief what the team should deliver. You can also choose existing Bots in **New project → Bot team**. Start with a clear finish line, such as “a comparison with one source per claim and a list of unanswered questions.”

### What if I only want a reminder?

Tell Chief when to remind you and what the message should say. A one-time reminder works without a dedicated Project, a dashboard, or a team. For recurring work, include a time zone and tell Chief what result you want to receive.

## Build from source

DSHark is built on [DeepSeek Harness](https://github.com/deepseek-ai/deepseek-harness). Its plugin provides the agent, collaboration, memory, and Home Panel features. The desktop app and private Web gateway use the same product interface.

Install Node.js 24 and npm. Check the [native build requirements](app/README.md#build-and-test) for your platform before packaging. From the repository root, build the plugin first and then package the desktop app.

```sh
cd dshark
npm ci
npm run build
cd ../app
npm ci
npm run build
npm run pack
```

On Apple Silicon Macs, the local app bundle is at `app/dist-pack/mac-arm64/DSHark.app`. For a source launch, start Docker and run `./start-mac.sh` on macOS or `.\start.ps1` in Windows PowerShell from the repository root. Packaged desktop apps use the native host.

The default source launch uses `.dshark-local/` for configuration, workspace files, and desktop shell data. Docker stores host data in a dedicated volume. If you disable the default search provider, [configure another web search provider](dshark/README.md#web-search).

Local builds are for development. See the [release process](docs/release-policy.md) for verified distribution packages.

[Desktop development](app/README.md) · [Plugin and host](dshark/README.md) · [Web search](dshark/README.md#web-search) · [Release notes](RELEASE_NOTES.md)

## License and credits

DSHark is a fork of [DS Bot](https://github.com/Fei-Craft/DS-Bot). Thank you to the DS Bot contributors.

Licensed under [Apache 2.0](LICENSE). See [NOTICE](NOTICE) for attribution and third-party licenses.
