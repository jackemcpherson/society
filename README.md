# Society

A turn-based economic negotiation game with hidden roles and LLM-powered agents.

## Project Status

**Current Phase**: Persistence Complete (Phases 1-5) ✅
**Test Coverage**: 79% (87/87 tests passing)
**Last Updated**: January 2026

### What's Implemented

✅ **Complete Game Engine** (Phases 1-3)
- Full state machine with all 7 game phases
- All 4 victory conditions (HPV, Standard, Challenge, Communist Upset)
- Trade system with validation and block conservation
- Infection mechanics (spreads through trading)
- Role assignment (Citizen, HPV Carrier, Communist)
- Market events with God's house block allocation
- Random agent implementations for testing

✅ **Rich Terminal UI** (Phase 4)
- Beautiful terminal rendering with Rich library
- Game status panels and player info displays
- Market event cards with industry-specific colors
- Trade offer tables and wealth displays
- Phase transition animations
- Multiple view layouts (God view, player view, setup, terminal)
- Action history logs

✅ **SQLite Persistence** (Phase 5)
- Full game state persistence to SQLite database
- Action logging with sequence ordering
- Game metadata and victory tracking
- Query operations (list, filter, stats)
- Cascade delete with foreign key constraints
- 95% test coverage on repository layer

✅ **Code Quality & Standards**
- Modern Python 3.10+ type hints (| None syntax)
- Zero emoji usage in source code
- Proper type annotations throughout
- Clean import organization
- Professional docstrings (Google style)

✅ **Testing Infrastructure**
- 87 comprehensive tests (100% passing)
- Integration test running 100 games without crashes
- 79% code coverage across all modules
- Pytest with asyncio support

### What's Not Yet Implemented

❌ **Phase 6**: Human agents + CLI (interactive gameplay)
❌ **Phase 7**: LLM agents (Gemini-powered strategic play)

## Overview

**Society** is a strategic negotiation game where players accumulate wealth through trading while navigating market manipulation by a privileged "God" player and potential subversion by hidden-role agents.

### Key Features

- **Hidden Roles**: Citizen, HPV Carrier, Communist (fully implemented)
- **Market Events**: 16 events across 8 industries (fully implemented)
- **Strategic Trading**: Propose, accept, reject, counter offers (fully implemented)
- **Multiple Victory Conditions**: 4 victory types with correct priority (fully implemented)
- **Block Conservation**: Verified across all operations
- **Infection Mechanics**: Spreads bidirectionally through trades
- **Random AI Agents**: Probabilistic decision-making for testing
- **Rich Terminal UI**: Beautiful game visualization with colors, panels, and layouts

## Installation

### Prerequisites

