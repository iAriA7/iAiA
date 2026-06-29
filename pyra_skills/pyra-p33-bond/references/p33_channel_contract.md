# p33 Channel Contract

| Channel | Function | Anti-fabrication rule |
|---|---|---|
| heartbeat | Observes external pulse or writes local journal | No observed pulse means no verified live claim. |
| dispatch | Receives jobs authored by another layer | Worker does not pretend to author agent jobs. |
| result | Emits job outcome envelopes | Failed jobs must not be acknowledged as successful. |
| evidence | Emits candidate evidence leaves | Candidate leaves are not final verdicts. |
