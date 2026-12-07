auth_handler = {
    "STATUS": {
        "summary": "Check Auth Bootstrap Status",
        "description": "Returns whether any user account already exists (`has_users`) so the frontend can show Register on first run or Login when users exist.",
    },
    "REGISTER": {
        "summary": "Register a User",
        "description": "Creates a new user account with `email`, `password`, and `confirm_password`, returning a JWT access token.",
    },
    "LOGIN": {
        "summary": "Login User",
        "description": "Authenticates a user by `email` and `password`, returning a JWT access token.",
    },
    "ME": {
        "summary": "Get Current User",
        "description": "Returns the profile of the currently authenticated user.",
    },
}
