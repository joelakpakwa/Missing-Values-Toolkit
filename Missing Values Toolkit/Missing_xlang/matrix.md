| case | python | python+numpy | python+pandas | python+pandas[nullable] | sql | cpp | r | julia |
|---|---|---|---|---|---|---|---|---|
| **missing_equals_missing**<br>Is a missing value equal to another missing value? | true |  |  |  | missing | true | missing † | missing † |
| **nan_equals_nan**<br>Is NaN equal to NaN? | false |  |  |  | n/a | false | missing † | false † |
| **sum_with_missing**<br>What is the sum of 1, <missing>, 3? | error | nan | 4.0 |  | 4 | nan | missing † | missing † |
| **mean_with_missing**<br>What is the mean of 1, <missing>, 3? | error | nan | 2.0 |  | 2.0 | nan | missing † | missing † |
| **not_in_with_missing**<br>Is 1 NOT in the collection {2, <missing>}? | true |  |  |  | missing | true | true † | missing † |
| **order_comparison_with_missing**<br>Is a missing value less than 1? | error |  |  |  | missing | false | missing † | missing † |
| **missing_in_condition**<br>Does a missing value take the 'true' branch of an if / WHERE? | false |  |  |  | false | false | error † | error † |
| **nan_in_condition**<br>Does NaN take the 'true' branch of an if? | true |  |  |  |  | true | error † | error † |
| **empty_string_is_missing**<br>Is the empty string treated as a missing value? | false |  |  |  | false |  | false † | false † |
| **int_column_with_missing_type**<br>What element type results from storing 1, <missing>, 3? |  |  | float64 | Int64 |  |  | integer † | Union{Missing, Int64} † |

† documented expectation, not executed in this environment (no runtime available).
