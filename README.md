# Pokémon MCP Server
This MCP server provides Pokémon data and a battle simulation tool for LLMs via the Model Context Protocol (MCP).
It allows AI models like Claude to query Pokémon stats and simulate battles between any two Pokémon.

## Features
### Pokémon Data Resource

Fetch comprehensive Pokémon information from api:

- Base stats (HP, Attack, Defense, Special Attack, Special Defense, Speed)

- Types

- Abilities

- Available moves (with power & type)

- Evolution information

### Battle Simulation Tool

- Simulate battles between any two Pokémon

- Randomized damage per attack

- Turn-based battle log

- Winner determination

## Requirements

- Python 3.10+
- Claude Desktop app " to use LLM "
- **uv** for environment and dependency management:
  ```bash
  curl -LsSf https://astral.sh/uv/install.sh | sh
  ```
Or on Windows (PowerShell):
```bash
irm https://astral.sh/uv/install.ps1 | iex
```
## Installation

Clone the repository:
```bash
git clone https://github.com/MajedAlsarwani/Pokemon_MCP
cd into folder 
```
Install dependencies and create the virtual environment:
```bash
uv sync
```
if doesn't work use
```bash
uv add --from-requirements requirements.txt
uv sync
```
You can install this server in Claude Desktop and interact with it right away by running:
```bash
uv run mcp install server.py
```
## how resource exposes Pokémon data
LLM are trainned on all kinds of data, but with resources added on this project it gives updated info on pokemons to support LLM informations 

Examples
```
user: tell me about a pokemon?

claude: I'd be happy to tell you about a Pokémon! Let me pick Pikachu, since it's probably the most iconic one.
Pikachu is an Electric-type Pokémon and the franchise mascot. It's a small, yellow, mouse-like creature with red cheeks that store electricity, a lightning bolt-shaped tail, and pointed ears with black tips. Pikachu is known for being energetic, friendly, and fiercely loyal to trainers it trusts - though wild Pikachu can be quite cautious around humans.
Some key facts about Pikachu:

Type: Electric
Species: Mouse Pokémon
Signature Move: Thunderbolt
Evolution: Evolves from Pichu (with high friendship) and can evolve into Raichu (with a Thunder Stone)
Habitat: Forests where it lives in groups and helps charge each other's electricity
Diet: Primarily berries, with a special fondness for ketchup in the anime

Pikachu stores electricity in its cheek pouches and releases it through its tail. When multiple Pikachu gather, they can create powerful lightning storms!
```
## Battle Simulation Tool

```
user: simulate a fight

claude: Let's try a Fire vs Water classic - Arcanine vs Gyarados:
  ```
```python
Request

{
  `pokemon_1`: `Arcanine`,
  `pokemon_2`: `Gyarados`
}
Response

Winner: Gyarados

Battle Log:
Arcanine is hurt by its burn! Lost 5 HP. (HP: 85)
Arcanine is hurt by poison! Lost 10 HP. (HP: 75)
Arcanine used snarl! It dealt 59 damage. (Gyarados HP: 36)
Gyarados used facade! It dealt 74 damage. (Arcanine HP: 1)
Arcanine is hurt by its burn! Lost 1 HP. (HP: 0)
Arcanine is hurt by poison! Lost 1 HP. (HP: -1)
```
```
Now that was a much more interesting battle! This one had multiple turns and status effects:
Arcanine started the battle already afflicted with both burn and poison status conditions, which steadily drained its HP each turn. Despite this, Arcanine managed to deal 59 damage to Gyarados with Snarl (a Dark-type move).
Gyarados responded with Facade, which is particularly devastating - this Normal-type move doubles in power when the user's opponent has a status condition, dealing 74 damage and leaving Arcanine with just 1 HP.
Finally, the status effects finished Arcanine off as both burn and poison damage ticked at the end of the turn.

Pikachu stores electricity in its cheek pouches and releases it through its tail. When multiple Pikachu gather, they can create powerful lightning storms!
```

## Project Structure
```csharp
pokemon/
├─ server.py         # MCP server: Pokémon data & battle simulation
├─ pyproject.toml    # Project dependencies 
├─ uv.lock           # Dependency lock file
└─ README.md         # Documentation


