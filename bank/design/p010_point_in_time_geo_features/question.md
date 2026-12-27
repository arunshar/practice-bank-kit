# Point-in-time-correct geospatial feature store

Author: Arun Sharma

A city runs several prediction models. One predicts demand for shared bicycles, one predicts road flooding, and one predicts ambulance travel time. All of them need features about places, such as recent rainfall in a map cell, the number of trips near a station, or the share of paved ground in a district.

The models looked strong in tests and weak in real use. The team found that the training data contained values that were not yet known at the moment of prediction. Design a feature store that prevents this problem.

## Requirements

- A training request gives a list of `(place, time, label)` rows and a list of features. Each returned value must be one that the live system could have read at that time.
- A live request gives a place and a list of features. It returns values within 20 ms at the 99th percentile.
- Sources arrive late, and some sources correct old values. Rainfall readings are corrected up to 3 days later.
- District borders change about once per year. Old training sets must stay reproducible.
- A feature has one definition, and it is used for both training and live requests.

## What to cover

1. State your assumptions and estimate the data size and the request load.
2. Define the data model. Say which times you store for each value.
3. Explain the point-in-time join, with a small worked example.
4. Explain how places, map cells and changing borders are handled.
5. Explain the live path, and how you check that it agrees with the training path.
6. Describe trade-offs and failure cases.

## Follow-ups

1. A new feature is defined today. How do you create its history for the last two years?
2. A feature uses the average label of nearby places. What can go wrong?
3. A user asks for features at an exact point and not in a cell. What do you return?
4. How would you detect a time leak that is already in a training set?
