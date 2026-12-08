"""The exception raised when the BHoM Python skill cannot be synchronised."""


class SkillSyncErr(Exception):
    """The skill could not be synchronised without losing local changes or writing outside its folder."""
