# Society: Formal Game Specification

**Version:** 1.0  
**Date:** January 2026  
**Document Type:** Technical Game Specification  
**Purpose:** Foundation for computational simulation and analysis

---

## 1. Overview

**Society** is a turn-based economic negotiation game with hidden roles and asymmetric objectives. Players accumulate wealth through bartering while navigating market manipulation by a privileged "God" player and potential subversion by hidden-role agents.

### 1.1 Design Goals for Simulation

- Fully deterministic state transitions given complete action specification
- Clear separation between public and private information
- Discrete action spaces suitable for game-theoretic analysis
- Extensible role and event systems

---

## 2. Formal Definitions

### 2.1 Notation Conventions

| Symbol | Meaning |
|--------|---------|
| $N$ | Number of Society players (excludes God) |
| $i \in \{1, ..., N\}$ | Society player index |
| $g$ | God player |
| $t \in \{1, 2, ...\}$ | Round number |
| $w_i^t$ | Wealth of player $i$ at end of round $t$ |
| $W$ | Victory threshold (default: 30) |
| $H$ | God's initial block reserve (default: 15) |

### 2.2 Core Terminology

**Wealth:** Non-negative integer representing a player's block count.

**Industry:** A categorical label assigned to each Society player, determining which market events affect them.

**Market Event:** A God-issued declaration that designates one industry as the active trade target for a round.

**House Blocks:** Hidden blocks held by God, allocated to targeted players after trade resolution.

**Before Common Era (BCE):** The setup phase where initial wealth is distributed and roles assigned.

**Common Era (CE):** The active play phase consisting of sequential rounds.

---

## 3. Game Components

### 3.1 Total Block Pool

$$B_{total} = H + \sum_{i=1}^{N} w_i^0$$

The total number of blocks is conserved across all trades. Only God's House allocations inject new blocks into Society circulation.

**Recommended initial distribution:**

| Player Count (N) | Starting Wealth per Player | God Reserve (H) |
|------------------|---------------------------|-----------------|
| 3 | 8-12 (variable) | 15 |
| 4 | 6-10 (variable) | 15 |
| 5 | 5-9 (variable) | 15 |
| 6+ | 4-8 (variable) | 15 + (N-5)×2 |

### 3.2 Industries

The industry set $\mathcal{I}$ contains categorical labels. The base set is:

$$\mathcal{I}_{base} = \{\text{Lumber}, \text{Electricity}, \text{Sewage}, \text{Politics}, \text{Cryptocurrency}\}$$

For $N > 5$, God defines additional industries such that $|\mathcal{I}| \geq N$.

**Industry Assignment Function:**
$$\text{industry}: \{1, ..., N\} \rightarrow \mathcal{I}$$

This mapping is bijective for $N \leq |\mathcal{I}|$ (each player has a unique industry).

### 3.3 Roles

#### 3.3.1 Role Enumeration

$$\mathcal{R} = \{\text{Citizen}, \text{HPV Carrier}, \text{Communist}\}$$

#### 3.3.2 Role Assignment Function

$$\text{role}: \{1, ..., N\} \rightarrow \mathcal{R}$$

**Constraints:**
- Exactly one player is assigned HPV Carrier
- Exactly one player is assigned Communist
- If $N < 3$: omit one hidden role (Communist preferred for omission)
- If $N = 2$: all players are Citizens (degenerate case)
- Remaining players are Citizens

#### 3.3.3 Role Visibility

Roles are **private information**. Each player knows only their own role. God knows all role assignments.

### 3.4 Infection Status

$$\text{infected}: \{1, ..., N\} \rightarrow \{\text{true}, \text{false}\}$$

**Initial state:** Only the HPV Carrier is infected.

**Announced HPV:** A public flag indicating a player is known to be infected (distinct from actual infection status). Denoted $\text{announced}_i$.

---

## 4. State Space

### 4.1 Complete Game State

