import random


def get_player_choice():
    while True:
        try:
            choice = int(input("Enter a number between 1 and 1000000000: ").strip())
        except ValueError:
            print("Please enter a valid whole number.")
            continue

        if 1 <= choice <= 1000000000:
            return choice

        print("Number must be between 1 and 1000000000.")


def play_round(best_score):
    target_number = random.randint(1, 1000000000)
    guess_count = 0

    while True:
        player_choice = get_player_choice()
        guess_count += 1

        if player_choice == target_number:
            print(f"Correct! You guessed the number in {guess_count} guesses.")
            if best_score is None or guess_count < best_score:
                best_score = guess_count
                print(f"New best score: {best_score} guesses.")
            else:
                print(f"Best score: {best_score} guesses.")
            return best_score

        if player_choice < target_number:
            print("Too low. Try again.")
        else:
            print("Too high. Try again.")


def main():
    print("Welcome to Game 21!")
    best_score = None

    while True:
        best_score = play_round(best_score)
        play_again = input("Play again? (y/n): ").strip().lower()

        if play_again not in {"y", "yes"}:
            print("Thanks for playing!")
            break


if __name__ == "__main__":
    main()
