# Pillow security assessment

## GHSA-rr9w-vmjp-9cg9

The [upstream advisory](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9) describes a
moderate availability issue in ImageMath integer division/modulo. A crafted
mode-I image and a matching arithmetic operation can crash the process.
The advisory listed no patched release at review on 2026-12-27.

## Assessment and scope

The project uses Pillow for image loading, mirroring, flipping, brightness and
contrast. Static inspection of project source and notebook code found no direct
ImageMath reference. This does not establish absence of indirect use.

The test suite blocks ImageMath evaluation entry points during exercised tests.
A source check flags direct references in source and notebook code cells.
These checks do not cover all dependencies, untested paths or native code.
Avoid processing untrusted images in privileged processes.

## Temporary exception

The CI dependency audit ignores only GHSA-rr9w-vmjp-9cg9 while Pillow is pinned
to 13.0.0, until 2027-01-27 UTC. The audit script fails closed when the date
or pin changes. Other advisories remain enabled. The exception represents
accepted residual risk for the current tested use, not a declaration of safety.

Before the review date, check the upstream advisory and release notes. When a
fixed release is available, update both requirements files, remove the
exception from security/audit_dependencies.py, run pytest, Bandit and pip-audit
without exclusions, and validate CI. If no release is available, reassess
exposure and explicitly document any new expiry before continuing.