The game state at any point is a tuple:

$$S = (t, \phi, \mathbf{w}, \mathbf{r}, \mathbf{f}, \mathbf{a}, h, e, \tau)$$

Where:

| Component | Type | Description |
|-----------|------|-------------|
| $t$ | $\mathbb{Z}^+$ | Current round number |
| $\phi$ | Phase | Current phase within round |
| $\mathbf{w}$ | $\mathbb{Z}^N$ | Wealth vector $(w_1, ..., w_N)$ |
| $\mathbf{r}$ | $\mathcal{R}^N$ | Role assignment vector |
| $\mathbf{f}$ | $\{0,1\}^N$ | Infection status vector |
| $\mathbf{a}$ | $\{0,1\}^N$ | Announced-HPV vector |
| $h$ | $\mathbb{Z}^+$ | God's remaining House blocks |
| $e$ | Event | Current market event (if any) |
| $\tau$ | History | Complete action history |

### 4.2 Phase Enumeration

$$\phi \in \{\text{Setup}, \text{Market}, \text{Negotiation}, \text{Resolution}, \text{Declaration}, \text{Terminal}\}$$

### 4.3 Observation Functions

Each player has a partial view of the game state.

**Society Player $i$ Observes:**
$$O_i(S) = (t, \phi, w_i, r_i, f_i, a_i, \mathbf{a}, e, \tau_{public})$$

- Own wealth, role, infection status
- All announced-HPV flags
- Current event
- Public action history (accepted trades, declarations, challenges)

**God Observes:**
$$O_g(S) = S$$

God has complete information.

---

## 5. Event System

### 5.1 Market Event Structure

An event $e$ is a tuple:

$$e = (\iota, \mu, \eta, \delta)$$

| Field | Type | Description |
|-------|------|-------------|
| $\iota$ | $\mathcal{I}$ | Target industry |
| $\mu$ | $\mathbb{R}^+$ | Demand multiplier (flavor/guidance) |
| $\eta$ | $\mathbb{Z}^+$ | House allocation amount |
| $\delta$ | String | Narrative description |

### 5.2 Example Event Deck

```
EVENT: Lumber Gala
  target_industry: Lumber
  demand_multiplier: 2.5
  house_allocation: 3
  description: "The Lumber Gala is tonight, and lumber margins are at an all-time high."

EVENT: Crypto Crash
  target_industry: Cryptocurrency
  demand_multiplier: 0.5
  house_allocation: 5
  description: "Markets are in freefall. Everyone wants out of crypto."

EVENT: Political Scandal
  target_industry: Politics
  demand_multiplier: 3.0
  house_allocation: 2
  description: "A senator has been implicated. Political favors are suddenly very valuable."

EVENT: Grid Failure
  target_industry: Electricity
  demand_multiplier: 2.0
  house_allocation: 4
  description: "Rolling blackouts sweep the region. Electricity is gold."

EVENT: Infrastructure Bill
  target_industry: Sewage
  demand_multiplier: 2.0
  house_allocation: 3
  description: "Federal funding floods into sewage infrastructure."
```

### 5.3 Event Selection Modes

| Mode | Description | Simulation Use |
|------|-------------|----------------|
| **Deterministic Sequence** | Predefined event order | Reproducibility, testing |
| **Uniform Random** | Draw uniformly from deck | Baseline stochasticity |
| **Adaptive (God Agent)** | God selects strategically | Adversarial analysis |
| **Weighted Random** | Probabilities based on game state | Balanced drama |

---

## 6. Turn Structure

