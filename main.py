import httpx
from mcp.server.fastmcp import FastMCP
import random


mcp = FastMCP("demo")


POKEAPI_BASE = "https://pokeapi.co/api/v2"

# added 4 types of effectiveness 
TYPE_EFFECTIVENESS = {
    "fire": {"grass": 2.0, "water": 0.5, "fire": 0.5},
    "water": {"fire": 2.0, "grass": 0.5, "water": 0.5},
    "grass": {"water": 2.0, "fire": 0.5, "grass": 0.5},
    "electric": {"water": 2.0, "electric": 0.5, "ground": 0.0},
}

# added 3 types of effects
STATUS_EFFECTS = ["burn", "poison", "paralysis"]

# -------------------------
# utility functions
# -------------------------
async def fetch_json(url: str):
    """
    fetches json data from a given url in this case Pokeapi
    and returns the parsed json, otherwise None.
    """
    async with httpx.AsyncClient() as client:
        response = await client.get(url)
        if response.status_code != 200:
            return None
        return response.json()

async def get_moves_with_power(pokemon_data):
    """
    give pokemon data, fetch detailed move information for all moves that have a 'power' value
    and it returns a list of moves with: name, power, type, accuracy, and damage class
    """
    moves = []
    for m in pokemon_data["moves"]:
        move_data = await fetch_json(m["move"]["url"])
        if move_data and move_data["power"]:
            moves.append({
                "name": move_data["name"],
                "power": move_data["power"],
                "type": move_data["type"]["name"],
                "accuracy": move_data.get("accuracy", 100),
                "damage_class": move_data["damage_class"]["name"]
            })
    return moves

# -----------------------------
# MCP Resource: Pokemon Data
# -----------------------------
@mcp.resource("pokemon://data/{name}")
async def get_pokemon(name: str) -> dict:
    """
    fetches complete pokemon data including:
    - base stats (hp, atttack, etc....)
    - types
    - abilities
    - all damaging moves with their details
    return a structured dictionary for LLM to use
    """
    url = f"{POKEAPI_BASE}/pokemon/{name.lower()}"
    data = await fetch_json(url)
    if not data:
        return None

    stats = {s['stat']['name']: s['base_stat'] for s in data['stats']}
    types = [t['type']['name'] for t in data['types']]
    abilities = [a['ability']['name'] for a in data['abilities']]
    moves = await get_moves_with_power(data)

    return {
        "name": data['name'].title(),
        "stats": stats,
        "types": types,
        "abilities": abilities,
        "moves": moves
    }
# -------------------
# battle mechanics
# -------------------
def calculate_damage(attacker, defender, move):
    """
    calculate damage dealt by an attacker using a specific move against a defender
    applies: 
    - base power
    - attack stat scaling 
    - type effectiveness multiplier
    - random variation to make it more unpredictable 
    returns damage amount, effectiveness, multiplier
    """
    base_power = move["power"]
    attack_stat = attacker["attack"]
    multiplier = 1.0

    for dtype in defender["types"]:
        multiplier *= TYPE_EFFECTIVENESS.get(move["type"], {}).get(dtype, 1.0)

    damage = int((base_power + attack_stat // 10) * multiplier * random.uniform(0.85, 1.0))
    return damage, multiplier

def apply_status_effects(pokemon):
    """
    Apply ongoing status effects (burn, poison, paralysis) to a pokemon at the start of its turn
    returns a list of log messages describing damage from statuses
    """
    log = []
    skip_turn = False
    if "burn" in pokemon.get("status", []):
        burn_damage = max(1, pokemon["hp"] // 16)
        pokemon["hp"] -= burn_damage
        log.append(f"{pokemon['name']} is hurt by its burn! Lost {burn_damage} HP. (HP: {pokemon['hp']})")
    if "poison" in pokemon.get("status", []):
        poison_damage = max(1, pokemon["hp"] // 8)
        pokemon["hp"] -= poison_damage
        log.append(f"{pokemon['name']} is hurt by poison! Lost {poison_damage} HP. (HP: {pokemon['hp']})")
    if "paralysis" in pokemon.get("status", []):
        if random.random() < 0.25:
            skip_turn = True
            log.append(f"{pokemon['name']} is fully paralyzed and can't move!!!!")
    return log, skip_turn

# -----------------------------
# MCP Tool: battle simulation
# -----------------------------    

@mcp.tool()
async def simulate_battle(pokemon_1: str, pokemon_2: str) -> str:
    """
    this tool simulate a battle between 2 pokemons using their stats and moves
    features:
    - type effectiveness
    - randomly assigned status effects
    - speed determines first attacker
    returns a formatted battle log and the winner
    """
    p1_data = await get_pokemon(pokemon_1)
    p2_data = await get_pokemon(pokemon_2)

    if not p1_data or not p2_data:
        return "One or both Pokémon were not found."

    p1 = {
        "name": p1_data["name"],
        "hp": p1_data["stats"]["hp"],
        "attack": p1_data["stats"]["attack"],
        "speed": p1_data["stats"]["speed"],
        "types": p1_data["types"],
        "moves": p1_data["moves"],
        "status": []
    }
    p2 = {
        "name": p2_data["name"],
        "hp": p2_data["stats"]["hp"],
        "attack": p2_data["stats"]["attack"],
        "speed": p2_data["stats"]["speed"],
        "types": p2_data["types"],
        "moves": p2_data["moves"],
        "status": []
    }

    for pokemon in [p1, p2]:
        for status in STATUS_EFFECTS:
            if random.random() < 0.1:
                pokemon["status"].append(status)

    if p2["speed"] > p1["speed"]:
        p1, p2 = p2, p1

    rounds = []
    while p1["hp"] > 0 and p2["hp"] > 0:
        status_logs, skip_turn = apply_status_effects(p1)
        rounds.extend(status_logs)
        if p1["hp"] <= 0:
            winner = p2["name"]
            break
        if skip_turn:
            rounds.append(f"{p1['name']} couldn't move this turn!!")
            p1, p2 = p2, p1
            continue

        move = random.choice(p1["moves"])
        damage, effectiveness = calculate_damage(p1, p2, move)
        p2["hp"] -= damage
        if p2["hp"] < 0: p2["hp"] = 0

        eff_msg = ""
        if effectiveness > 1:
            eff_msg = " It's super effective!"
        elif effectiveness < 1:
            eff_msg = " It's not very effective."

        rounds.append(f"{p1['name']} used {move['name']}! It dealt {damage} damage.{eff_msg} ({p2['name']} HP: {p2['hp']})")

        if p2["hp"] == 0:
            winner = p1["name"]
            break

        p1, p2 = p2, p1

    return f"Winner: {winner}\n\nBattle Log:\n" + "\n".join(rounds)

if __name__ == "__main__":
    main()
