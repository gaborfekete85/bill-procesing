# 24: Harden the MCP connection

**What to build:** The MCP client only calls read-only tools (search, get message, download attachment) and refuses any other tool, even if the server offers it. At startup it checks the server's tool schemas against a recorded contract and refuses to start on a mismatch. The MCP server version and protocol version are pinned, and the server runs in its own container with minimal network access.

**Concept:** Least privilege and contract testing for tool integrations.

**Blocked by:** 02 (Pick up new bills from Gmail via MCP polling)

**Status:** ready-for-agent

- [ ] A tool allowlist is enforced in the client, and a test that calls a non-allowed tool fails
- [ ] The schema contract check runs at startup and in CI
- [ ] Pinned server and protocol versions are documented
- [ ] The MCP server runs in its own container with only the network access it needs

## How to test and validate

**Automated**
- Calling a tool that is not on the allowlist raises an error and never reaches the server
- Contract test: the recorded schemas match the live server, and a modified schema makes startup fail
- The contract test runs in CI

**Manual check**
1. Start the app against the MCP server and confirm the startup log lists only the allowed tools
2. Change the recorded contract temporarily: the app refuses to start with a clear message
3. Inspect the MCP container's network settings and confirm it can reach only what it needs