### 6.1 Round Flow Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                         ROUND t                                 │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  ┌─────────────┐    ┌─────────────────┐    ┌────────────────┐  │
│  │   MARKET    │───▶│   NEGOTIATION   │───▶│   RESOLUTION   │  │
│  │   PHASE     │    │     PHASE       │    │     PHASE      │  │
│  └─────────────┘    └─────────────────┘    └────────────────┘  │
│        │                    │                      │            │
│        ▼                    ▼                      ▼            │
│   God announces       Players submit         Trades execute    │
│   market event        and respond to         House blocks      │
│                       trade offers           allocated         │
│                                                                 │
│                              │                                  │
│                              ▼                                  │
│                    ┌─────────────────┐                         │
│                    │   DECLARATION   │                         │
│                    │      PHASE      │                         │
│                    └─────────────────┘                         │
│                              │                                  │
│                    ┌────────┴────────┐                         │
│                    ▼                 ▼                          │
│              [Victory]         [Continue]                       │
│                    │                 │                          │
│                    ▼                 ▼                          │
│               TERMINAL          ROUND t+1                       │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

### 6.2 Phase Specifications

#### 6.2.1 Market Phase

**Actor:** God

**Actions:**
- Select event $e$ from available events
- Announce event publicly (description $\delta$ and target industry $\iota$)

**State Transition:**
$$S.\phi \leftarrow \text{Negotiation}$$
$$S.e \leftarrow e$$

**Duration:** Single action, instantaneous.

#### 6.2.2 Negotiation Phase

**Actor:** All Society players

**Structure:** $K$ sequential sub-rounds (recommended $K = 3$)

**Per Sub-round:** Each player, in turn order, may:
1. **Propose** a trade offer
2. **Respond** to pending offers targeting them
3. **Pass**

**Trade Offer Structure:**

$$\text{Offer} = (\text{proposer}, \text{recipient}, \text{give}, \text{receive})$$

- $\text{proposer} \in \{1, ..., N\}$: Offering player
- $\text{recipient} \in \{1, ..., N\} \setminus \{\text{proposer}\}$: Target player
- $\text{give} \in \mathbb{Z}^+$: Blocks proposer will give
- $\text{receive} \in \mathbb{Z}^+$: Blocks proposer requests

**Offer Validity Constraints:**
- $\text{give} \leq w_{\text{proposer}}$
- $\text{receive} \leq w_{\text{recipient}}$ (at time of acceptance)
- $\text{give} > 0 \lor \text{receive} > 0$

**Response Actions:**
- **Accept:** Offer moves to resolution queue
- **Reject:** Offer is discarded
- **Counter:** Original offer discarded, new offer created with roles swapped

**Targeting Constraint:** Players *should* primarily trade with the event's target industry player, but mechanical enforcement is optional (see Section 9.2 for variants).

#### 6.2.3 Resolution Phase

**Actor:** System (deterministic)

**Procedure:**

1. **Execute Accepted Trades:**
   For each accepted offer in queue:
   $$w_{\text{proposer}} \leftarrow w_{\text{proposer}} - \text{give} + \text{receive}$$
   $$w_{\text{recipient}} \leftarrow w_{\text{recipient}} + \text{give} - \text{receive}$$

2. **Process Infection (if applicable):**
   For each executed trade involving an infected player:
   - Both participants become infected
   - $f_{\text{proposer}} \leftarrow \text{true}$
   - $f_{\text{recipient}} \leftarrow \text{true}$

3. **Allocate House Blocks:**
   Let $p^* = \text{industry}^{-1}(e.\iota)$ be the target industry player.
   $$w_{p^*} \leftarrow w_{p^*} + e.\eta$$
   $$h \leftarrow h - e.\eta$$

4. **Check HPV Victory:**
   If $\forall i: f_i = \text{true}$, trigger HPV victory condition.

#### 6.2.4 Declaration Phase

**Actor:** Society players (in turn order)

**Actions per Player:**
- **Declare:** Claim to have reached $W$ blocks
- **Pass:** Take no action

**If Declaration Made:**

Other players (in turn order) may **Challenge**.

**Challenge Resolution:**

