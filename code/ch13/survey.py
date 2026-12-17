"""Chapter 13: a survey with nonresponse bias, corrected with telemetry.

Players answer more often when they play more and when they are happier.
A model of who answered, from what telemetry can see (days played and
whether they paid), reweights the answers. Set the 0.25 * sat term to zero
and the weighted average lands on the truth; make it larger, or drop paid
from X, and the correction weakens.

    docker compose run --rm try 13
"""
import numpy as np
from sklearn.linear_model import LogisticRegression

rng = np.random.default_rng(7)
n = 20_000
sat = rng.normal(0, 1, n)                    # hidden satisfaction
days = np.clip(np.round(3.5 + 1.4 * sat
                        + rng.normal(0, 1.6, n)), 0, 7)
paid = rng.random(n) < 1 / (1 + np.exp(3.2 - 0.6 * sat))
rating = np.clip(np.round(3.1 + 0.9 * sat
                          + rng.normal(0, 0.6, n)), 1, 5)
p = 1 / (1 + np.exp(4.0 - 0.45 * days - 0.25 * sat))
answered = rng.random(n) < p

X = np.column_stack([days, paid])
model = LogisticRegression().fit(X, answered)
w = 1 / model.predict_proba(X[answered])[:, 1]
print(f"truth     {rating.mean():.2f}")
print(f"survey    {rating[answered].mean():.2f}")
print(f"weighted  {np.average(rating[answered], weights=w):.2f}")
