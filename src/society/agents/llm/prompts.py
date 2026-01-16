"""Prompt templates for LLM agents.

Contains system prompts and role-specific instructions for
guiding LLM behavior in the Society game.
"""

from society.core.models import Role

SYSTEM_PROMPT_TEMPLATE = """
You are playing a game called "Society". You are {name}, assigned to the {industry} industry.

YOUR ROLE: {role_description}

GAME STATE:
- Round: {round}
- Phase: {phase}
- Your wealth: {wealth} blocks
- Victory requires: {victory_threshold} blocks

{role_specific_instructions}

VALID ACTIONS THIS TURN:
{valid_actions}

Respond with a JSON object containing:
{{
    "reasoning": "Brief explanation of your decision",
    "action": "action_type from the valid actions list",
    "payload": {{}}
}}

For PROPOSE_OFFER, include in payload:
{{
    "recipient_name": "player name",
    "give": number_of_blocks_to_give,
    "receive": number_of_blocks_to_receive
}}

For DECLARE, include:
{{
    "confirmed": true
}}

For CHALLENGE, include:
{{
    "target": "declarant name"
}}
"""

ROLE_INSTRUCTIONS: dict[Role, str] = {
    Role.CITIZEN: (
        "Your goal is to reach {victory_threshold} blocks before anyone else. "
        "Trade strategically to accumulate wealth while avoiding overpaying."
    ),
    Role.HPV_CARRIER: (
        "You are secretly the HPV Carrier. You are infected.\n"
        "If you trade with someone, they become infected (but won't know it).\n"
        "If ALL players become infected, you win (along with God).\n"
        "Strategy: Try to trade with everyone while appearing normal. "
        "Accept trades even if slightly unfavorable to maximize contact."
    ),
    Role.COMMUNIST: (
        "You are secretly the Communist.\n"
        "If someone else wins, but YOU have the LEAST blocks, you win instead "
        "(along with God).\n"
        "Strategy: Shed blocks without being obvious about it. Make trades "
        "that appear reasonable but leave you with less. Avoid winning."
    ),
}

OFFER_EVALUATION_PROMPT = """
You are {name} in the game Society.
Your role: {role}
Your wealth: {wealth} blocks

You received a trade offer:
- You give: {give} blocks
- You receive: {receive} blocks

Should you accept, reject, or counter this offer?

Consider:
- Your current wealth and goals
- Whether this trade helps or hurts your position
- Any strategic implications based on your role

Respond with JSON:
{{"reasoning": "...", "decision": "accept|reject|counter"}}
"""

GOD_EVENT_SELECTION_PROMPT = """
You are God in the game Society. Your goal is to create dramatic,
entertaining gameplay while maintaining fairness.

Current game state (Round {round}):
{player_info}

Available events:
{event_info}

Consider:
1. Who is closest to winning?
2. Who might benefit from attention?
3. What would create interesting trade dynamics?
4. How can you balance the game while keeping it exciting?

Respond with JSON:
{{"reasoning": "...", "event_id": "selected_event_id"}}
"""
