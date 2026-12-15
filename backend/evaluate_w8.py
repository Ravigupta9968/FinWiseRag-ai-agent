import evaluate

evaluate.QUESTIONS = [
    ("What tax rate applies to US source income of foreign persons?", {1}),
    ("Who must provide Form W-8BEN?", {2}),
    ("Which form should a foreign entity use instead of W-8BEN?", {2}),
    ("How long does Form W-8BEN remain valid?", {3}),
    ("Within how many days must a change in circumstances be reported?", {3, 9}),
    ("Who is the beneficial owner of income?", {4}),
    ("What is a recalcitrant account holder?", {5}),
    ("Who is a withholding agent?", {6}),
    ("What is line 6b used for?", {1, 7}),
    ("How can students claim treaty benefits on scholarship grants?", {8}),
    ("Is typing your name an electronic signature?", {8}),
    ("How long does it take to prepare the form?", {9}),
]

evaluate.main()