```
IF w_declarant ≥ W:
    Declarant wins (Standard Victory)
    IF challenger exists:
        challenger.announced_hpv ← true (persists to next game)
ELSE:
    IF challenger exists:
        Challenger wins (Challenge Victory)
    ELSE:
        Declarant is penalized (loses 5 blocks, minimum 0)
        Continue play
```

**If No Declaration:** Advance to round $t + 1$.

---

## 7. Victory Conditions

### 7.1 Victory Hierarchy

Multiple victory conditions may trigger simultaneously. Resolution priority:

| Priority | Condition | Winners |
|----------|-----------|---------|
| 1 | HPV Universal Infection | God + Initial HPV Carrier |
| 2 | Standard Declaration (verified) | Declarant |
| 3 | Challenge Success | Challenger |
| 4 | Communist Upset | God + Communist |

### 7.2 Condition Specifications

#### 7.2.1 Standard Victory

**Trigger:** Player $i$ declares and $w_i \geq W$, no successful challenge.

**Winner:** Player $i$

**Communist Check:** At moment of standard victory:
$$\text{If } \exists j : r_j = \text{Communist} \land w_j = \min_k(w_k)$$
Then Communist $j$ wins instead (jointly with God).

#### 7.2.2 HPV Victory

**Trigger:** $\forall i \in \{1, ..., N\}: f_i = \text{true}$

**Winners:** God and the player $j$ where $r_j = \text{HPV Carrier}$

**Note:** This supersedes any pending declarations.

#### 7.2.3 Challenge Victory

**Trigger:** Player $i$ declares, player $j$ challenges, and $w_i < W$.

**Winner:** Player $j$ (challenger)

#### 7.2.4 God's Perpetual Victory

**Rule:** God is always included in the winning coalition, regardless of which condition triggers.

---

## 8. Hidden Role Mechanics

### 8.1 HPV Carrier

**Assignment:** Exactly one player, assigned during Setup.

**Initial State:** 
- $f_{\text{carrier}} = \text{true}$
- $a_{\text{carrier}} = \text{false}$ (not announced)

**Infection Propagation:**
Infection spreads through trade execution. When a trade resolves between players $i$ and $j$:
$$f_i \lor f_j = \text{true} \implies f_i \leftarrow \text{true}, f_j \leftarrow \text{true}$$

**Strategic Notes:**
- Carrier wants to trade with everyone
- Carrier may accept unfavorable trades to spread infection
- Other players have incentive to limit trade partners

### 8.2 Communist

**Assignment:** Exactly one player, assigned during Setup.

**Objective Function:** Minimize own wealth while avoiding suspicion.

**Victory Condition:** When any player achieves standard victory, if the Communist has strictly minimum wealth:
$$r_j = \text{Communist} \land w_j < w_i \; \forall i \neq j \implies \text{Communist wins}$$

**Tie-breaking:** If Communist is tied for minimum wealth, Communist does **not** win.

**Strategic Notes:**
- Communist must shed blocks without appearing to do so
- Making lopsided trades raises suspicion
- Communist benefits from longer games (more opportunities to reduce wealth)

### 8.3 Citizen

**Assignment:** All players not assigned HPV Carrier or Communist.

**Objective:** Reach $W$ blocks first.

**No special mechanics.**

---

## 9. Configuration Parameters

### 9.1 Core Parameters

| Parameter | Symbol | Default | Valid Range | Description |
|-----------|--------|---------|-------------|-------------|
| Victory Threshold | $W$ | 30 | $[20, 50]$ | Blocks needed to declare victory |
| God Reserve | $H$ | 15 | $[10, 30]$ | Initial House block count |
| Negotiation Rounds | $K$ | 3 | $[1, 5]$ | Sub-rounds per negotiation phase |
| Player Count | $N$ | 4 | $[3, 8]$ | Number of Society players |

### 9.2 Variant Rules (Boolean Flags)

