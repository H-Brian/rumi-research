# Does a successful placement let a second tool finish the job?

December 29, 2026 · H-Brian · Private CPU simulation

This plan was written after the first orientation study and before seeing any downstream outcomes or new random-start scores. It is a local record, with no external preregistration.

## What is fixed

Carry over all 126 original and 112 intermediate trials as descriptive data. Separately evaluate 16 starts sampled uniformly in the ±2 mm square with NumPy default_rng(20261229), shape (16,2), all seven original hand frictions and both fixed motions. This gives 224 prospective runs. They are repeated variations on one recorded task. No tuning on these starts. Verify the published grid with the nominal simulator first. Never replace an unsuccessful grasp.

Transfer the complete piece pose and free-body velocity into a new empty fixture at the end of each trial. Keep its original world offset from the final recorded target, table top and 50 g mesh. Remove the hand and its contacts. This models a separate station with an already-cleared hand. It does not test the hand withdrawing or operating the second tool. Flag lingering hand contact. Push straight along world −X. Require the whole piece to start in the available bay between −100 and +80 mm, within ±120 mm sideways, with its lowest point within 1 mm of the table. Record any lost or blocked start separately and count it as a noncompletion in overall denominators.

A broad 160 mm pusher with a 10 mm thick blade reaches from 2 to 18 mm above the table. A 100 g carriage follows an identical position command with a spring gain of 400 N/m, damping 12 N·s/m and a 2 N motor force limit. Wait 0.1 s. Advance the front from −100 to +150 mm at 100 mm/s. Hold 0.2 s, return at 200 mm/s and allow 0.5 s to settle. The low bridge spans 80–110 mm along travel and ±120 mm laterally with a 32 mm clear height. Its upper surface is 92 mm high. Change only the clear height to 70 mm for the control. The part is 58 mm across and 24 mm thick. Use the original table sliding friction of 0.8, also 0.8 on the blade and roof. Use MuJoCo 4.2.0 at 1 ms with stiff contact. Sample at least every 5 ms.

## Independent result

Require the trailing edge of the entire measured mesh to clear +112 mm and stay there, laterally inside the lane, resting within 1 mm of the surface at a center speed of at most 20 mm/s for the final 250 ms. Require actual pusher engagement, no sideways bypass, no path over the roof and no deep penetration of the fixture. Check the mesh and contacts independently of the original score. Track failures and any numerical anomalies. The outcome has no required face, initial tilt or benchmark score.

Compare the full original score, its final placement check alone, and full score plus a flat and released part (either broad face, 15° over the last half-second). Count both admitted failures and rejected usable states. Also count complete chains requiring the original score and actual passage. A stricter condition is only useful if it reduces admitted failures without losing any true completions on the fresh cases. Flag a filter that accepts nothing as inconclusive. Compare low and high openings on identical initial states. Keep the two grids and the fresh cases separate. Do not interpret percentages as probabilities for real robots.

## Controls and sensitivity

Before scoring, verify representative flat, inverted and standing pieces, a tilted start and a no-push case. A centered flat piece and its flipped version must clear both heights. A standing piece must clear the tall opening. No push must leave the piece short. If controls fail, stop and document the setup issue. Repeat the main comparisons with a 0.5 ms step. Explore the effect of changing force to 1 N and 4 N after the primary run. Retain the original settings regardless of the sensitivity results. Use local Rerun recordings and a direct numeric check to verify examples of agreement and disagreement.
