import httpx
from mcp.server.fastmcp import FastMCP
import random


mcp = FastMCP("demo")


POKEAPI_BASE = "https://pokeapi.co/api/v2"

# Simplified type effectiveness chart
TYPE_EFFECTIVENESS = {
    "fire": {"grass": 2.0, "water": 0.5, "fire": 0.5},
    "water": {"fire": 2.0, "grass": 0.5, "water": 0.5},
    "grass": {"water": 2.0, "fire": 0.5, "grass": 0.5},
    "electric": {"water": 2.0, "electric": 0.5, "ground": 0.0},
    # Add more types as needed
}

STATUS_EFFECTS = ["burn", "poison", "paralysis"]

async def fetch_json(url: str):
    async with httpx.AsyncClient() as client:
        response = await client.get(url)
        if response.status_code != 200:
            return None
        return response.json()

async def get_moves_with_power(pokemon_data):
    moves = []
    for m in pokemon_data["moves"]:
        move_data = await fetch_json(m["move"]["url"])
        if move_data and move_data["power"]:  # Only damaging moves
            moves.append({
                "name": move_data["name"],
                "power": move_data["power"],
                "type": move_data["type"]["name"],
                "accuracy": move_data.get("accuracy", 100),
                "damage_class": move_data["damage_class"]["name"]
            })
    return moves

@mcp.resource("pokemon://data/{name}")
async def get_pokemon(name: str) -> dict:
    """Pokémon data resource"""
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

def calculate_damage(attacker, defender, move):
    """Damage with type effectiveness"""
    base_power = move["power"]
    attack_stat = attacker["attack"]
    multiplier = 1.0

    # Apply type effectiveness
    for dtype in defender["types"]:
        multiplier *= TYPE_EFFECTIVENESS.get(move["type"], {}).get(dtype, 1.0)

    damage = int((base_power + attack_stat // 10) * multiplier * random.uniform(0.85, 1.0))
    return damage, multiplier

def apply_status_effects(pokemon):
    """Apply ongoing status effects at the start of turn"""
    log = []
    if "burn" in pokemon.get("status", []):
        burn_damage = max(1, pokemon["hp"] // 16)
        pokemon["hp"] -= burn_damage
        log.append(f"{pokemon['name']} is hurt by its burn! Lost {burn_damage} HP. (HP: {pokemon['hp']})")
    if "poison" in pokemon.get("status", []):
        poison_damage = max(1, pokemon["hp"] // 8)
        pokemon["hp"] -= poison_damage
        log.append(f"{pokemon['name']} is hurt by poison! Lost {poison_damage} HP. (HP: {pokemon['hp']})")
    return log

@mcp.tool()
async def simulate_battle(pokemon_1: str, pokemon_2: str) -> str:
    """Battle simulation tool with type effectiveness and status effects"""
    p1_data = await get_pokemon(pokemon_1)
    p2_data = await get_pokemon(pokemon_2)

    if not p1_data or not p2_data:
        return "One or both Pokémon were not found."

    # Build Pokémon dicts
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

    # Randomly assign status effects (10% chance per battle)
    for pokemon in [p1, p2]:
        for status in STATUS_EFFECTS:
            if random.random() < 0.1:
                pokemon["status"].append(status)

    # Determine first attacker by speed
    if p2["speed"] > p1["speed"]:
        p1, p2 = p2, p1

    rounds = []
    while p1["hp"] > 0 and p2["hp"] > 0:
        # Apply ongoing status effects at the start of turn
        rounds.extend(apply_status_effects(p1))
        if p1["hp"] <= 0:
            winner = p2["name"]
            break

        # Choose move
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

        # Swap attacker and defender
        p1, p2 = p2, p1

    return f"Winner: {winner}\n\nBattle Log:\n" + "\n".join(rounds)

if __name__ == "__main__":
    main()
