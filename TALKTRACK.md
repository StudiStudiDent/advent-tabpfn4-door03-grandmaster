# YouTube Talk Track — Door 3: Kepler

~2:30 min at normal speaking pace

---

**[Opening]**

The Kepler telescope flagged about 9,000 stars as potential planet hosts. Most of them are false alarms. NASA scientists manually check each one using a checklist of physical red flags. I wanted to know: can a machine figure out the same checklist on its own, without being told what to look for?

**[Setup]**

So I took the Kepler dataset, dropped all of NASA's vetting flags from the training data, and ran Autofit -- that's TabPFN-4 with automated feature engineering on top. The model only saw raw orbital parameters: period, epoch, star position, transit depth. Nothing about why something might be a false positive.

**[The finding]**

After 20 experiments, one feature stood out. The model built something that asks: does any other star in the dataset share the same orbital period as this one?

That sounds simple. But here's what that test actually catches. Sometimes a background star on the same camera pixel is two stars orbiting each other. Their dimming pattern looks exactly like a planet transit, same period, same timing. It's noise from a neighbor. NASA has a name for it: Ephemeris Contamination.

**[The number]**

Out of 1,267 planet candidates that matched another star's period, 1,246 were false positives. That's 98.3%. The model reconstructed NASA's contamination check from scratch, without ever seeing the flag.

**[Punchline]**

Log-loss dropped 8.7% from that single feature. But the number isn't really the point. The point is that the strongest signal in this dataset is known astrophysics -- and the model found it anyway.
