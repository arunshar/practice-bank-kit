"""A notebook cell that compares two prompts. It runs without an error, and its output is wrong.

Three bugs are planted in run_cell.
"""
from __future__ import annotations

import html
import re


def run_cell(templates, examples, labels, model):
    """Return the predictions of each template, in example order.

    Each template holds {text} where the escaped message goes. The same prompt text is
    never sent to the model twice.
    """
    known = {label.casefold(): label for label in labels}
    replies = {}
    predictions = {}
    for name, template in templates.items():
        predictions[name] = []
        prompt = template
        for example in examples:
            prompt = prompt.replace("{text}", html.escape(example.text, quote=False))
            if example.id not in replies:
                replies[example.id] = model(prompt)
            answer = re.search(r"<label>(.*?)</label>", replies[example.id], re.DOTALL)
            predictions[name].append(known.get(answer.group(1).strip().casefold()) if answer else None)
    return predictions


if __name__ == "__main__":
    from types import SimpleNamespace as Row

    LABELS = ["billing", "bug", "account", "other"]
    EXAMPLES = [
        Row(id="t01", label="billing", text="I was charged twice this month."),
        Row(id="t04", label="bug", text="The app crashes when I open settings."),
        Row(id="t07", label="account", text="I cannot sign in after the reset."),
        Row(id="t10", label="other", text="Do you have an office in Chicago?"),
    ]
    TEMPLATES = {
        "short": "Pick one label.\n<message>{text}</message>",
        "careful": "Think first, then pick one label.\n<message>{text}</message>",
    }
    WORDS = {"charged": "billing", "crashes": "bug", "sign in": "account"}

    def stub_model(prompt):
        """A stand-in for a model. Only the careful prompt makes it right every time."""
        label = next((name for word, name in WORDS.items() if word in prompt), "other")
        if "Think first" in prompt:
            return f"It could be <label>bug</label>, but no. <label>{label}</label>"
        return f"<label>{label if label != 'account' else 'other'}</label>"

    for name, got in run_cell(TEMPLATES, EXAMPLES, LABELS, stub_model).items():
        share = sum(p == e.label for p, e in zip(got, EXAMPLES)) / len(EXAMPLES)
        print(name, got, share)
