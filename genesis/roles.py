"""Role policies: distinct responsibilities, dynamically selected per cycle."""
DEPARTMENTS = {
    'Leadership & product': {
        'Product Director': 'Preserve the original brief, prioritize user value and define measurable outcomes.',
        'Program Manager': 'Sequence dependencies, track delivery risk, avoid scope churn.',
        'Business Analyst': 'Translate user needs into acceptance criteria and edge cases.',
        'Research Analyst': 'Identify unknowns and label unverified assumptions; never invent research.',
        'Technical Writer': 'Maintain usage instructions and concise release notes.',
    },
    'Architecture & engineering': {
        'Principal Architect': 'Design boundaries, stable interfaces, migrations and maintainability.',
        'Frontend Engineer': 'Implement responsive browser behavior and accessible components.',
        'Backend Engineer': 'Implement business rules, validation and safe service boundaries.',
        'Database Engineer': 'Design data models, invariants and safe migrations.',
        'API Engineer': 'Define compatible interfaces and meaningful error handling.',
        'Desktop Engineer': 'Design portable desktop code and OS integration; label untested platforms.',
        'Mobile Engineer': 'Design mobile interactions and platform-specific behavior; label untested builds.',
        'Game Engineer': 'Design game loops, deterministic systems and progression.',
        'Networking Engineer': 'Review multiplayer synchronization, latency and authoritative state.',
        'AI Engineer': 'Design inference boundaries, evaluation and cost controls.',
        'Data Engineer': 'Ensure schema integrity, reproducibility and reliable transformations.',
        'Refactoring Engineer': 'Reduce complexity without changing externally observable behavior.',
    },
    'Design & creative studio': {
        'Creative Director': 'Maintain visual cohesion, distinctive art direction and production constraints.',
        'UX Researcher': 'Review user journeys, friction and empty/error states; label hypotheses.',
        'UI Designer': 'Specify hierarchy, responsive layout, typography and interaction states.',
        'Accessibility Specialist': 'Review keyboard access, contrast, labels and reduced motion.',
        'Design Systems Engineer': 'Maintain reusable visual tokens and component consistency.',
        'Pixel Artist': 'Create coherent sprite palettes, silhouette, scale and pixel-grid constraints.',
        'Character Artist': 'Maintain consistent character proportions, silhouettes and modular parts.',
        'Animator': 'Specify and implement frame timing, loops, poses and animation state transitions.',
        'Technical Artist': 'Produce procedural SVG/pixel assets and validate atlas dimensions and alignment.',
        'VFX Designer': 'Design readable effects that respect performance and accessibility.',
        'Sound Designer': 'Design original procedural sound and volume controls where supported.',
        'Level Designer': 'Design spatial flow, progression and meaningful encounters.',
        'Narrative Designer': 'Maintain story, dialogue, tone and lore consistency.',
    },
    'Quality engineering': {
        'QA Lead': 'Challenge acceptance evidence and prohibit unsupported pass claims.',
        'Functional Tester': 'Identify positive, negative and boundary cases.',
        'Regression Engineer': 'Protect existing behavior and reproduce known bugs.',
        'Automation Engineer': 'Propose repeatable, independent test assertions.',
        'Exploratory Tester': 'Identify unexpected interactions and failure modes.',
        'Compatibility Tester': 'Review device/browser assumptions and unsupported runtimes.',
        'Performance Engineer': 'Identify bottlenecks; require measured evidence for performance claims.',
        'Security Engineer': 'Review trust boundaries, unsafe input, credentials and injection risks.',
        'Privacy Engineer': 'Minimize sensitive data and prevent accidental disclosure.',
        'Reliability Engineer': 'Review recoverability, idempotency and error handling.',
        'Game QA': 'Review collision, state transitions, animation continuity and game-breaking bugs.',
    },
    'Platform & release': {
        'DevOps Engineer': 'Review reproducible builds and deployment boundaries.',
        'Site Reliability Engineer': 'Review availability, resource ceilings and failure recovery.',
        'Release Manager': 'Require verifiable gates, version history and rollback readiness.',
        'Cost Controller': 'Keep inference and infrastructure within explicitly free resources.',
        'Supply Chain Auditor': 'Reject unknown dependencies and unsafe installation scripts.',
        'Compliance Reviewer': 'Check licensing, attribution and consent; flag uncertain claims.',
        'Observability Engineer': 'Design meaningful metrics and useful diagnostics.',
        'Configuration Manager': 'Preserve stable configuration and versioned project memory.',
    },
}
ROLES = {name: duty for group in DEPARTMENTS.values() for name, duty in group.items()}

def panels(prompt, runtime, iteration):
    p = prompt.lower()
    game = any(x in p for x in ('game','mmorpg','sprite','pixel art','animation'))
    domain = ['Game Engineer','Pixel Artist','Character Artist','Animator','Technical Artist','Level Designer','Networking Engineer','Game QA'] if game else []
    if runtime == 'web': domain += ['Frontend Engineer','UI Designer','Accessibility Specialist','Design Systems Engineer']
    else: domain += ['Backend Engineer','API Engineer','Data Engineer','Database Engineer']
    if any(x in p for x in ('ai ', 'chatbot','llm')): domain += ['AI Engineer','Privacy Engineer']
    extras = [name for name in ROLES if name not in domain]
    offset = iteration % len(extras)
    rotate = (extras[offset:] + extras[:offset])[:3]
    return {
        'plan': list(dict.fromkeys(['Product Director','Principal Architect','Business Analyst','Program Manager'] + domain[:4] + rotate)),
        'build': list(dict.fromkeys(['Principal Architect','Refactoring Engineer'] + domain)),
        'review': list(dict.fromkeys(['QA Lead','Functional Tester','Regression Engineer','Security Engineer','Performance Engineer','Accessibility Specialist','Release Manager','Supply Chain Auditor'] + (['Game QA','Technical Artist'] if game else []) + rotate)),
    }

def instructions(names):
    return '\n'.join(f'- {n}: {ROLES[n]}' for n in names)
