# Security policy

## Reporting a vulnerability

**Do not open a public issue for a security problem.**

Use GitHub's private vulnerability reporting:

1. Go to the **Security** tab of this repository.
2. Click **Report a vulnerability**.
3. Describe the problem, how to reproduce it, and what an attacker could do.

If private reporting is unavailable, contact the repository owner directly and ask for a
private channel before sending details.

Please include:

- the affected file or component,
- the version or commit,
- a minimal reproduction,
- the impact you believe it has.

**Never include real patient data, dataset clips, personal information, or credentials in
a report.** Use synthetic examples.

## What counts as a vulnerability

This is a research prototype handling camera data and alert delivery, so the realistic
threats are:

| Area | Example |
|---|---|
| Secret leakage | A credential, token or key committed to the repository |
| Unauthorised access | The event API accepting writes without authentication |
| Data exposure | An endpoint returning frames, images or personal data that should not exist |
| Path traversal | A crafted video path or config path reading outside the intended directory |
| Denial of service | A small input that hangs or crashes the pipeline or the service |
| Supply chain | A dependency or workflow that can be hijacked |
| Privacy bypass | The redaction toggle failing, or frames being written to disk when configured not to |

## What is not a vulnerability

These are known, documented limitations — please report them as ordinary issues:

- **Detection accuracy.** Missed falls and false alarms are the core research problem.
- **Severity score precision.** The 0–10 index is a transparent rule, not a measurement.
- **Dataset licence questions.** See [`docs/DATASETS.md`](docs/DATASETS.md).
- **Model behaviour on elderly subjects.** The public datasets contain actors under 30.
- **The system not being a medical device.** It does not claim to be one.

## Supported versions

This project is pre-release and has no supported version branches. Security fixes land on
`main`. There are no backports.

## Handling of data

The system is designed so that no raw video, frame or crop is persisted, and the event
store holds only skeletons, bounding boxes, timestamps and text. A report that
demonstrates this boundary can be crossed is a genuine vulnerability.

## Response

Best effort, by a small student team:

| Step | Target |
|---|---|
| Acknowledgement | 5 working days |
| Assessment | 10 working days |
| Fix on `main` | as soon as practical, with a note in the commit |

We will credit reporters in the fix commit unless asked not to.
