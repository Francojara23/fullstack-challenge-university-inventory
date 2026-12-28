class InvalidSessionDatesError(Exception):
    """The end date is not after the start date."""


class CapacityBelowEnrolledError(Exception):
    """The new capacity is lower than the number of enrolled students."""
