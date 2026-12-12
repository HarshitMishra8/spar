# Mountain Hike

A hiking trail has `n` checkpoints, numbered `1` to `n`, at altitudes `a_1, a_2, ..., a_n`.
You must visit them in order. Walking from checkpoint `i` to checkpoint `i+1` costs
`|a_i - a_{i+1}|` units of energy.

You have a single helicopter voucher. You may use it to fly over **at most one** leg
(a leg is the trip from `i` to `i+1`). A leg you fly over costs `0`.

Find the minimum total energy needed to go from checkpoint `1` to checkpoint `n`.

## Input
The first line contains an integer `n` (1 <= n <= 200000).
The second line contains `n` integers `a_1 ... a_n` (1 <= a_i <= 10^9).

## Output
Print one integer: the minimum total energy.

## Samples

**Input**
```
4
1 5 2 8
```
**Output**
```
7
```

**Input**
```
3
3 3 3
```
**Output**
```
0
```

## Note
In the first sample the legs cost 4, 3 and 6. Flying over the leg that costs 6 gives 4 + 3 = 7.