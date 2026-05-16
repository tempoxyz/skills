# Agent Skills

A collection of skills for AI coding agents. Skills are packaged instructions and scripts that extend agent capabilities.

Skills follow the [Agent Skills](https://agentskills.io) format.

## Available Skills

### tempo

Agent-first CLI for discovering services and calling HTTP endpoints with automatic payment handling.

**Use when:**

- Calling APIs or making HTTP requests with automatic payments
- Discovering available services and endpoints
- Working with Tempo wallet, service discovery, or paid APIs
- Building on the Tempo protocol

**Features:**

- Install and manage the Tempo CLI (`tempo wallet`, `tempo request`)
- Discover services via `tempo wallet -t services --search <query>`
- Make paid API requests with automatic payment handling
- Manage wallet balance and funding

## Installation

Install with [`skills`](https://skills.sh/docs) CLI:

```bash
npx skills add tempoxyz/agent-skills
```

Or manually:

```bash
# Clone the repo
git clone https://github.com/tempoxyz/agent-skills.git

# Copy a skill to your agent's skills directory
cp -r agent-skills/skills/tempo ~/.config/agents/skills/
```

Or add to your project's `.agents/skills/` directory for project-specific access.

### amp

```bash
amp skill add tempoxyz/agent-skills
```

## Usage

Skills are automatically available once installed. The agent will use them when relevant tasks are detected.

**Examples:**

```
Set up Tempo and show me available AI services
```
```
Search for image generation services and generate a logo
```
```
Check my Tempo wallet balance
```

## Skill Structure

Each skill contains:

- `SKILL.md` - Instructions for the agent
- `mcp.json` - MCP server configuration (optional, not used by tempo skill)

## License

MIT
