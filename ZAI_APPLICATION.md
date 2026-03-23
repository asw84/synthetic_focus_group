# Z.ai Startup Program — Application Draft

## Startup Name
Synthetic Focus Group (SFG)

## One-liner
AI-powered synthetic focus groups that test PR strategies and marketing campaigns 
in 5 minutes instead of $50K — powered by multi-agent simulation.

## Description (for the form)

We're building an AI platform that replaces traditional focus groups with 
synthetic audience simulations. Clients upload a press release, marketing 
campaign, or product idea — and within minutes, 20-50 AI agents (journalists, 
analysts, consumers, critics) discuss and debate the material across multiple 
rounds. The output is a comprehensive report with sentiment analysis, risk 
scores, key arguments, and actionable recommendations.

**Why it matters:** Traditional focus groups cost $10K-50K and take 4-6 weeks. 
Our platform delivers comparable insights in under 5 minutes for $49-99, 
making audience testing accessible to SMBs, PR agencies, and marketing teams.

**Technical approach:** Multi-agent simulation with round-based discussion 
(agents see and react to each other). We use a SwarmEngine abstraction with 
LLM-powered agents (behavioral architecture, not just Q&A). Integration with 
OpenClaw ecosystem planned for Phase 2.

**Why GLM models:** We need cost-effective, high-quality LLM inference for 
40+ concurrent agents per session. GLM's pricing ($0.07/1M tokens for Flash) 
makes our unit economics exceptional (< $0.03/session). Priority rate limits 
are critical for parallel agent orchestration. We also target Russian-speaking 
markets where Chinese LLM providers offer better accessibility.

## Stage
Pre-launch / MVP development (March 2026)

## Team
Solo founder / full-stack developer with experience in AI products 
(computer vision, NLP, chatbots, CRM systems).

## What we need from Z.ai
1. API credits for GLM models (agents + report generation)
2. Priority rate limits (40+ concurrent LLM calls per session)
3. Early access to GLM-5 for improved agent quality

## Market validation
- AARU (competitor) raised Series A at $1B valuation for enterprise-grade 
  synthetic research ($50K+ pricing)
- Accenture, EY, IPG have validated the synthetic research category
- Our differentiation: self-service SaaS for SMB at $49-99 (vs $50K+ enterprise)

## Links
- GitHub: https://github.com/asw84
- Architecture: (will share upon request)
