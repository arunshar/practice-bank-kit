"""Last-click attribution: credit each conversion to the user's latest recent click."""

from bisect import bisect_left, bisect_right, insort
from typing import Dict, List, Optional, Tuple

DEFAULT_WINDOW_SECONDS = 300


def _check_seconds(value: int, name: str) -> None:
    # bool is a subclass of int, so it needs its own check.
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"{name} must be a whole number of seconds, zero or larger")


def _check_id(value: str, name: str) -> None:
    if not isinstance(value, str) or not value:
        raise ValueError(f"{name} must be a non-empty string")


class AttributionTracker:
    """Attribution tracker for events that arrive in non-decreasing timestamp order.

    A conversion at t belongs to the same user's latest click in
    [t - window_seconds, t]. Raise ValueError for a negative or non-integer window.
    """

    def __init__(self, window_seconds: int = DEFAULT_WINDOW_SECONDS) -> None:
        _check_seconds(window_seconds, "window_seconds")
        self._window = window_seconds
        self._now = 0
        # Time never goes back, so the newest click is the only one that can win.
        self._last_click: Dict[str, Tuple[int, str]] = {}
        self._by_campaign: Dict[str, List[Tuple[str, int]]] = {}
        self._by_user: Dict[str, List[Tuple[int, Optional[str]]]] = {}

    def _check_order(self, timestamp: int) -> None:
        _check_seconds(timestamp, "timestamp")
        if timestamp < self._now:
            raise ValueError("events must arrive in non-decreasing timestamp order")

    def recordClick(self, userId: str, campaignId: str, timestamp: int) -> None:
        """Store a click. Raise ValueError for a bad id or a bad or earlier timestamp."""
        _check_id(userId, "userId")
        _check_id(campaignId, "campaignId")
        self._check_order(timestamp)
        self._now = timestamp
        self._last_click[userId] = (timestamp, campaignId)

    def recordConversion(self, userId: str, timestamp: int) -> Optional[str]:
        """Store a conversion and return its campaign id, or None if unattributed.

        Raise ValueError for a bad id or a bad or earlier timestamp.
        """
        _check_id(userId, "userId")
        self._check_order(timestamp)
        self._now = timestamp
        campaign: Optional[str] = None
        click = self._last_click.get(userId)
        if click is not None and click[0] >= timestamp - self._window:
            campaign = click[1]
            self._by_campaign.setdefault(campaign, []).append((userId, timestamp))
        self._by_user.setdefault(userId, []).append((timestamp, campaign))
        return campaign

    def getCampaignConversions(self, campaignId: str) -> List[Tuple[str, int]]:
        """Return the campaign's (userId, timestamp) pairs by timestamp.

        Equal timestamps keep recording order. An unknown campaign gives [].
        Raise ValueError for a bad id.
        """
        _check_id(campaignId, "campaignId")
        return list(self._by_campaign.get(campaignId, ()))

    def getUserAttribution(self, userId: str) -> List[Tuple[int, Optional[str]]]:
        """Return the user's (timestamp, campaignId or None) pairs by timestamp.

        Equal timestamps keep recording order. An unknown user gives [].
        Raise ValueError for a bad id.
        """
        _check_id(userId, "userId")
        return list(self._by_user.get(userId, ()))


class OutOfOrderAttributionTracker:
    """Attribution tracker for events in any order, with fixed decisions.

    A conversion is decided when it is recorded, from the clicks recorded so far.
    Raise ValueError for a negative or non-integer window.
    """

    def __init__(self, window_seconds: int = DEFAULT_WINDOW_SECONDS) -> None:
        _check_seconds(window_seconds, "window_seconds")
        self._window = window_seconds
        self._recorded = 0  # number of conversions so far, used as a tie breaker
        # Two parallel lists per user, both sorted by click time.
        self._click_times: Dict[str, List[int]] = {}
        self._click_campaigns: Dict[str, List[str]] = {}
        # Entries are (timestamp, sequence, value). The sequence is unique, so a
        # comparison never reaches the value.
        self._by_campaign: Dict[str, List[Tuple[int, int, str]]] = {}
        self._by_user: Dict[str, List[Tuple[int, int, Optional[str]]]] = {}

    def recordClick(self, userId: str, campaignId: str, timestamp: int) -> None:
        """Store a click. Raise ValueError for a bad id or a bad timestamp."""
        _check_id(userId, "userId")
        _check_id(campaignId, "campaignId")
        _check_seconds(timestamp, "timestamp")
        times = self._click_times.setdefault(userId, [])
        campaigns = self._click_campaigns.setdefault(userId, [])
        # bisect_right puts a tied click last, so the later-recorded click wins.
        position = bisect_right(times, timestamp)
        times.insert(position, timestamp)
        campaigns.insert(position, campaignId)

    def recordConversion(self, userId: str, timestamp: int) -> Optional[str]:
        """Store a conversion and return its campaign id, or None if unattributed.

        Raise ValueError for a bad id or a bad timestamp.
        """
        _check_id(userId, "userId")
        _check_seconds(timestamp, "timestamp")
        campaign: Optional[str] = None
        times = self._click_times.get(userId, [])
        latest = bisect_right(times, timestamp) - 1  # last click at or before t
        # The check on latest matters: index -1 would silently read the last click.
        if latest >= 0 and times[latest] >= timestamp - self._window:
            campaign = self._click_campaigns[userId][latest]
            insort(self._by_campaign.setdefault(campaign, []),
                   (timestamp, self._recorded, userId))
        insort(self._by_user.setdefault(userId, []),
               (timestamp, self._recorded, campaign))
        self._recorded += 1
        return campaign

    def getCampaignConversions(self, campaignId: str) -> List[Tuple[str, int]]:
        """Return the campaign's (userId, timestamp) pairs by timestamp.

        Equal timestamps keep recording order. An unknown campaign gives [].
        Raise ValueError for a bad id.
        """
        _check_id(campaignId, "campaignId")
        return [(user, time) for time, _, user in self._by_campaign.get(campaignId, ())]

    def getUserAttribution(self, userId: str) -> List[Tuple[int, Optional[str]]]:
        """Return the user's (timestamp, campaignId or None) pairs by timestamp.

        Equal timestamps keep recording order. An unknown user gives [].
        Raise ValueError for a bad id.
        """
        _check_id(userId, "userId")
        return [(time, campaign) for time, _, campaign in self._by_user.get(userId, ())]