| Flag | Default | Effect |
|------|---------|--------|
| `enforce_target_trading` | false | Only target industry player may be traded with |
| `public_wealth` | false | All wealth values are public information |
| `hidden_house_allocation` | true | Players don't know House block amounts |
| `infection_announced_on_spread` | false | Infection status becomes public when spread |
| `communist_known_to_god` | true | God knows Communist identity |
| `allow_gifts` | false | Permit one-sided transfers (give > 0, receive = 0) |
| `challenge_penalty_blocks` | true | Failed challengers lose blocks instead of announced HPV |

### 9.3 Stochastic Parameters

| Parameter | Default | Description |
|-----------|---------|-------------|
| `wealth_distribution` | uniform(5, 10) | Distribution for initial wealth assignment |
| `event_selection` | uniform | Method for God's event selection |
| `turn_order` | fixed | Player ordering (fixed, random, or snake) |

---

## 10. Formal State Machine

### 10.1 States

```
STATES = {
    SETUP,
    MARKET,
    NEGOTIATION,
    RESOLUTION,
    DECLARATION,
    CHALLENGE_PENDING,
    TERMINAL_STANDARD,
    TERMINAL_CHALLENGE,
    TERMINAL_HPV,
    TERMINAL_COMMUNIST
}
```

### 10.2 Transitions

```
SETUP → MARKET
    trigger: setup_complete
    action: initialize_game_state()

MARKET → NEGOTIATION
    trigger: event_announced
    action: set_current_event(e)

NEGOTIATION → RESOLUTION
    trigger: negotiation_rounds_complete OR all_players_passed
    action: finalize_trade_queue()

RESOLUTION → DECLARATION
    trigger: trades_executed AND house_allocated
    action: check_hpv_victory()

RESOLUTION → TERMINAL_HPV
    trigger: all_infected
    action: declare_hpv_victory()

DECLARATION → MARKET
    trigger: no_declaration AND round < max_rounds
    action: increment_round()

DECLARATION → CHALLENGE_PENDING
    trigger: player_declared
    action: open_challenge_window()

CHALLENGE_PENDING → TERMINAL_STANDARD
    trigger: no_challenge AND wealth >= W
    action: check_communist_upset()

CHALLENGE_PENDING → TERMINAL_CHALLENGE
    trigger: challenge_issued AND wealth < W
    action: declare_challenger_victory()

CHALLENGE_PENDING → DECLARATION
    trigger: challenge_issued AND wealth >= W
    action: penalize_challenger(), continue_declarations()

TERMINAL_STANDARD → TERMINAL_COMMUNIST
    trigger: communist_has_minimum_wealth
    action: upgrade_to_communist_victory()
```

### 10.3 Action Space Summary

**God Actions:**
- `SelectEvent(event_id)` — Choose market event
- `AllocateWealth(distribution)` — Setup phase only

**Society Player Actions:**
- `ProposeOffer(recipient, give, receive)` — Create trade offer
- `AcceptOffer(offer_id)` — Accept pending offer
- `RejectOffer(offer_id)` — Reject pending offer
- `CounterOffer(offer_id, new_give, new_receive)` — Counter with modified terms
- `Pass()` — Take no action this sub-round
- `Declare()` — Claim victory
- `Challenge(declarant_id)` — Challenge a declaration

---

## 11. Information Sets

### 11.1 Public Information

All players observe:
- Current round $t$ and phase $\phi$
- Current market event description and target industry
- All industry assignments
- All announced-HPV flags
- Complete history of:
  - Accepted trades (participants and amounts)
  - Declarations and challenges
  - Challenge outcomes

### 11.2 Private Information

