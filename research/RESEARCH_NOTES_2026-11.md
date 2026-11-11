# Research notes: Korean and Chinese AI-security sources (2026-11-11)

Scope: defensive lessons only. No attack procedures are recorded here.
Each claim below names its source. Items marked **excerpt** were read from a search
snippet, not the full page, and are not yet verified.

## Sources read in full

1. **CrowdStrike, "Unknown Threat Actor Uses AI-Driven ARTEX to Target South Korean Finance"**,
   6 Oct 2026, https://www.crowdstrike.com/en-us/blog/unknown-threat-actor-uses-artex-to-target-south-korean-finance/
   - Activity late Sep to early Oct 2026 against South Korean financial organisations, with data exfiltrated.
   - An open-source agentic pentest tool (ARTEX) was driven by LLM backends through API resellers and proxy addresses.
   - Attribution is **moderate confidence, unattributed**. The source does not name an actor, and the personal details in the report are not confirmed to belong to the actor.
   - **Defensive takeaways:** (a) monitor for many short intrusions in a short window, since AI tooling raises tempo; (b) block or flag traffic from LLM API resellers and known proxy ranges where your environment has no business reason to reach them; (c) treat the published IOCs as watch-list entries, not as a complete picture.

2. **Include Security, "CTFs in the AI Era"**, 23 Apr 2026, https://blog.includesecurity.com/2026/04/ctfs-in-the-ai-era/
   - At BSidesSF 2026, 16 teams fully solved all challenges, and Claude Code and Codex solved nearly all of them.
   - Winning teams ran several models in parallel with a coordinator model.
   - The author notes that LLMs struggle most with poorly documented internals and where documentation contradicts source code.
   - **Defensive takeaways:** (a) a grid or ICS detector should be tested against inputs its authors did not anticipate, since automated search finds the gaps quickly; (b) "documentation contradicts code" is a useful test-case category for our specification-versus-kernel checks; (c) verification in the field needs business context, which matches the grid case: a trip is only correct in the context of the physical system.

## Excerpts only (not yet read in full)

3. **Concordia AI, "中国人工智能安全全景报告（2026）"**, July 2026,
   https://concordia-ai.com/zh-hans/research/%E4%B8%AD%E5%9B%BD%E4%BA%BA%E5%B7%A5%E6%99%BA%E8%83%BD%E5%AE%89%E5%85%A8%E5%85%A8%E6%99%AF%E6%8A%A5%E5%91%8A%EF%BC%882026%EF%BC%89/
   - Excerpt says agent security is now the most active single research area in Chinese frontier AI safety. Full text not read.

## Not verified here

- Korean CTF-specific ICS challenges: none found in the sources above. An earlier answer said KEPCO and Korean CTFs had grid challenges; that was not supported by sources and is withdrawn.
