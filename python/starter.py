"""Save this file to reload the island. Use stderr for logging."""
from smooth_plugin import Island, serve

count = 0


def view(click):
    global count
    if click == "":  # Click on the star
        count += 1
    return Island(str(count), icon="★")


serve(view)
