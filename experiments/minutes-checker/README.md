# Can a simple script catch errors in AI meeting minutes?

15 December 2026

## Answer

Partly. The script reliably finds facts that were never said. It cannot find facts that were said but are used wrongly. A person still has to compare the decisions with the transcript.

## Method

`run.py` makes short synthetic meetings and correct minutes, then plants one known error in each. There are 200 meetings for each kind of error, with a fixed random seed. The [checker](../../tests/check_minutes.py) compares the minutes with the transcript. It uses no AI model.

The first version of the checker missed wrong owners and wrong due dates. This experiment showed that, so two rules were added and the test was repeated.

## Results

| Planted error | First version, out of 200 | After the fix, out of 200 |
|---|---:|---:|
| No error (false alarms) | 0 | 0 |
| Wrong number, never said | 200 | 200 |
| Invented quote | 200 | 200 |
| Owner missing | 200 | 200 |
| Wrong owner | 0 | 200 |
| Wrong due date | 0 | 200 |
| Two real numbers swapped | 0 | 0 |
| Decision reversed | 0 | 0 |

## Limits

- The meetings follow one template, so the results are all or nothing. They show which kinds of error the rules cover, not how often the checker succeeds on real minutes.
- The rules were improved after seeing the first result and then tested on the same kinds of error.
- Real transcripts contain recognition errors and unclear speakers, which this test leaves out.