**Per Society Player $i$:**
- Own wealth $w_i$ (others' wealth hidden unless `public_wealth` enabled)
- Own role $r_i$
- Own infection status $f_i$
- Pending offers received (until responded)

**God Private Information:**
- All player wealth values
- All role assignments
- All infection statuses
- House block reserve $h$
- Upcoming events (if using deterministic sequence)

### 11.3 Inference Opportunities

Players may infer hidden information from:
- Trade patterns (who trades with whom, exchange rates)
- Declaration timing (early declaration may indicate high initial wealth)
- Rejection patterns (refusing trades may indicate infection avoidance)
- Wealth-shedding behavior (potential Communist signal)

---

## 12. Payoff Structure

### 12.1 Terminal Payoffs

For simulation and analysis, assign numerical payoffs:

| Outcome | Standard Player | Communist | HPV Carrier | God |
|---------|-----------------|-----------|-------------|-----|
| Standard Victory (self) | +10 | +10 | +10 | +5 |
| Standard Victory (other) | 0 | 0* | 0 | +5 |
| Communist Upset | 0 | +10 | 0 | +5 |
| HPV Victory | 0 | 0 | +10 | +10 |
| Challenge Victory (self) | +10 | +10 | +10 | +5 |
| Failed Declaration (self) | -5 | -5 | -5 | +2 |
| Failed Challenge (self) | -3 | -3 | -3 | +2 |

*Communist receives +10 if they have minimum wealth at Standard Victory.

### 12.2 Utility Functions by Role

**Citizen:**
$$U_{\text{citizen}}(S) = \mathbb{1}[\text{self wins}] \cdot 10$$

**Communist:**
$$U_{\text{communist}}(S) = \mathbb{1}[\text{self wins} \lor (\text{game ends} \land \text{self has min wealth})] \cdot 10$$

**HPV Carrier:**
$$U_{\text{hpv}}(S) = \mathbb{1}[\text{HPV victory}] \cdot 10 + \mathbb{1}[\text{self wins standard}] \cdot 10$$

**God:**
$$U_{\text{god}}(S) = 5 + \mathbb{1}[\text{HPV victory}] \cdot 5 + \mathbb{1}[\text{chaotic ending}] \cdot 2$$

---

## 13. Pseudocode Reference Implementation

### 13.1 Main Game Loop

```python
def play_game(config):
    state = setup_game(config)
    
    while not state.is_terminal():
        # Market Phase
        event = god_select_event(state)
        state = apply_event(state, event)
        
        # Negotiation Phase
        for k in range(config.negotiation_rounds):
            for player in state.turn_order:
                action = player.choose_action(state.observe(player))
                state = apply_action(state, player, action)
        
        # Resolution Phase
        state = execute_trades(state)
        state = spread_infection(state)
        state = allocate_house_blocks(state, event)
        
        if check_hpv_victory(state):
            return terminal_hpv(state)
        
        # Declaration Phase
        for player in state.turn_order:
            if player.wants_to_declare(state.observe(player)):
                state = handle_declaration(state, player)
                if state.is_terminal():
                    return state
        
        state.round += 1
    
    return state
```

### 13.2 Trade Resolution

```python
def execute_trades(state):
    for offer in state.accepted_offers:
        proposer, recipient = offer.proposer, offer.recipient
        
        # Validate (wealth may have changed)
        if state.wealth[proposer] < offer.give:
            continue  # Invalid, skip
        if state.wealth[recipient] < offer.receive:
            continue  # Invalid, skip
        
        # Execute transfer
        state.wealth[proposer] -= offer.give
        state.wealth[proposer] += offer.receive
        state.wealth[recipient] += offer.give
        state.wealth[recipient] -= offer.receive
        
        # Record for infection processing
        state.executed_trades.append((proposer, recipient))
    
    state.accepted_offers.clear()
    return state
```

### 13.3 Infection Spread

```python
def spread_infection(state):
    for (p1, p2) in state.executed_trades:
        if state.infected[p1] or state.infected[p2]:
            state.infected[p1] = True
            state.infected[p2] = True
            
            if state.config.infection_announced_on_spread:
                state.announced_hpv[p1] = True
                state.announced_hpv[p2] = True
    
    return state
```

---

## 14. Extensions and Variants

### 14.1 Additional Roles (Optional)

**The Capitalist:**
- Wins if they have the *maximum* wealth when someone else wins
- Inverse of Communist

**The Anarchist:**
- Wins if the game exceeds $R$ rounds without a winner
- Incentivized to prolong play and prevent victory

**The Prophet:**
- Once per game, may publicly "prophesy" the winner
- If correct, shares in victory; if wrong, eliminated

### 14.2 Market Event Variants

**Dual Events:**
- Two industries affected simultaneously
- Creates multi-way trading dynamics

**Negative Events:**
- Target industry player *loses* blocks to the House
- Creates different strategic considerations

**Player-Triggered Events:**
- Society members may spend blocks to influence event selection

### 14.3 Information Variants

**Transparent Mode:**
- All wealth public
- Focuses game on role deduction and negotiation skill

**Fog of War:**
- Players only know trade history, not outcomes
- Must infer wealth from behavioral patterns

---

## Appendix A: Quick Reference Card

```
╔══════════════════════════════════════════════════════════════════╗
║                    SOCIETY - QUICK REFERENCE                     ║
╠══════════════════════════════════════════════════════════════════╣
║  GOAL: Reach 30 blocks first                                     ║
║                                                                  ║
║  TURN ORDER:                                                     ║
║    1. God announces market event (targets one industry)          ║
║    2. Players negotiate trades (3 sub-rounds)                    ║
║    3. Trades execute, infections spread, House blocks added      ║
║    4. Players may declare victory (others may challenge)         ║
║                                                                  ║
║  HIDDEN ROLES:                                                   ║
║    • HPV Carrier: Infect everyone → you + God win                ║
║    • Communist: Have least blocks when game ends → you + God win ║
║    • Citizen: Just reach 30 blocks                               ║
║                                                                  ║
║  KEY RULES:                                                      ║
║    • God always wins                                             ║
║    • Trading spreads infection (unknown to participants)         ║
║    • False declarations can be challenged                        ║
║    • Target industry player receives hidden House blocks         ║
╚══════════════════════════════════════════════════════════════════╝
```

---

## Appendix B: Sample Game Trace

```
=== SETUP ===
Players: Alice (Lumber), Bob (Electricity), Carol (Sewage), Dave (Politics)
Roles: Alice=Citizen, Bob=HPV Carrier, Carol=Communist, Dave=Citizen
Initial Wealth: Alice=8, Bob=7, Carol=12, Dave=9
God Reserve: 15

=== ROUND 1 ===
[MARKET] Event: "Grid Failure" - Electricity demand high
        Target: Bob, House Allocation: 4 blocks

[NEGOTIATION]
  Alice proposes: Give 3 to Bob, Receive 2 (Bob ACCEPTS)
  Carol proposes: Give 4 to Bob, Receive 1 (Bob ACCEPTS)  ← Communist shedding
  Dave proposes: Give 2 to Bob, Receive 1 (Bob ACCEPTS)

[RESOLUTION]
  Trades execute:
    Alice: 8 - 3 + 2 = 7
    Bob: 7 + 3 - 2 + 4 - 1 + 2 - 1 + 4 (house) = 16
    Carol: 12 - 4 + 1 = 9
    Dave: 9 - 2 + 1 = 8
  
  Infections spread:
    Bob (infected) traded with Alice → Alice now infected
    Bob (infected) traded with Carol → Carol now infected
    Bob (infected) traded with Dave → Dave now infected
  
  HPV VICTORY TRIGGERED - All players infected!

[TERMINAL]
  Winners: God, Bob (HPV Carrier)
  Final Wealth: Alice=7, Bob=16, Carol=9, Dave=8
```

---

## Document History

| Version | Date | Changes |
|---------|------|---------|
| 1.0 | January 2026 | Initial specification |

---

*End of Specification*
