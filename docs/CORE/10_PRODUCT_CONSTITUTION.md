# Product Constitution

Creators Studio AI has two products:

1. The customer-facing product (ShipFree-centered creative studio).
2. The development harness (monorepo planning and AI collaboration system).

## North-star vision

Creators Studio AI is a multi-user SaaS for conversational video production.

Primary direction:

- Build a cowork or codex-style interface for video generation where users can create production-ready outputs with zero-to-near-zero manual editing.
- Start with talking-head generation as the first flagship capability.
- Use "Chloe vs History" as the proving vertical for story-to-scene-to-artifact production quality.

Execution implications:

- Product speed comes from contract-first interfaces plus deterministic orchestration loops.
- Scale comes from replaceable adapters and provider-neutral orchestration.
- Security comes from strict first-party boundaries and explicit runtime auth policy.

## Shell ownership

ShipFree is the primary application shell and customer entry portal.

ShipFree owns:

- authentication
- billing gateway integration (Stripe)
- routing and UX shell
- customer-facing dashboards and portal navigation

## Creative system ownership

The creator owns a story, not a video.
Story manifests are canonical production objects.

First-party capabilities:

- Composer: knowledge management UI and editorial intelligence
- Curator: narrative quality refinement (to be repurposed)
- Producer: execution optimization (to be repurposed)
- Curator to be renamed Director/Producer to be renamed Conductor: future specialized orchestration capabilities

## Media and transcription policy

- Uploaded media (audio/video/YT sources) is transcribed by default.
- Transcriptions are formatted for RAGFlow ingestion by default.
- Captions are generated when required by delivery context.

## External capabilities

External systems are capability providers, not product owners:

- Archon: orchestration and AI workflow execution
- OpenMontage: production and rendering capability
- RAGFlow: retrieval and knowledge infrastructure
- Headroom: chunk compression pre-processing before LLM handoff

Keep all external systems loosely coupled and replaceable via adapters.
