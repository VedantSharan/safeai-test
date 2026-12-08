# Grounded or not

This offline checker reports whether a policy supports each claim in an AI answer and prints the matching policy text when it finds support. It uses the Python 3.10+ standard library.

## Run the examples

Each command takes a UTF-8 reference file and an answer string.

```sh
python checker.py examples/policy.txt "You have 30 days to return unopened items."
python checker.py examples/policy.txt "Return shipping is free."
python checker.py examples/policy.txt "Refunds are sent to the original payment method, and return shipping is free."
```

The first answer is supported by the return deadline in the policy. The second is unsupported because the policy gives no shipping terms. The third gets two verdicts. The refund claim is supported and the shipping claim is unsupported.

## Run the tests

```sh
python -m unittest -v
```

## How the checker works

The checker splits on sentence endings, semicolons, and line breaks. It skips questions and can split some independent clauses joined by `and` or `but`. It compares claims after normalizing case, spacing, and final punctuation. For supported return-deadline phrasings, it also compares the item description and the number of days extracted from the claim and the reference.

`UNSUPPORTED` means the checker found no match. The rules can miss valid paraphrases, and complex sentences can produce incorrect claim boundaries. One improvement would be to add more tested paraphrase patterns for other policy facts, such as where refunds are sent.
