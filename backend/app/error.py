class UsernameAlreadyTaken(Exception):
    def __str__(self):
        return "Username already taken"