class CorrectingAttributionTracker:
    """Attribution tracker for events in any order, with corrected decisions.

    After every call, each stored conversion has the campaign that all clicks
    recorded so far give it. Raise ValueError for a negative or non-integer window.
    """

    def __init__(self, window_seconds: int = DEFAULT_WINDOW_SECONDS) -> None:
        _check_seconds(window_seconds, "window_seconds")
        self._window = window_seconds
        self._recorded = 0
        self._click_times: Dict[str, List[int]] = {}
        self._click_campaigns: Dict[str, List[str]] = {}
        # Per user: (timestamp, sequence) of each conversion, sorted.
        self._conversions: Dict[str, List[Tuple[int, int]]] = {}
        # Current decision for each conversion, by sequence number.
        self._winner: Dict[int, Optional[str]] = {}
        # Per campaign: sequence -> (timestamp, user). A dict gives cheap removal.
        self._by_campaign: Dict[str, Dict[int, Tuple[int, str]]] = {}

    def _assign(self, userId: str, timestamp: int, sequence: int,
                campaign: Optional[str]) -> None:
        """Set the decision for one conversion and keep the campaign index in step."""
        previous = self._winner.get(sequence)
        if previous is not None:
            del self._by_campaign[previous][sequence]
        self._winner[sequence] = campaign
        if campaign is not None:
            self._by_campaign.setdefault(campaign, {})[sequence] = (timestamp, userId)

    def recordClick(self, userId: str, campaignId: str, timestamp: int) -> None:
        """Store a click and correct the stored conversions that it changes.

        Raise ValueError for a bad id or a bad timestamp.
        """
        _check_id(userId, "userId")
        _check_id(campaignId, "campaignId")
        _check_seconds(timestamp, "timestamp")
        times = self._click_times.setdefault(userId, [])
        campaigns = self._click_campaigns.setdefault(userId, [])
        position = bisect_right(times, timestamp)
        # The new click owns conversions from its own second up to the end of its
        # window, but it stops just before the next click.
        last_owned = timestamp + self._window
        if position < len(times):
            last_owned = min(last_owned, times[position] - 1)
        times.insert(position, timestamp)
        campaigns.insert(position, campaignId)

        conversions = self._conversions.get(userId, [])
        # Sequences start at 0, so (timestamp, -1) sorts before every tie.
        index = bisect_left(conversions, (timestamp, -1))
        while index < len(conversions) and conversions[index][0] <= last_owned:
            time, sequence = conversions[index]
            self._assign(userId, time, sequence, campaignId)
            index += 1

    def recordConversion(self, userId: str, timestamp: int) -> Optional[str]:
        """Store a conversion and return its current campaign id, or None.

        Raise ValueError for a bad id or a bad timestamp.
        """
        _check_id(userId, "userId")
        _check_seconds(timestamp, "timestamp")
        campaign: Optional[str] = None
        times = self._click_times.get(userId, [])
        latest = bisect_right(times, timestamp) - 1
        if latest >= 0 and times[latest] >= timestamp - self._window:
            campaign = self._click_campaigns[userId][latest]
        sequence = self._recorded
        self._recorded += 1
        insort(self._conversions.setdefault(userId, []), (timestamp, sequence))
        self._assign(userId, timestamp, sequence, campaign)
        return campaign

    def getCampaignConversions(self, campaignId: str) -> List[Tuple[str, int]]:
        """Return the campaign's (userId, timestamp) pairs by timestamp.

        Equal timestamps keep recording order. An unknown campaign gives [].
        Raise ValueError for a bad id.
        """
        _check_id(campaignId, "campaignId")
        owned = self._by_campaign.get(campaignId, {})
        ordered = sorted((time, sequence, user) for sequence, (time, user) in owned.items())
        return [(user, time) for time, _, user in ordered]

    def getUserAttribution(self, userId: str) -> List[Tuple[int, Optional[str]]]:
        """Return the user's (timestamp, campaignId or None) pairs by timestamp.

        Equal timestamps keep recording order. An unknown user gives [].
        Raise ValueError for a bad id.
        """
        _check_id(userId, "userId")
        return [(time, self._winner[sequence])
                for time, sequence in self._conversions.get(userId, ())]
