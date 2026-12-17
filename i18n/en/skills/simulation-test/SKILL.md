---
name: simulation-test
description: Check for collisions and verify numerical results in simulations involving movement, queues, and shared resources.
---

# simulation-test

1. Fix the random seed and inputs. Run cases with the minimum and maximum numbers of people, just below and just above capacity, and with simultaneous arrivals.
2. Compare the number created with the sum of the counts across all states. Check for double assignments, negative wait times, collisions where paths cross, and endless waits.
3. Create one bottleneck and compare individual wait records with the summary figures. Check that the delay carries over to the next step only once and that changing playback speed leaves results unchanged. Record the time and inputs of the first error in a regression test.
