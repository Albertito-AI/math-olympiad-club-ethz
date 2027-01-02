# Olympiad problem bank · Reproducibility exercise

**A problem appears in the bank with a proposed solution. Is the proof ready for teaching?**

Use the [2 January 2027 source snapshot](https://github.com/Albertito-AI/math-olympiad-club-ethz/tree/3f60568fc559f214c55def895710049b7251f450). Write down your decision and the passage or value on which it depends before opening the guide.

<details>
<summary>Review the reasoning</summary>

Read the review status and known corrections. Solve a boundary case and identify the first step that needs justification.

**Boundary of the conclusion**
A rendered exercise can remain provisional.

</details>

## Find the evidence

- [README.md](https://github.com/Albertito-AI/math-olympiad-club-ethz/blob/3f60568fc559f214c55def895710049b7251f450/README.md)
- [problem-bank/README.md](https://github.com/Albertito-AI/math-olympiad-club-ethz/blob/3f60568fc559f214c55def895710049b7251f450/problem-bank/README.md)
- [problem-bank/checklist.md](https://github.com/Albertito-AI/math-olympiad-club-ethz/blob/3f60568fc559f214c55def895710049b7251f450/problem-bank/checklist.md)
- [problem-bank/known-errors.md](https://github.com/Albertito-AI/math-olympiad-club-ethz/blob/3f60568fc559f214c55def895710049b7251f450/problem-bank/known-errors.md)

## Compare the workflow

Compare the decision above with the upstream project at a recorded revision.

Use [math-olympiad-club-ethz/math-olympiad-club-ethz (upstream)](https://github.com/math-olympiad-club-ethz/math-olympiad-club-ethz) as the reference point. Keep inputs and scoring criteria fixed. Record errors before comparing elapsed times.

- **Measure** Correct decisions, number of manual lookups and time until the supporting record is found.
- **Scope** Compare the shared task only. A fork may add a companion that upstream does not supply.

This is a comparison design. It makes no claim of superiority.

## Check a local copy

The following command checks the selected bytes at the linked revision from the repository root using GNU coreutils. It reads local files only. If a file differs, check the revision and line endings before relying on it. A later revision may legitimately differ.

```sh
sha256sum --check <<'DIGESTS'
ceb22b8ea4f45fcb43f8fc7653238c38ada0242bf0a39d5ea03f00f5f2c78f9d  README.md
b85c80b8cc3ccca2432875cbb7779658d9b40c4a5a2be07b15b19ae35601589a  problem-bank/README.md
adada7fe7955b913cadfc1ae989174012f217f108ff5cbf5b6b6c096fcaf95c5  problem-bank/checklist.md
d82a1b55b7c2fc2156e18b54231f92a3150727e89717d3fb796a378b8d371b6e  problem-bank/known-errors.md
DIGESTS
```

These digests check the selected files. They cannot establish the correctness of a decision. Keep your source revision, evidence, decision and any unresolved issue together.
