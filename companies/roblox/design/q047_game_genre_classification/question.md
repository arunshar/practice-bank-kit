# q047: Classify every game into a genre, starting from nothing

**Kind:** ml-system-design | **Topic:** ML system design | **Roles:** Machine Learning Engineer | **Level:** untagged | **Round:** MLE phone screen, 60 minutes | **Reported month:** untagged | **Mentions:** 1 | **Difficulty:** untagged by the source, treated as hard here

**Source:** a reported Roblox interview (month not given). The source shows a short summary only, so this file marks every detail that was added for practice.

## Problem

**Confirmed prompt:** Roblox hosts a very large set of games made by its users. Design an ML system that places each game into a genre from a fixed list. You start from scratch, so no trained model or labeled dataset exists.

The summary says that the discussion covers five areas:

1. Explain how you collect labels.
2. Describe the pipelines that build the features.
3. Choose a model for an item that has several types of data, such as text and images.
4. Say how often you train the model and how often you refresh the predictions.
5. Explain how other systems consume the genres.

The source also tags the question with classification, feature engineering and evaluation. Its card hides three more tags. Expect to defend your metrics as well as your model.

## Examples

The report shows no examples. The four games below were made up for practice, and so were their genres.

| Game | Title and description | Thumbnail | What players do | Expected output |
|---|---|---|---|---|
| A | "Mega Tower Climb", jump to the top | colored platforms | short tries, many falls | primary Obby |
| B | "Pizza Shop Tycoon", build your restaurant | a kitchen | long sessions, buying upgrades | primary Tycoon, secondary Simulation |
| C | "BEST GAME 2026!!!", description is empty | a sports car | drive laps around a track | primary Racing |
| D | "test place 4", published one minute ago | default image | no plays yet | no confident genre |

One possible response for game B is shown here:

```json
{
  "game_id": "B",
  "primary": {"genre": "tycoon", "probability": 0.91},
  "secondary": [{"genre": "simulation", "probability": 0.64}],
  "status": "confident",
  "taxonomy_version": 1
}
```

## Constraints

- The genre list is fixed, but the report does not give its size.
- No labels exist at the start.
- A game carries several data types, and any of them may be missing or misleading.
- The report gives no catalog size, traffic, latency target or labeling budget. Ask about them.
- The round lasts 60 minutes, so leave time for refresh cadence and downstream use.

## Variants

The report lists no variants. These were added for practice.

1. A game may carry several genres, or exactly one.
2. The product team adds a new genre, or splits an existing one, after launch.
3. The taxonomy is not given, and you must propose it from the catalog.
4. The items are avatar clothes or videos, and the same design must adapt.
5. A new game needs a genre within one minute of publishing.

## Follow-ups

The report lists no follow-ups. The probes below were added for practice.

1. You have no labels today. What do you do in the first week?
2. A large language model can read the title and the thumbnail. Why train your own model at all?
3. How do you know that your labels are right when two people disagree about a game?
4. Creators learn that one genre gets more traffic and mislabel their games. What do you do?
5. How do you classify a game that nobody has played yet?
6. How do you choose between text, image and behavior signals when they conflict?
7. Accuracy is 91% on popular games and 74% on the rest. Do you launch?
8. A game changes from an obstacle course into a simulator. When does its label change?
9. The search team and the recommendation team want different things from your output. How do you serve both?
10. How do you prove that better genres helped players?
11. Could the genre label be used to decide which games young children may see?

## Assumptions

The answer resolves each open point with the choices below.

- **Number of genres per game:** Each game has one primary genre and at most two secondary genres. This serves browse pages, which need one label, and mixed games, which need more.
- **Taxonomy:** Version 1 has two levels, with 15 genres and 60 subgenres. A game may also be marked "unclassified".
- **Catalog:** The catalog has 10 million public games. About 2 million had at least one play in the last 30 days.
- **Play concentration:** The top 50,000 games receive 95% of play time. This is an assumption to check on day one.
- **Change rate:** Creators publish 20,000 new games and make 100,000 meaningful updates each day.
- **Freshness:** A new or updated game gets a first prediction within one hour. Batch work is good enough, and variant 5 changes this.
- **Existing hints:** Creators can suggest a genre when they publish. The hint is noisy, so the system never treats it as truth.
- **Labeling budget:** About 1,000 hours of human labeling are available before launch, and about 35 hours each week afterward.
- **Languages:** Text can be in any language.
- **Privacy:** The system uses play data only as totals for each game. It does not use chat text, because many players are children.
- **Out of scope:** Age ratings, content moderation and the recommendation model belong to other systems.
