# Answer: why random cross-validation misleads on spatial data

## The short answer

Nearby wells have similar arsenic levels. A random split leaves training wells right next to most test wells. The model can score well by copying its neighbors, even if it learned nothing about geology. The valley has no close training wells, so this shortcut is not available there.

Cross-validation estimates the error for test points that relate to the training points in the same way as they do in the folds. Random folds answer the question "how well do we fill gaps between known wells?" The team needs an answer to "how well do we predict 20 km away from any known well?"

## Assumptions for the calculation

- After a suitable transformation, the arsenic level has a constant mean and a variance of 1.
- The correlation between two wells at a distance of `d` km is `exp(-d / 10)`. At 10 km the correlation is about 0.37.
- The wells are placed at random with equal density, and border effects are ignored.
- The model copies the value of the nearest training well. This is an extreme case that makes the shortcut visible.

These assumptions are chosen for the exercise, and they are not measurements of a real region.

## The calculation

**Expected error of copying:** Let `Z(a)` and `Z(b)` be the levels at two wells with correlation `r`, mean `m` and variance 1. Then

```text
E[(Z(a) - Z(b))^2] = Var(Z(a)) + Var(Z(b)) - 2 Cov(Z(a), Z(b)) = 2 (1 - r)
```

**Distance in random folds:** The region has 1,000 / 4,000 = 0.25 wells per square kilometer. In 5-fold cross-validation, 80% of the wells are used for training, so the training density is 0.20. For randomly placed points with density `g`, the average distance to the nearest point is `1 / (2 * sqrt(g))`. This gives about 1.12 km.

**Comparison of the two situations:**

| Situation | Distance | Correlation | Expected squared error | R-squared against the mean |
|---|---|---|---|---|
| Random 5-fold | 1.12 km | 0.894 | 0.21 | 0.79 |
| The valley | 20 km | 0.135 | 1.73 | -0.73 |

The last column is 1 minus the expected squared error, because predicting the mean has an expected squared error of 1. The first row uses the average distance in place of the full range of distances, so it is an approximation.

The same model looks good in random folds and is worse than the mean in the valley. The valley does not need to be unusual for this to happen. The distance alone explains it under these assumptions.

**A better model does not remove the problem:** With one neighbor at correlation `r`, the best linear prediction shrinks the neighbor toward the mean. Its expected squared error is `1 - r^2`. This gives 0.20 in random folds and 0.98 in the valley. The model no longer does worse than the mean, and the random score is still far too optimistic.

## Features can hide the same shortcut

The model may not use the neighbor's value directly. A flexible model can still use features that identify a place, such as coordinates, elevation or the distance to a river. A group of nearby wells shares almost the same feature values. The model learns "wells that look like this have a level of 0.8" and repeats it for the test well in the same group.

Repeated samples from one well are the strongest case. If one sample is in training and another is in the test set, the test measures memory. All samples of a well must stay in one fold.

## An evaluation that matches the use

**Step 1, describe the use:** Measure the distance from each place of use to the nearest training well. Here it is about 20 km.

**Step 2, measure the correlation:** Plot half the average squared difference between pairs of wells against their distance. This plot is called a variogram. The distance at which it becomes flat shows how far the similarity reaches. Compute it for the target and for the residuals of the model.

**Step 3, build the folds:** Divide the region into blocks, and keep each block in one fold. Remove training wells within a buffer around the test blocks. Choose the block and the buffer so that the distances from test wells to training wells look like the distances in real use. Compare the two sets of distances in one plot.

**Step 4, keep all learning inside the training folds:** Scaling, feature selection, tuning and features based on neighbors must use the training part only. Use inner spatial folds for tuning. Random inner folds would select a model that is good at copying.

**Step 5, compare with simple baselines:** Report the mean of the training wells, the nearest well and a simple linear model under the same folds. If the full model does not beat them, its extra features have not shown value for this use.

**Step 6, report the spread:** Give the error for each block, and show error against distance to the nearest training well. One average hides the places where the model fails.

The best evidence comes from the real task. If a few wells can be drilled or tested in new valleys, use them only for the final test.

## When random cross-validation is correct

Random folds are a good choice when the new points come from the same process as the training points. Suppose that the agency wants to predict the level at a random house between the 1,000 wells. The new points then have close training neighbors, just like the test points in random folds. Using the neighbors is legal here, and spatial folds with large blocks would make the model look worse than it is.

The question is therefore not "is the data spatial?" The question is "how far are the places of use from the training data?"

If wells are clustered near towns and the map covers all land, neither simple method fits. Random folds test mostly near towns. A set of folds with distances that match the map gives a better estimate.

## Trade-offs and limits

- **Less training data:** Blocks and buffers remove wells from training. The tested model is then weaker than the final model, so the estimate can be too pessimistic. Report the training size in each fold.
- **Few independent tests:** A square region of 4,000 square kilometers is about 63 km on each side. With blocks of 20 km it has only about 10 blocks. The average over 10 blocks is uncertain, so show all 10 values.
- **Different conditions:** A distant block can have rocks that never occur in training. The test then mixes the effect of distance with the effect of new conditions. This is realistic if the valley is also different. It should be reported separately when possible.
- **No guarantee outside the region:** Spatial folds inside one region cannot test geology that exists only elsewhere. Compare the feature ranges in the valley with the training ranges, and warn the user when they do not overlap.

## What I would tell the team

1. Do not use the 0.8 as the expected quality in new valleys. It describes the filling of gaps between wells.
2. Repeat the evaluation with blocks and a buffer, for the current model and for the baselines.
3. Show the error as a function of distance, and agree on the largest distance at which the map can be used.
4. Collect a small number of wells in valleys that matter. Wells in new areas teach more than wells beside old ones.
5. Keep public health advice based on measured wells until the new evaluation is complete.

I would also say that this explanation is a strong suspicion until step 2 is done. The valley may differ in geology too, and both causes can be present.

## Follow-up answers

**1. Block size:** Start from the distance in real use, and check it against the range of the variogram of the residuals. Try several sizes and plot the score. The score often falls as the blocks grow, and it may become stable once copying no longer helps. Choose the size for its match with the use, and never for its score.

**2. Coordinates as features:** They can help when filling gaps, because they let the model learn a smooth map. They often hurt at a distance. A tree model gives a constant value beyond the edge of its training range, and a polynomial can grow without limit. Test the model with and without coordinates under the spatial folds.

**3. Correlated residuals:** The model has missed a pattern that varies smoothly in space, such as a rock type that is not in the features. A second model for the residuals can improve predictions near known wells. It adds little at 20 km under the assumed correlation, because that correlation is only 0.135.

**4. Narrow confidence intervals:** The usual formula treats 1,000 wells as 1,000 independent facts. Suppose that the wells fall into 20 groups of 50, and that two wells in a group have a correlation of 0.3. The variance of the average grows by the factor `1 + (50 - 1) * 0.3 = 15.7`. The 1,000 wells then carry about as much information about the mean as `1,000 / 15.7 =` about 64 independent wells. The correct interval is about `sqrt(15.7) =` 4 times wider. Resampling whole groups gives more honest intervals than resampling single wells, although 20 groups are still few.

## Pitfalls

- Using spatial blocks without a buffer leaves close pairs along every block border.
- Choosing the final model by random folds and reporting it with spatial folds still favors models that copy neighbors.
- Calling every spatial data set unsuitable for random folds is also wrong.
- Shuffling rows before a "group" split has no effect on leakage if the group label is the row number.
