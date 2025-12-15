from enum import Enum


class Visibility(str, Enum):
    public = "public"
    followers = "followers"
    private = "private"
