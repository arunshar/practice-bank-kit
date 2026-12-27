# Why random cross-validation misleads on spatial data

Author: Arun Sharma

A team trains a model that predicts the arsenic level in groundwater. The training data has 1,000 wells inside one region of 4,000 square kilometers. Random 5-fold cross-validation gives an R-squared of about 0.8. The team then uses the model in a valley about 20 km outside the region, and the predictions are worse than a simple average.

The team believes that the valley is just unusual. You suspect the evaluation.

## What to cover

1. Explain in plain words why random folds can give a score that is too high here.
2. Support the explanation with a small calculation. You may assume a simple model of how similarity falls with distance.
3. Describe an evaluation that matches the real use.
4. Explain when random cross-validation is the correct choice.
5. Describe the limits and the costs of your own evaluation.
6. Say what you would tell the team to do next.

## Follow-ups

1. How would you choose the size of the spatial blocks?
2. Does adding latitude and longitude as features help or hurt?
3. The residuals of the final model are still correlated in space. What does that mean?
4. Why are the usual confidence intervals too narrow here?
