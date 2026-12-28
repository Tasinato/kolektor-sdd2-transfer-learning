# TruffleHog historical PNG findings

The Box detector reported three unverified matches in embedded notebook PNG outputs.
The PNG payloads are identical. Inspection confirmed the matching text occurs
inside Base64 image data. External credential verification was disabled.

| Commit | File | Line |
| --- | --- | --- |
| 84a505fe22dd4a7554a6051d4f0328b7484fe199 | KolektorSDD2_DIO_Comparativo.ipynb | 1848 |
| a05dcb1eee64df7e1adaab87e7729c3ec08bec04 | Entrega_DIO_Transfer_Learning.ipynb | 959 |
| b8b7dab9bfd48ec3271f51d94abd6907fd345b80 | KolektorSDD2_DIO_Comparativo.ipynb | 948 |

The CI filter accepts only an unverified Box finding at these exact locations
when the raw match is within the image/png field and the decoded PNG SHA-256
matches the reviewed image. All other findings and scanner errors fail the job.
The image digest is 09f9cfdee1b0c21710ba2cc70f5d22d0d63ad6c4a9376327a4a8943b3571478f.

This is a narrow false-positive exception for immutable historical content.
Gitleaks remains enabled. Review the exception if the scanner or report format
changes. Do not publish raw reports or credential values.
