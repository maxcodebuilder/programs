"""Dice Dungeon - a random dungeon crawler. Run with: python3 dice_dungeon.py"""
import random
import time

MONSTERS = [
    ("Goblin", 20, (4, 8)),
    ("Skeleton", 30, (6, 10)),
    ("Orc", 40, (8, 12)),
    ("Cave Bat Swarm", 25, (5, 15)),
    ("Slime", 15, (3, 6)),
]

BOSS = ("Dragon King", 80, (10, 18))

def roll(sides=20):
    return random.randint(1, sides)

def fight(name, hp, atk, player):
    print(f"\n-- A wild {name} appears! (HP: {hp}, ATK: {atk[0]}-{atk[1]}) --")
    while hp > 0 and player["hp"] > 0:
        print(f"\nYour HP: {player['hp']} | Potions: {player['potions']} | {name} HP: {hp}")
        move = input("[a]ttack  [p]otion  [r]un > ").lower().strip()
        if move == "a":
            hit = roll() + player["bonus"]
            if hit >= 10:
                dmg = random.randint(6, 12) + player["bonus"]
                hp -= dmg
                print(f"You hit for {dmg}! (roll {hit})")
            else:
                print(f"You missed! (roll {hit})")
        elif move == "p":
            if player["potions"] > 0:
                heal = random.randint(15, 30)
                player["hp"] = min(100, player["hp"] + heal)
                player["potions"] -= 1
                print(f"You heal {heal} HP!")
            else:
                print("No potions left!")
                continue
        elif move == "r":
            if roll() > 10:
                print("You escaped!")
                return False
            print("Failed to run!")
        else:
            print("Pick a, p, or r.")
            continue

        if hp <= 0:
            print(f"You slew the {name}!")
            return True

        # monster turn
        mdmg = random.randint(*atk)
        player["hp"] -= mdmg
        print(f"{name} hits you for {mdmg}.")

    return hp <= 0

def main():
    print("=== DICE DUNGEON ===")
    print("Delve 5 rooms deep. Slay the Dragon King. Find gold.")
    player = {"hp": 100, "gold": 0, "potions": 2, "bonus": 0}
    random.seed()

    for depth in range(1, 6):
        print(f"\n>>> Room {depth}/5 <<<")
        time.sleep(0.4)
        event = random.choice(["monster", "monster", "treasure", "trap", "shrine"])

        if depth == 5:
            name, mhp, atk = BOSS
            won = fight(name, mhp, atk, player)
            if not won or player["hp"] <= 0:
                print("\nYOU DIED. Game over.")
                return
            player["gold"] += 200
            break

        if event == "monster":
            name, mhp, atk = random.choice(MONSTERS)
            # scale slightly with depth
            mhp += depth * 3
            won = fight(name, mhp, atk, player)
            if player["hp"] <= 0:
                print("\nYOU DIED. Game over.")
                return
            if won:
                loot = random.randint(10, 30) + depth * 5
                player["gold"] += loot
                print(f"Looted {loot} gold! (total {player['gold']})")
                if random.random() < 0.4:
                    player["potions"] += 1
                    print("Found a potion!")
        elif event == "treasure":
            loot = random.randint(20, 50) + depth * 10
            player["gold"] += loot
            print(f"Treasure chest! +{loot} gold (total {player['gold']})")
            if random.random() < 0.3:
                player["bonus"] += 1
                print("Magic sword! +1 to attack rolls.")
        elif event == "trap":
            dmg = random.randint(8, 20)
            if roll() > 12:
                print("You dodged a spike trap! Nice reflexes.")
            else:
                player["hp"] -= dmg
                print(f"Spike trap! -{dmg} HP (now {player['hp']})")
        elif event == "shrine":
            print("A glowing shrine.")
            c = input("Drink? [y/n] > ").lower()
            if c == "y":
                if random.random() < 0.7:
                    heal = random.randint(20, 40)
                    player["hp"] = min(100, player["hp"] + heal)
                    print(f"Blessed! +{heal} HP.")
                else:
                    dmg = random.randint(10, 25)
                    player["hp"] -= dmg
                    print(f"Cursed! -{dmg} HP.")

        if player["hp"] <= 0:
            print("\nYOU DIED. Game over.")
            return

    print(f"\n*** VICTORY! You escaped with {player['gold']} gold and {player['hp']} HP. ***")

if __name__ == "__main__":
    main()
