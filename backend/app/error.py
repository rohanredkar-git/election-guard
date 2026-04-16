class ArticleNotFound(Exception):
    def __str__(self):
        return "Article does not exist"

class UsernameAlreadyTaken(Exception):
    def __str__(self):
        return "Username already taken"

class InvalidLoginCredentials(Exception):
    def __str__(self):
        return "Username or password is incorrect"