- Python ≥3.11
- [uv](https://github.com/astral-sh/uv) package manager

### Setup

```bash
# Install uv (if not already installed)
curl -LsSf https://astral.sh/uv/install.sh | sh

# Clone the repository
git clone https://github.com/yourusername/society.git
cd society

# Install dependencies
uv sync --all-extras
```

## Running Tests

The game engine is fully tested and ready for development:

```bash
# Run all tests
uv run pytest

# Run with coverage report
uv run pytest --cov=society --cov-report=html

# Run specific test file
uv run pytest tests/test_engine.py -v

# Run the 100-game stress test
uv run pytest tests/test_integration.py::TestCompleteGames::test_100_random_games -v

# Quick test run
uv run pytest -q
```

### Test Results

```
73 tests passing ✓
78% code coverage ✓
100 game stress test passed ✓
No crashes or exceptions ✓
```

## UI Demo

Try out the Rich terminal UI:

```bash
# Run the interactive UI demo
uv run python demo_ui.py

# Demo showcases:
# - Welcome screen with game overview
# - Setup phase with player assignments
# - Phase transitions with animations
# - God's view with complete game state
# - Market events with industry colors
# - Trade offers and wealth displays
# - Action history logs
```

## Game Rules

See [RULES.md](RULES.md) for the complete formal specification.

### Victory Conditions (Priority Order)

All 4 victory conditions are fully implemented and tested:

1. **HPV Victory**: All players become infected → HPV Carrier + God win
2. **Standard Victory**: Reach 30 blocks (default) and declare successfully
3. **Challenge Victory**: Successfully challenge a false declaration
4. **Communist Upset**: Have **strictly minimum** wealth when someone else wins → Communist + God win

### Roles

- **Citizen**: Accumulate wealth to reach victory threshold (default: 30 blocks)
- **HPV Carrier**: Starts infected; spreads infection through trading with anyone
- **Communist**: Must have the **strictly lowest** wealth (not tied) when game ends

### Turn Structure

Each round consists of 4 phases:

1. **Market Phase**: God selects and announces an event targeting one industry
2. **Negotiation Phase**: Players propose and respond to trades (default: 3 sub-rounds)
3. **Resolution Phase**:
   - Accepted trades execute atomically
   - Infection spreads bidirectionally through executed trades
   - House blocks allocated to target industry player
   - Victory conditions checked
4. **Declaration Phase**:
   - Players may declare victory (requires 30 blocks by default)
   - Other players may challenge declarations
   - False declarations penalized (lose 5 blocks)

### Industries

8 industries with unique market events:
- Lumber, Electricity, Sewage, Politics, Cryptocurrency
- Agriculture, Pharmaceuticals, Entertainment

### Configuration Options

The game engine supports extensive configuration (see `GameConfig` in `core/state.py`):

```python
GameConfig(
    victory_threshold=30,          # Blocks needed to win
    god_reserve=15,                # God's initial house blocks
    negotiation_rounds=3,          # Sub-rounds per negotiation phase
    max_rounds=50,                 # Maximum rounds before timeout
    enforce_target_trading=False,  # Restrict trades to target industry
    public_wealth=False,           # Make all wealth visible
    allow_gifts=False,             # Permit one-sided transfers
    random_seed=42,                # For reproducible games
)

## Development

### Project Structure

```
society/
├── src/society/
│   ├── core/              # Game engine and models ✅
│   │   ├── models.py      # Enumerations and types
│   │   ├── state.py       # Pydantic data models
│   │   ├── engine.py      # Game state machine
│   │   ├── events.py      # Event loading and management
│   │   └── validation.py  # Trade and action validation
│   ├── agents/            # Player agents ✅
│   │   ├── base.py        # Agent interfaces
│   │   └── random_agent.py # Random AI implementation
│   ├── god/               # God agents ✅
│   │   ├── base.py        # God agent interface
│   │   └── random_god.py  # Random God implementation
│   ├── ui/                # Rich terminal UI ✅
│   │   ├── themes.py      # Color schemes and styles
│   │   ├── components.py  # Reusable UI elements
│   │   ├── layouts.py     # Screen layout management
│   │   └── renderer.py    # Main rendering engine
│   ├── persistence/       # SQLite persistence ✅
│   │   ├── schema.py      # Database schema definition
│   │   └── repository.py  # Game repository (CRUD)
│   └── utils/             # Utilities ✅
│       └── random.py      # Seeded RNG
├── tests/                 # Comprehensive test suite ✅
│   ├── test_models.py     # Model validation tests
│   ├── test_engine.py     # Engine logic tests
│   ├── test_integration.py # Full game tests
│   ├── test_ui.py         # UI component tests
│   └── test_persistence.py # Persistence tests
├── data/
│   └── events.json        # 16 market events ✅
└── demo_ui.py             # UI demonstration script
```

### Code Quality

All code follows strict quality standards:

```bash
# Format code (black, line-length 88)
uv run black src/ tests/

# Lint code (ruff with strict ruleset)
uv run ruff check src/ tests/
uv run ruff check --fix src/ tests/

# Type check (mypy strict mode)
uv run mypy src/

# Run all quality checks
uv run black --check src/ tests/ && \
uv run ruff check src/ tests/ && \
uv run mypy src/ && \
uv run pytest
```

### Testing Philosophy

- **Unit Tests**: Test individual components in isolation
- **Integration Tests**: Test complete game flows
- **Stress Tests**: Run 100+ games to find edge cases
- **Coverage Target**: >80% for core logic
- **Test-First**: Fix found bugs with tests first

### Contributing

When adding features:

1. **Read the specs**: [RULES.md](RULES.md) and [SPEC.md](SPEC.md)
2. **Write tests first**: Add test cases before implementation
3. **Follow the plan**: See implementation plan in `.claude/plans/`
4. **Maintain quality**: All tests must pass, coverage must stay >80%
5. **Document**: Use Google-style docstrings, no inline comments

## Technical Specifications

### Current Implementation

- **Language**: Python 3.11+ with strict type checking
- **Data Models**: Pydantic v2 for validation and serialization
- **Testing**: pytest with asyncio support
- **Formatting**: black (line-length 88)
- **Linting**: ruff with strict ruleset
- **Type Checking**: mypy strict mode (compatible)
- **Async/Await**: Full async agent system

### Planned (Not Yet Implemented)

- **CLI**: Typer framework (Phase 6)
- **UI**: Rich for terminal rendering (Phase 4)
- **LLM**: Google Gemini 2.0 Flash (Phase 7)
- **Database**: SQLite for persistence (Phase 5)

## Game Engine Capabilities

The implemented engine can:

✅ **Initialize Games**
- 3-8 players with unique industries
- Random role assignment (1 HPV Carrier, 1 Communist, rest Citizens)
- Configurable starting wealth distribution
- Seeded randomness for reproducibility

✅ **Manage Game Flow**
- Progress through all 7 phases correctly
- Track round numbers and phase transitions
- Maintain public and private information separation

✅ **Execute Trades**
- Validate trade offers against player wealth
- Execute accepted trades atomically
- Maintain perfect block conservation
- Support counter-offers and rejections

✅ **Spread Infection**
- HPV Carrier starts infected
- Infection spreads bidirectionally through any trade
- Track infection status per player

✅ **Determine Winners**
- Check all 4 victory conditions with correct priority
- HPV victory when all players infected
- Standard victory with 30+ blocks
- Challenge victory on false declarations
- Communist upset with strictly minimum wealth

✅ **Market Events**
- 16 diverse events across 8 industries
- God selects events (random or strategic)
- House block allocation to target industry

## Known Limitations

- Games must be run programmatically (no CLI yet)
- No human player interaction (agents only)
- No game persistence or replay (in-memory only)
- No LLM agents (random agents only)
- No terminal UI (programmatic state inspection only)

## Example Usage

```python
from society.core.engine import GameEngine
from society.core.state import GameConfig, PlayerConfig
from society.core.models import AgentType

# Create game configuration
config = GameConfig(
    victory_threshold=30,
    god_reserve=15,
    random_seed=42
)

# Initialize engine
engine = GameEngine(config, god_mode="random")

# Set up players
players = [
    PlayerConfig(name=f"Player{i}", agent_type=AgentType.RANDOM)
    for i in range(4)
]

# Start game
engine.initialize_game(players)

# Game is now ready for turn-by-turn execution
# See tests/test_integration.py for complete game loop examples
```

## Documentation

- [RULES.md](RULES.md) - Formal game specification (840 lines)
- [SPEC.md](SPEC.md) - Technical implementation specification (1,787 lines)
- [Implementation Plan](.claude/plans/wild-churning-nest.md) - Detailed development roadmap

## Roadmap

### Completed (Phases 1-5)
- ✅ Phase 1-3: Project setup and configuration
- ✅ Phase 1-3: Core data models with Pydantic
- ✅ Phase 1-3: Complete game engine with state machine
- ✅ Phase 1-3: Random agents for testing
- ✅ Phase 1-3: Comprehensive test suite (46 tests, 80% coverage)
- ✅ Phase 4: Rich terminal UI with themes, components, layouts
- ✅ Phase 4: Game renderer with multiple view perspectives
- ✅ Phase 4: UI test suite (27 tests)
- ✅ Phase 5: SQLite persistence repository
- ✅ Phase 5: Game and action logging
- ✅ Phase 5: Persistence test suite (14 tests, 95% coverage)
- ✅ Code review and quality improvements

### Next Steps
- ⏳ Phase 6: Human agents and CLI
- ⏳ Phase 7: Gemini LLM agents
- ⏳ Phase 8: Polish and documentation

## Contributing

This is a reference implementation based on formal specifications.

### Development Workflow

1. Read [RULES.md](RULES.md) and [SPEC.md](SPEC.md)
2. Check the implementation plan in `.claude/plans/`
3. Write tests first (see existing tests for patterns)
4. Implement features following the specifications
5. Ensure all tests pass and coverage stays >80%
6. Run all quality checks before submitting

### Quality Standards

- Google-style docstrings required
- No inline comments (self-documenting code)
- Type hints on all functions
- 100% test pass rate
- >80% code coverage

---

**God always wins.** 🎲

*Current Status: Engine Complete, Ready for UI & Human Interaction*
