# xRegistry working-draft editorial rules

<!-- words: backticks walkthrough -->

Use these rules when writing or reviewing specification drafts, design notes,
and human-readable descriptions in model sources. They supplement the
[contribution guide](../../docs/CONTRIBUTING.md#spec-formatting-conventions).
They do not define protocol behavior or change existing requirements.

## Requirements, explanation, and examples

### RULE-001: Write for the document's purpose

A specification can introduce a concept, explain why a rule exists, and
illustrate it with an example. Design notes and primers can explain
alternatives and tradeoffs. Keep proposed behavior distinguishable from
requirements the specification already defines.
### RULE-002: Use RFC 2119 keywords for requirements

Write them in uppercase, as in
[Core's notational conventions](../../core/spec.md#notational-conventions).
The uppercase keyword is enough; do not depend on emphasis to signal an
obligation. Use ordinary prose for explanations and imperatives for
walkthrough instructions. In a table or sequence governed by an explicit
requirement, make the scope clear rather than repeating the keyword in every
entry.
### RULE-003: Put examples where they help readers learn or apply a concept

Introduce the example and explain the relevant result. Use valid JSON for
concrete examples. Use the document's declared notation for placeholders,
members that need not appear, and sections left out for brevity. An example
can illustrate a requirement but cannot add one.

### RULE-004: Follow the surrounding document's format

Wrap prose at 80 columns where practical. Preserve its heading scheme,
notation, and defined terms. Use backticks for literal attribute names,
values, and operation names. When a generated artifact gets its description
from a model source, edit that source and regenerate the artifact rather
than editing the output alone.

## Write the behavior directly

### RULE-005: Name the actor and its action

Say who checks, maps, stores, returns, or reports a value. Missing input, a
conflict, or a state change can trigger an action; it does not perform it.
A field can still contain a value, a record can identify a Resource, and a
specification can define a rule.
### RULE-006: State the condition where it is easiest to apply

Put the actor first when a short condition qualifies one action. Put the
condition first when it establishes the scope of several actions,
distinguishes alternatives, or explains their order.
### RULE-007: Name the operation that fails and its result

Say which check fails, what the server or client reports, and what happens
to existing state if the rule specifies it. Preserve any separate retry
restriction or recovery behavior. Do not add an error or fallback during an
editorial rewrite.
### RULE-008: State when a default applies

Distinguish omitted input from explicit `null`, invalid input, and a
reference that cannot be resolved. Describe whether a value is available
separately from whether it is valid. An absent field in a representation
shows what the representation omits. Determine separately whether an
operation removed the field from its source.
### RULE-009: State scope and placement precisely

Name the owning entity, applicable operation, or exact reference target.
Remove a negative restatement only when it adds no distinct restriction,
exception, outcome, or obligation on another actor.
### RULE-010: Cut words that hide the outcome

Delete qualifiers that add no condition. Replace vague references to work,
excuses, invented values, or silent fallback with the actual operation and
result: which input the server rejects, what value it derives, or which data
it leaves unchanged. Keep qualifiers that restrict what triggers a result or
what proves a fact.

## Define terms and identify inputs

### RULE-011: Lead with the concept being defined

Introduce a parameter, attribute, or request object before relying on it.
Name the object or entity that owns a field where the short name is
ambiguous. Link to the definition rather than reproducing its field list.
Use an ordinary article when the name identifies the referent; use "this"
when the surrounding text identifies it.
### RULE-012: Use established xRegistry terms

Distinguish a Registry, Group, Resource, Version, and Meta entity. Keep
metadata distinct from document bytes, and requests and operations distinct
from their results. Expand a compressed phrase when it hides the actor,
operation, or relationship. Preserve conventional compounds such as
"read-only" and "non-normative", and leave formal identifiers and literal
examples unchanged.
### RULE-013: Distinguish identity, selection, and source

Say whether an input identifies a target or a rule selects one from several
candidates. If a reference resolves to another value, distinguish the
reference from its target. When a value comes from a declaration, name who
or what supplies it and state authorization and verification separately when
they affect use.
### RULE-014: Distinguish decoded values from their representations

Use the term "JSON string escaping" for alternate spellings of the same
decoded string. State whether a rule compares decoded values, serialized
bytes, or normalized text.

## Cite governing rules

### RULE-015: Link to the clause that defines inherited behavior

Say what the cited clause governs. For example, link to [Core's Version
Entity section](../../core/spec.md#version-entity) for the meaning of
`versionid`, then describe what the draft adds. Cite the relevant xRegistry
specification or external standard if it owns the rule instead of Core.
### RULE-016: Keep local rules and useful context

Do not copy inherited details when the link and its introduction tell the
reader what applies. Keep the local mapping, conditions, exceptions, and
examples needed to apply it. If a heading alone does not explain how the
following details fit together, open with a short sentence that supplies
that relationship.

## Wording

### RULE-017: State what applies

Define a thing by what it is or how it behaves. Delete a negative sentence
that merely repeats a positive assertion. If it supplies a distinct fact,
prefer a positive statement that preserves the same meaning and force.
Keep explicit prohibitions, exceptions, and failure guarantees when a
positive statement would blur or change them.

### RULE-018: Write first editions without change history

State what the specification defines in the present tense. Avoid words
such as "keeps", "remains", and "still" when they imply a comparison with
an earlier draft or edition. Use continuity language when it describes
observable behavior, such as an identifier staying stable after an update.

### RULE-019: Keep tooling out of specifications

Use examples to explain the model, wire format, or observable behavior.
Keep fixture descriptions, references to helper scripts and tests,
and commands for generating, running, or checking examples in supporting
documentation. State conformance in terms of what implementations do.
