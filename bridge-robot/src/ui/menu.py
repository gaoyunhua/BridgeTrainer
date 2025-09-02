class Menu:
    def __init__(self):
        self.options = {
            '1': 'Start Game',
            '2': 'Load Game',
            '3': 'Settings',
            '4': 'Exit'
        }

    def display(self):
        print("Welcome to the Bridge Card Play Robot!")
        print("Please choose an option:")
        for key, value in self.options.items():
            print(f"{key}: {value}")

    def get_user_choice(self):
        choice = input("Enter your choice: ")
        return choice

    def execute_choice(self, choice):
        if choice in self.options:
            if choice == '1':
                self.start_game()
            elif choice == '2':
                self.load_game()
            elif choice == '3':
                self.settings()
            elif choice == '4':
                self.exit_game()
        else:
            print("Invalid choice. Please try again.")

    def start_game(self):
        print("Starting a new game...")

    def load_game(self):
        print("Loading a saved game...")

    def settings(self):
        print("Opening settings...")

    def exit_game(self):
        print("Exiting the game. Goodbye!")

    def display_options(self):
        print("Exiting the game. Goodbye!")