# Both 40-body asteroid tours are uniquely optimal on their respective grids

14 December 2026 · Independent computational verification

| Grid points | Exact sum of decimal arc costs | Integer target | Search expansions below target | Result |
|---:|---:|---:|---:|---|
| 81 | 316527.1084013404817 | 31652710840153 | 816,021 | Unique minimum |
| 161 | 306598.4556437385695 | 30659845564391 | 2,993,895 | Unique minimum |

Each row fixes its own graph. The claim covers all paths in that file, including waits and revisits. It says nothing about continuously chosen flight times, other orbit models or acceptance of a submission. The timing and order of each optimal path are both fixed.

## Replay

Use the .NET 8 SDK and the two unmodified files asteroids_40_81.ektsp and asteroids_40_161.ektsp from [Zenodo record 14850862](https://zenodo.org/records/14850862) by Bannach, Acciarini and Izzo. Pass the directory containing the extracted files. In PowerShell 7 run

    pwsh -File replay.ps1 -Networks /path/to/1_time-expanded-networks

Expect two PROVED lines and two PLANT DETECTED lines, followed by agreement on 1,000 small graphs. The test modifications are in memory. An exception, including the 12 million expansion cap, aborts the run. The two large searches use a single thread each and run in sequence. Without PowerShell use these commands for each grid, replacing 81 with 161 on the second pass.

    dotnet build -c Release
    dotnet bin/Release/net8.0/Audit.dll 81 /path/to/asteroids_40_81.ektsp inputs/81.sol inputs/81.bin prove
    dotnet bin/Release/net8.0/Audit.dll 81 /path/to/asteroids_40_81.ektsp inputs/81.sol inputs/81.bin plant

The input tours and numerical hints come from the [submitted package](https://github.com/PavolKum/record-table-certificates/tree/ba61dc8b0329750069f79ec1c42b27e5832cd262/ktsp). This is a separate C# implementation. It consumes no code, distance cache, reported bound or search result from the original verifier. The only hints are per-body numbers and bit masks. Any hints within the checked ranges give a sound bound by the argument below. Poor ones could make replay impractical.

The optional Python script run.py exports those hints using NumPy and reruns the checker. Set CERTS to the submitted ktsp folder and NETWORKS to the extracted network directory, then run python run.py 81 or python run.py 161. Each .bin block is 40 little-endian signed 64-bit prices followed by 40 cubed unsigned 64-bit masks, in row-major order. The selected zero-based rows of sigmas and Ms are 20 and 22 for 81 points and 31 for 161 points. The packed inputs already contain these data.

## Why this proves uniqueness

The [ESA graph definition](https://act.esa.int/projects/keplerian-tsp/) requires a path from body 0 at time 0 to body 0 at the final time T, visiting every body at least once.

1. **Give every rival an advantage.** Network.cs checks the raw file hash, arc count, distinct keys, complete forward transfers, free single-step waits, and the submitted path. Multiply each cost by 100,000,000. Round each submitted transfer up. Round every other transfer down and subtract one additional integer unit. Waits remain free. The actual input tokens have at most 26 characters, and the code limits the scale of submitted terms to 18 digits so the decimal sum fits exactly. All subsequent costs are integers.

   Fix any distinct feasible path. Cancel the transfers shared with the submission. All remaining transfers on the submitted side were rounded up or unchanged. Every transfer on the rival side became strictly cheaper. There must be at least one such transfer. Visiting 39 other bodies and returning requires at least 40 transfers. The submitted 40 transfers form one contiguous chain with no space for extra waits. Consequently any rival tying or beating the original sum would cost **strictly less** than the integer target. Ruling out that strict inequality rules out ties too.

2. **Cover every legal walk.** Compute shortest path distances d in reverse time order on the transformed directed acyclic graph. Each legal walk splits at the first encounter with each of the 39 non-depot bodies and at the final return. Replacing the 40 pieces by shortest paths cannot raise cost. Conversely any sequence of 39 distinct non-depot checkpoints and a return in increasing time expands to a legal walk. Shortest paths can contain extra visits, including a return to the depot. No no-revisit assumption is imposed on the physical walk.

3. **Bound a completion without trusting the hints.** At checkpoint position p, body i and time t, a label stores a cost and a remembered set. For every distinct remaining sequence there is a label whose cost is at most its remaining distance minus the prices of its remaining non-depot checkpoints, and whose set is a subset of those checkpoints. At position 39 the return distance and empty set suffice.

   For the induction step consider the next checkpoint j at time u. A supporting child label cannot remember i, since a distinct completion excludes i. Add d(i at t, j at u) minus the price of j, insert j into its set and intersect with the hint mask. This preserves the invariant. A cheaper or equal label with a subset of bits suffices in place of another. Forgetting all bits at the cost of a discarded label on overflow is also safe. Sorted scans may stop when the empty-set cost dominates all remaining candidates, or when all projections are identical and the first compatible child has been used. Time ranges leave at least one step per remaining checkpoint and return.

4. **Exhaust the possibilities.** Search.cs records the exact visited checkpoint set. A valid completion has a supporting label disjoint from that set for each bound. Adding back the prices of all unvisited bodies gives a lower bound. Either bound may exclude a prefix. Outgoing moves are sorted by a weaker estimate using the cheapest child label even if incompatible. Once this estimate reaches the cutoff, no later move can improve it. Equal states keep the cheapest prefix. At fixed next body, an earlier arrival at no higher cost can wait for any later one. These are the only reasons to omit candidates apart from infeasible times and repeated checkpoint choices. A negative search therefore excludes every strictly cheaper walk.

## Checks that could fail

- At the integer target both searches exhaust the possibilities. Increasing the strict cutoff by one recovers every filed checkpoint and time in order.
- In separate runs the two legs from 26 via the depot to 7 together cost one tick less than the direct filed leg. Both searches find the cheaper route at the original cutoff. Witnesses list checkpoints, so the intermediate depot is inside a shortest path.
- Tiny.cs compares the search with a forward subset dynamic program on the **raw** graph on 1,000 seeded six-body networks. It checks both sides of the true optimum, varies the hints and reduces the label cap to two.
- The reconstructed 4,405,793,280-byte archive matched the official MD5 4c6d40265cc627ac19dd5a1ab90bce9e. See archive.log for the two SHA-256 values pinned in Network.cs. The optional archive.py takes a local split archive directory with tar_headers.bin and networks/. Only the two extracted networks are needed for the proof.

See 81-prove.log, 161-prove.log, 81-plant.log, 161-plant.log and tiny.log for the measured runs. No external review or official table update is implied.
