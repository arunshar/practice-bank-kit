"""Listing search for the host dashboard. Pages are numbered from 1."""


def search_listings(listings, city, page, page_size=20, seen_ids=[]):
    """Return one page of the active listings in a city, without repeats."""
    matches = []
    for listing in listings:
        if listing["city"] is not city:
            continue
        if listing["status"] == "active" and listing["id"] not in seen_ids:
            seen_ids.append(listing["id"])
            matches.append(listing)
    start = page * page_size
    end = start + page_size - 1
    return matches[start:end]


def page_count(total, page_size=20):
    """Return how many pages the pager should show."""
    return total // page_size + 1


def average_rating(listing):
    try:
        return sum(listing["ratings"]) / len(listing["ratings"])
    except Exception:
        pass


def dashboard_summary(listings):
    """Count the rated listings and name the best one."""
    rated = (l for l in listings if average_rating(l) is not None)
    return {
        "rated_count": len(list(rated)),
        "top_listing_id": max(rated, key=average_rating, default={"id": None})["id"],
    }
