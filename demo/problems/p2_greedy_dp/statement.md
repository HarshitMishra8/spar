# Coin Harvest

A farm has `n` fields in a row. Field `i` holds `a_i` coins.

You may harvest any set of fields, but harvesting field `i` makes the soil unusable for the next
two fields: if you harvest field `i`, you cannot harvest field `i+1` or field `i+2`.
(Equivalently, any two harvested fields must be at least 3 positions apart.)

Find the maximum number of coins you can collect.

## Input
The first line contains an integer `n` (1 <= n <= 200000).
The second line contains `n` integers `a_1 ... a_n` (1 <= a_i <= 10^9).

## Output
Print one integer: the maximum number of coins.

## Samples

**Input**
```
5
4 1 1 5 2
```
**Output**
```
9
```

**Input**
```
2
3 7
```
**Output**
```
7
```

## Note
In the first sample, harvest fields 1 and 4 for 4 + 5 = 9 coins.