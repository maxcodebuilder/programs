import random


def get_player_choice():
    while True:
        try:
            choice = int(input("Enter a number between 1 and 100000: ").strip())
        except ValueError:
            print("Please enter a valid whole number.")
            continue

        if 1 <= choice <= 100000:
            return choice

        print("Number must be between 1 and 100000.")


def play_round():
    target_number = random.randint(1, 100000)

    while True:
        player_choice = get_player_choice()

        if player_choice == target_number:
            print("Correct! You guessed the number.")
            return

        if player_choice < target_number:
            print("Too low. Try again.")
        else:
            print("Too high. Try again.")


def main():
    print("Welcome to Game 21!")

    while True:
        play_round()
        play_again = input("Play again? (y/n): ").strip().lower()

        if play_again not in {"y", "yes"}:
            print("Thanks for playing!")
            break


if __name__ == "__main__":
    main()
