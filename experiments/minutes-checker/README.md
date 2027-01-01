# Can a simple script catch errors in AI meeting minutes?

15 December 2026, updated 31 December 2026

## Answer

Partly. The script reliably finds facts that were never said. Since 31 December it also gives hints about facts that were said but are used wrongly: a reversed decision, or two numbers that changed places. These hints come from word rules. On meetings written by someone else they found only 9 of 45 errors, so a person still has to compare the decisions with the transcript.

## Method

`run.py` makes short synthetic meetings and correct minutes, then plants one known error in each. There are 200 meetings for each kind of error, with a fixed random seed. The [checker](../../tests/check_minutes.py) compares the minutes with the transcript. It uses no AI model.

The first version of the checker missed wrong owners and wrong due dates. This experiment showed that, so two rules were added and the test was repeated. Two more rules followed on 31 December:

- **Swapped numbers.** Each number is kept with the words it counts, such as 45 and "guides". A hint appears when the minutes put a number with a unit that the transcript gives to another number.
- **Reversed decisions.** Words such as "approve" and "cancel" point for or against. A "not" before them turns the direction, "but" ends its reach, and questions and conditions are left out. A hint appears when the transcript says the opposite and shares more than half of the topic words of the shorter statement; the last statement counts.

The second rule follows the idea of ConText, as built in [medspaCy](https://github.com/medspacy/medspacy) (MIT, commit `b7bb7d8`) for clinical notes: a trigger word, its reach, and words that end it. The word lists and the code here are our own; nothing was copied.

## Results

| Planted error | First version, out of 200 | Current version, out of 200 |
|---|---:|---:|
| No error (false alarms) | 0 | 0 |
| Wrong number, never said | 200 | 200 |
| Invented quote | 200 | 200 |
| Owner missing | 200 | 200 |
| Wrong owner | 0 | 200 |
| Wrong due date | 0 | 200 |
| Two real numbers swapped | 0 | 200 |
| Decision reversed | 0 | 200 |

The template above always uses the same sentences. [cases.json](cases.json) has 40 short invented meetings in different words, each with correct minutes and most with one error:

| cases.json | Cases | Errors found | False alarms |
|---|---:|---:|---:|
| reversed | 18 | 16 | 0 |
| swapped | 12 | 10 | 0 |
| clean | 10 | - | 0 |

The rules were improved while looking at these 40 cases, so the result flatters them. An independent reviewer, another AI agent that had not seen the code, then wrote 60 more, [blind.json](blind.json). The first run is the fair result:

| blind.json | Cases | First run: errors found, false alarms | Now: errors found | Now: false alarms |
|---|---:|---:|---:|---:|
| reversed | 25 | 6, 0 | 5 | 0 |
| swapped | 20 | 3, 0 | 3 | 0 |
| clean | 15 | -, 1 | - | 0 |

After the first run the topic rule was made stricter to avoid false alarms, which costs one find. Everyday wording is the main gap: "turned it down", "let's do it", "gave us the green light". Longer word lists would only follow the cases already seen. Comparing meaning needs a language model, which this experiment has not tried.

## Limits

- Not found: a number without a counted word after it (dates, times, room numbers), a reversed decision inside the action table, a reversed statement without a decision word ("we can offer" and "we cannot offer"), and two numbers with the same unit that changed places ("from 9 to 4 percent").
- A hint can be wrong, for example when "keep the customers informed about the offer" follows a rejected offer. Read both sentences before changing the minutes.
- The word rules are for English only. Minutes in other languages get no hints of these two kinds.
- The 200 meetings of each kind follow one template, so those results are all or nothing. They show which kinds of error the rules cover, not how often the checker succeeds on real minutes.
- The rules were improved after seeing the first result and then tested on the same kinds of error.
- Real transcripts contain recognition errors and unclear speakers, which this test leaves out.
