# trufflehog hits on the redacted session logs

`trufflehog filesystem trajectories --json --no-update` (3.100.1, verification on) over the redacted copy of 2026-12-09T05:16:39Z: 0 verified, 221 unverified. Every hit, never its value: the detector, the file, the line, where the matched text sits, and its shape. 186 are ids: 102 record ids Claude Code writes (`sessionId` 48, `uuid` 30, `parentUuid` 9, `requestRef` 6, `session_id` 4, `id` 4, `leafUuid` 1), 53 session log names or their first 8 characters in printed tables of earlier hits, 20 session log names or their first 8 characters as keys in a displayed diff of `redaction.json`, 8 session ids in tool output after the word `sessionId`, and 3 UUIDs in diff lines of file edits. 21 are thinking-block signatures, 12 are 40-character git object ids, and 2 sit inside the base64 data of an image the Read tool returned. Session log names are UUIDs, and GitHub reads a UUID that follows the word for an npm detector as a legacy npm token, so the table names each file by an index (`S1`, `S2`, ...) and the index table comes first.

Files, by index:

| Index | File |
|---|---|
| S1 | `0d3ade59-c3aa-4659-8f55-9010e0ea300f.jsonl` |
| S2 | `21c568c8-8bf0-4760-83ba-4311607e8fec.jsonl` |
| S3 | `2847fc0e-dfde-4a01-993a-a5c57df267ea.jsonl` |
| S4 | `2b8c3fd0-cad5-4143-8724-2ad74f6a52c8.jsonl` |
| S5 | `2d4a2415-03dc-4416-923a-515a9ccdcbc3.jsonl` |
| S6 | `2e0acc79-fbfb-421f-89bf-722a3832de9f.jsonl` |
| S7 | `3e7c85b9-42d2-45bb-889b-3115c24cc041.jsonl` |
| S8 | `41606728-9a58-48bf-8d6c-be586180c84f.jsonl` |
| S9 | `6a0a0aa1-a6de-4886-81c7-1946cad59806.jsonl` |
| S10 | `742f165b-d095-4a93-b2de-0c707e1030a8.jsonl` |
| S11 | `786aaf3c-15f4-48c4-87ab-4ed0919ac13c.jsonl` |
| S12 | `7d5088ce-d9c2-4222-976f-ee09585ea7f8.jsonl` |
| S13 | `86e7282e-09dd-43d0-a4fb-638c33099ed0.jsonl` |
| S14 | `ab9eda7d-7ca0-4921-a107-cecd9d07874c.jsonl` |
| S15 | `ca92cac2-eb78-411e-997f-1183d4eb9c4a.jsonl` |
| S16 | `d3e2a18e-04a6-4ef9-a065-51833044f8b5.jsonl` |
| S17 | `d644b512-6b2e-4ffe-a665-f5146b1ae1b9.jsonl` |
| S18 | `eb669695-fea9-4019-a46d-33c73758d720.jsonl` |
| S19 | `fc0fdcea-8218-437b-b0b3-0bd0193eebe4.jsonl` |
| S20 | `fc6c3c30-56d5-49f1-85da-176165b4b050.jsonl` |

Hits:

| # | Detector | File | Line | Where the matched text sits | Matched text | Verdict |
|---|---|---|---|---|---|---|
| 1 | Box | S3 | 2139 | the `signature` of a thinking block, an opaque blob the API returns | 32 chars, base64 or id | signature blob |
| 2 | Box | S3 | 2143 | the `signature` of a thinking block, an opaque blob the API returns | 32 chars, base64 or id | signature blob |
| 3 | Box | S3 | 2352 | the `signature` of a thinking block, an opaque blob the API returns | 32 chars, base64 or id | signature blob |
| 4 | Box | S4 | 1209 | the `signature` of a thinking block, an opaque blob the API returns | 32 chars, base64 or id | signature blob |
| 5 | Box | S4 | 1213 | the `signature` of a thinking block, an opaque blob the API returns | 32 chars, base64 or id | signature blob |
| 6 | Box | S4 | 1400 | the `signature` of a thinking block, an opaque blob the API returns | 32 chars, base64 or id | signature blob |
| 7 | Box | S4 | 3042 | the `signature` of a thinking block, an opaque blob the API returns | 32 chars, base64 or id | signature blob |
| 8 | Box | S4 | 3045 | the `signature` of a thinking block, an opaque blob the API returns | 32 chars, base64 or id | signature blob |
| 9 | Box | S4 | 3350 | the `signature` of a thinking block, an opaque blob the API returns | 32 chars, base64 or id | signature blob |
| 10 | Box | S4 | 3999 | the `signature` of a thinking block, an opaque blob the API returns | 32 chars, base64 or id | signature blob |
| 11 | Box | S4 | 4008 | the `signature` of a thinking block, an opaque blob the API returns | 32 chars, base64 or id | signature blob |
| 12 | Box | S9 | 4050 | the `signature` of a thinking block, an opaque blob the API returns | 32 chars, base64 or id | signature blob |
| 13 | Box | S9 | 4053 | the `signature` of a thinking block, an opaque blob the API returns | 32 chars, base64 or id | signature blob |
| 14 | Box | S15 | 1052 | the `signature` of a thinking block, an opaque blob the API returns | 32 chars, base64 or id | signature blob |
| 15 | Circle | S1 | 111 | a 40-character hex id in `content` text, after `base_commit` | 40 hex | hash |
| 16 | Circle | S2 | 85 | a 40-character hex id in `content` text, after `base_commit` | 40 hex | hash |
| 17 | Circle | S5 | 1078 | a 40-character hex id in `command` text, after `halo` | 40 hex | hash |
| 18 | Circle | S5 | 1079 | a 40-character hex id in `content` text, after `halo` | 40 hex | hash |
| 19 | Circle | S5 | 1136 | a 40-character hex id in `command` text, after `blob` | 40 hex | hash |
| 20 | Circle | S5 | 1437 | a 40-character hex id in `content` text, after `blob` | 40 hex | hash |
| 21 | Circle | S5 | 1499 | a 40-character hex id in `text` text, after `blob` | 40 hex | hash |
| 22 | Circle | S5 | 3624 | a 40-character hex id in `content` text, after `blob` | 40 hex | hash |
| 23 | Circle | S9 | 2620 | a 40-character hex id in `content` text, after `whitecircle` | 40 hex | hash |
| 24 | Circle | S18 | 55 | a 40-character hex id in `content` text, after `blob` | 40 hex | hash |
| 25 | Circle | S18 | 113 | a 40-character hex id in `content` text, after `base_ok` | 40 hex | hash |
| 26 | Circle | S20 | 428 | a 40-character hex id in `content` text, after `base` | 40 hex | hash |
| 27 | Dockerhub | S2 | 63 | a session log's file name in a printed table of earlier hits, after `Dockerhub` | UUID | id |
| 28 | Dockerhub | S2 | 63 | a session log's file name in a printed table of earlier hits, after `Circle` | UUID | id |
| 29 | Dockerhub | S2 | 63 | a session log's file name in a printed table of earlier hits, after `Dockerhub` | UUID | id |
| 30 | Dockerhub | S2 | 63 | a session log's file name in a printed table of earlier hits, after `Dockerhub` | UUID | id |
| 31 | Dockerhub | S2 | 74 | a session log's file name in a printed table of earlier hits, after `Circle` | UUID | id |
| 32 | Dockerhub | S2 | 74 | a session log's file name in a printed table of earlier hits, after `Dockerhub` | UUID | id |
| 33 | Dockerhub | S2 | 74 | a session log's file name in a printed table of earlier hits, after `Dockerhub` | UUID | id |
| 34 | Dockerhub | S2 | 74 | a session log's file name in a printed table of earlier hits, after `Dockerhub` | UUID | id |
| 35 | Dockerhub | S2 | 74 | a session log's file name in a printed table of earlier hits, after `Circle` | UUID | id |
| 36 | Dockerhub | S2 | 2706 | UUID in `lines` text, after `` | UUID | id |
| 37 | Dockerhub | S5 | 394 | the record field `uuid` Claude Code writes | UUID | id |
| 38 | Dockerhub | S5 | 968 | the record field `uuid` Claude Code writes | UUID | id |
| 39 | Dockerhub | S5 | 4942 | the record field `uuid` Claude Code writes | UUID | id |
| 40 | Dockerhub | S6 | 1766 | the record field `uuid` Claude Code writes | UUID | id |
| 41 | Dockerhub | S7 | 645 | the record field `uuid` Claude Code writes | UUID | id |
| 42 | Dockerhub | S7 | 646 | the record field `parentUuid` Claude Code writes | UUID | id |
| 43 | Dockerhub | S7 | 651 | the record field `uuid` Claude Code writes | UUID | id |
| 44 | Dockerhub | S7 | 653 | the record field `leafUuid` Claude Code writes | UUID | id |
| 45 | Dockerhub | S7 | 1642 | the record field `sessionId` Claude Code writes | UUID | id |
| 46 | Dockerhub | S7 | 1647 | the record field `sessionId` Claude Code writes | UUID | id |
| 47 | Dockerhub | S7 | 1658 | the record field `sessionId` Claude Code writes | UUID | id |
| 48 | Dockerhub | S7 | 1658 | the record field `sessionId` Claude Code writes | UUID | id |
| 49 | Dockerhub | S7 | 1662 | the record field `sessionId` Claude Code writes | UUID | id |
| 50 | Dockerhub | S7 | 1667 | the record field `sessionId` Claude Code writes | UUID | id |
| 51 | Dockerhub | S7 | 1667 | the record field `sessionId` Claude Code writes | UUID | id |
| 52 | Dockerhub | S7 | 1739 | the record field `sessionId` Claude Code writes | UUID | id |
| 53 | Dockerhub | S7 | 1744 | the record field `sessionId` Claude Code writes | UUID | id |
| 54 | Dockerhub | S14 | 1219 | the record field `uuid` Claude Code writes | UUID | id |
| 55 | Dockerhub | S18 | 703 | the record field `uuid` Claude Code writes | UUID | id |
| 56 | Dockerhub | S18 | 939 | the record field `uuid` Claude Code writes | UUID | id |
| 57 | Dockerhub | S18 | 939 | the record field `uuid` Claude Code writes | UUID | id |
| 58 | Dockerhub | S18 | 1083 | the record field `uuid` Claude Code writes | UUID | id |
| 59 | Dockerhub | S18 | 1429 | the record field `uuid` Claude Code writes | UUID | id |
| 60 | Dockerhub | S18 | 1429 | the record field `uuid` Claude Code writes | UUID | id |
| 61 | Dockerhub | S18 | 1429 | the record field `uuid` Claude Code writes | UUID | id |
| 62 | Dockerhub | S18 | 1430 | the record field `parentUuid` Claude Code writes | UUID | id |
| 63 | Dockerhub | S18 | 1479 | the record field `uuid` Claude Code writes | UUID | id |
| 64 | Dockerhub | S18 | 1479 | the record field `uuid` Claude Code writes | UUID | id |
| 65 | Dockerhub | S18 | 1480 | the record field `parentUuid` Claude Code writes | UUID | id |
| 66 | Dockerhub | S18 | 1480 | the record field `parentUuid` Claude Code writes | UUID | id |
| 67 | Dockerhub | S18 | 1911 | the record field `session_id` Claude Code writes | UUID | id |
| 68 | Dockerhub | S18 | 1923 | the record field `sessionId` Claude Code writes | UUID | id |
| 69 | Dockerhub | S18 | 1927 | the record field `session_id` Claude Code writes | UUID | id |
| 70 | Dockerhub | S18 | 1934 | the record field `session_id` Claude Code writes | UUID | id |
| 71 | Dockerhub | S18 | 2277 | the record field `uuid` Claude Code writes | UUID | id |
| 72 | Miro | S9 | 683 | the `signature` of a thinking block, an opaque blob the API returns | 27 chars, base64 or id | signature blob |
| 73 | Miro | S9 | 692 | the `signature` of a thinking block, an opaque blob the API returns | 27 chars, base64 or id | signature blob |
| 74 | NexmoApiKey | S2 | 63 | a session log's file name in a printed table of earlier hits, after `Box` | 8 hex | id |
| 75 | NexmoApiKey | S2 | 74 | a session log's file name in a printed table of earlier hits, after `Box` | 8 hex | id |
| 76 | NexmoApiKey | S2 | 2706 | 8 hex in `lines` text, after `` | 8 hex | id |
| 77 | NexmoApiKey | S2 | 2706 | 8 hex in `lines` text, after `` | 8 hex | id |
| 78 | NexmoApiKey | S2 | 2706 | 8 hex in `lines` text, after `` | 8 hex | id |
| 79 | NexmoApiKey | S2 | 2706 | 8 hex in `lines` text, after `` | 8 hex | id |
| 80 | NexmoApiKey | S9 | 1573 | the record field `id` Claude Code writes | 8 hex | id |
| 81 | NexmoApiKey | S9 | 1580 | the record field `requestRef` Claude Code writes | 8 hex | id |
| 82 | NpmToken | S2 | 63 | a session log's file name in a printed table of earlier hits, after `NpmToken` | UUID | id |
| 83 | NpmToken | S2 | 63 | a session log's file name in a printed table of earlier hits, after `NpmToken` | UUID | id |
| 84 | NpmToken | S2 | 63 | a session log's file name in a printed table of earlier hits, after `Box` | UUID | id |
| 85 | NpmToken | S2 | 63 | a session log's file name in a printed table of earlier hits, after `NpmToken` | UUID | id |
| 86 | NpmToken | S2 | 63 | a session log's file name in a printed table of earlier hits, after `NpmToken` | UUID | id |
| 87 | NpmToken | S2 | 63 | a session log's file name in a printed table of earlier hits, after `Box` | UUID | id |
| 88 | NpmToken | S2 | 63 | a session log's file name in a printed table of earlier hits, after `Circle` | UUID | id |
| 89 | NpmToken | S2 | 63 | a session log's file name in a printed table of earlier hits, after `Dockerhub` | UUID | id |
| 90 | NpmToken | S2 | 63 | a session log's file name in a printed table of earlier hits, after `Dockerhub` | UUID | id |
| 91 | NpmToken | S2 | 63 | a session log's file name in a printed table of earlier hits, after `NpmToken` | UUID | id |
| 92 | NpmToken | S2 | 63 | a session log's file name in a printed table of earlier hits, after `NpmToken` | UUID | id |
| 93 | NpmToken | S2 | 74 | a session log's file name in a printed table of earlier hits, after `Box` | UUID | id |
| 94 | NpmToken | S2 | 74 | a session log's file name in a printed table of earlier hits, after `NpmToken` | UUID | id |
| 95 | NpmToken | S2 | 74 | a session log's file name in a printed table of earlier hits, after `NpmToken` | UUID | id |
| 96 | NpmToken | S2 | 74 | a session log's file name in a printed table of earlier hits, after `Circle` | UUID | id |
| 97 | NpmToken | S2 | 74 | a session log's file name in a printed table of earlier hits, after `Dockerhub` | UUID | id |
| 98 | NpmToken | S2 | 74 | a session log's file name in a printed table of earlier hits, after `Box` | UUID | id |
| 99 | NpmToken | S2 | 74 | a session log's file name in a printed table of earlier hits, after `NpmToken` | UUID | id |
| 100 | NpmToken | S2 | 74 | a session log's file name in a printed table of earlier hits, after `NpmToken` | UUID | id |
| 101 | NpmToken | S2 | 74 | a session log's file name in a printed table of earlier hits, after `Dockerhub` | UUID | id |
| 102 | NpmToken | S2 | 74 | a session log's file name in a printed table of earlier hits, after `NpmToken` | UUID | id |
| 103 | NpmToken | S2 | 74 | a session log's file name in a printed table of earlier hits, after `NpmToken` | UUID | id |
| 104 | NpmToken | S2 | 2706 | UUID in `lines` text, after `` | UUID | id |
| 105 | NpmToken | S2 | 2706 | UUID in `lines` text, after `` | UUID | id |
| 106 | NpmToken | S2 | 2706 | UUID in `lines` text, after `` | UUID | id |
| 107 | NpmToken | S2 | 2706 | UUID in `lines` text, after `` | UUID | id |
| 108 | NpmToken | S2 | 2706 | UUID in `lines` text, after `` | UUID | id |
| 109 | NpmToken | S2 | 2706 | UUID in `lines` text, after `` | UUID | id |
| 110 | NpmToken | S2 | 2706 | UUID in `lines` text, after `` | UUID | id |
| 111 | NpmToken | S2 | 2706 | UUID in `lines` text, after `` | UUID | id |
| 112 | NpmToken | S2 | 2706 | UUID in `lines` text, after `` | UUID | id |
| 113 | NpmToken | S2 | 2706 | UUID in `lines` text, after `` | UUID | id |
| 114 | NpmToken | S2 | 2706 | UUID in `lines` text, after `` | UUID | id |
| 115 | NpmToken | S2 | 2706 | UUID in `lines` text, after `` | UUID | id |
| 116 | NpmToken | S2 | 2898 | a session log's file name in a printed table of earlier hits, after `NpmToken` | UUID | id |
| 117 | NpmToken | S3 | 1920 | the record field `id` Claude Code writes | UUID | id |
| 118 | NpmToken | S3 | 1924 | the record field `uuid` Claude Code writes | UUID | id |
| 119 | NpmToken | S3 | 1925 | the record field `id` Claude Code writes | UUID | id |
| 120 | NpmToken | S3 | 1929 | the record field `requestRef` Claude Code writes | UUID | id |
| 121 | NpmToken | S3 | 1940 | the record field `parentUuid` Claude Code writes | UUID | id |
| 122 | NpmToken | S3 | 2729 | the record field `uuid` Claude Code writes | UUID | id |
| 123 | NpmToken | S5 | 1003 | the record field `requestRef` Claude Code writes | UUID | id |
| 124 | NpmToken | S5 | 1626 | the record field `requestRef` Claude Code writes | UUID | id |
| 125 | NpmToken | S5 | 4714 | the record field `uuid` Claude Code writes | UUID | id |
| 126 | NpmToken | S6 | 165 | the record field `parentUuid` Claude Code writes | UUID | id |
| 127 | NpmToken | S6 | 388 | the record field `uuid` Claude Code writes | UUID | id |
| 128 | NpmToken | S7 | 2204 | the record field `uuid` Claude Code writes | UUID | id |
| 129 | NpmToken | S7 | 2207 | the record field `parentUuid` Claude Code writes | UUID | id |
| 130 | NpmToken | S7 | 2730 | the record field `uuid` Claude Code writes | UUID | id |
| 131 | NpmToken | S7 | 2733 | the record field `parentUuid` Claude Code writes | UUID | id |
| 132 | NpmToken | S8 | 1375 | the record field `requestRef` Claude Code writes | UUID | id |
| 133 | NpmToken | S10 | 28 | the record field `sessionId` Claude Code writes | UUID | id |
| 134 | NpmToken | S10 | 40 | the record field `sessionId` Claude Code writes | UUID | id |
| 135 | NpmToken | S10 | 52 | the record field `session_id` Claude Code writes | UUID | id |
| 136 | NpmToken | S10 | 53 | a session log's file name in a printed table of earlier hits, after `NpmToken` | UUID | id |
| 137 | NpmToken | S10 | 53 | a session log's file name in a printed table of earlier hits, after `NpmToken` | UUID | id |
| 138 | NpmToken | S10 | 53 | a session log's file name in a printed table of earlier hits, after `NpmToken` | UUID | id |
| 139 | NpmToken | S10 | 53 | a session log's file name in a printed table of earlier hits, after `NpmToken` | UUID | id |
| 140 | NpmToken | S10 | 53 | a session log's file name in a printed table of earlier hits, after `NpmToken` | UUID | id |
| 141 | NpmToken | S10 | 53 | a session log's file name in a printed table of earlier hits, after `NpmToken` | UUID | id |
| 142 | NpmToken | S10 | 53 | a session log's file name in a printed table of earlier hits, after `NpmToken` | UUID | id |
| 143 | NpmToken | S10 | 53 | a session log's file name in a printed table of earlier hits, after `NpmToken` | UUID | id |
| 144 | NpmToken | S10 | 53 | a session log's file name in a printed table of earlier hits, after `NpmToken` | UUID | id |
| 145 | NpmToken | S10 | 53 | a session log's file name in a printed table of earlier hits, after `NpmToken` | UUID | id |
| 146 | NpmToken | S10 | 53 | a session log's file name in a printed table of earlier hits, after `NpmToken` | UUID | id |
| 147 | NpmToken | S10 | 53 | the record field `sessionId` Claude Code writes | UUID | id |
| 148 | NpmToken | S10 | 73 | the record field `sessionId` Claude Code writes | UUID | id |
| 149 | NpmToken | S10 | 98 | the record field `sessionId` Claude Code writes | UUID | id |
| 150 | NpmToken | S10 | 103 | the record field `sessionId` Claude Code writes | UUID | id |
| 151 | NpmToken | S10 | 120 | the record field `sessionId` Claude Code writes | UUID | id |
| 152 | NpmToken | S10 | 137 | the record field `sessionId` Claude Code writes | UUID | id |
| 153 | NpmToken | S10 | 166 | the record field `sessionId` Claude Code writes | UUID | id |
| 154 | NpmToken | S10 | 184 | a session log's file name in a printed table of earlier hits, after `NpmToken` | UUID | id |
| 155 | NpmToken | S10 | 184 | a session log's file name in a printed table of earlier hits, after `NpmToken` | UUID | id |
| 156 | NpmToken | S10 | 184 | a session log's file name in a printed table of earlier hits, after `NpmToken` | UUID | id |
| 157 | NpmToken | S10 | 187 | the record field `sessionId` Claude Code writes | UUID | id |
| 158 | NpmToken | S10 | 190 | the record field `sessionId` Claude Code writes | UUID | id |
| 159 | NpmToken | S10 | 210 | the record field `sessionId` Claude Code writes | UUID | id |
| 160 | NpmToken | S10 | 217 | the record field `sessionId` Claude Code writes | UUID | id |
| 161 | NpmToken | S10 | 241 | the record field `sessionId` Claude Code writes | UUID | id |
| 162 | NpmToken | S10 | 273 | the record field `sessionId` Claude Code writes | UUID | id |
| 163 | NpmToken | S10 | 300 | the record field `sessionId` Claude Code writes | UUID | id |
| 164 | NpmToken | S10 | 304 | the record field `sessionId` Claude Code writes | UUID | id |
| 165 | NpmToken | S10 | 330 | the record field `sessionId` Claude Code writes | UUID | id |
| 166 | NpmToken | S10 | 357 | the record field `sessionId` Claude Code writes | UUID | id |
| 167 | NpmToken | S10 | 376 | the record field `sessionId` Claude Code writes | UUID | id |
| 168 | NpmToken | S10 | 379 | the record field `sessionId` Claude Code writes | UUID | id |
| 169 | NpmToken | S10 | 400 | the record field `sessionId` Claude Code writes | UUID | id |
| 170 | NpmToken | S10 | 422 | the record field `sessionId` Claude Code writes | UUID | id |
| 171 | NpmToken | S10 | 449 | the record field `sessionId` Claude Code writes | UUID | id |
| 172 | NpmToken | S10 | 453 | the record field `sessionId` Claude Code writes | UUID | id |
| 173 | NpmToken | S10 | 467 | the record field `sessionId` Claude Code writes | UUID | id |
| 174 | NpmToken | S10 | 482 | the record field `sessionId` Claude Code writes | UUID | id |
| 175 | NpmToken | S10 | 504 | the record field `sessionId` Claude Code writes | UUID | id |
| 176 | NpmToken | S10 | 522 | the record field `sessionId` Claude Code writes | UUID | id |
| 177 | NpmToken | S10 | 527 | the record field `sessionId` Claude Code writes | UUID | id |
| 178 | NpmToken | S10 | 557 | the record field `sessionId` Claude Code writes | UUID | id |
| 179 | NpmToken | S10 | 580 | the record field `sessionId` Claude Code writes | UUID | id |
| 180 | NpmToken | S10 | 585 | the record field `sessionId` Claude Code writes | UUID | id |
| 181 | NpmToken | S10 | 609 | the record field `sessionId` Claude Code writes | UUID | id |
| 182 | NpmToken | S10 | 627 | the record field `sessionId` Claude Code writes | UUID | id |
| 183 | NpmToken | S10 | 646 | the record field `sessionId` Claude Code writes | UUID | id |
| 184 | NpmToken | S10 | 671 | the record field `sessionId` Claude Code writes | UUID | id |
| 185 | NpmToken | S10 | 675 | the record field `sessionId` Claude Code writes | UUID | id |
| 186 | NpmToken | S11 | 48 | the record field `id` Claude Code writes | UUID | id |
| 187 | NpmToken | S12 | 4925 | the record field `requestRef` Claude Code writes | UUID | id |
| 188 | NpmToken | S12 | 4926 | the record field `uuid` Claude Code writes | UUID | id |
| 189 | NpmToken | S13 | 91 | the record field `uuid` Claude Code writes | UUID | id |
| 190 | NpmToken | S15 | 141 | the record field `uuid` Claude Code writes | UUID | id |
| 191 | NpmToken | S15 | 145 | the record field `parentUuid` Claude Code writes | UUID | id |
| 192 | NpmToken | S17 | 1386 | UUID in `content` text, after `sessionId` | UUID | id |
| 193 | NpmToken | S17 | 1386 | UUID in `content` text, after `sessionId` | UUID | id |
| 194 | NpmToken | S17 | 1386 | UUID in `content` text, after `sessionId` | UUID | id |
| 195 | NpmToken | S17 | 1386 | UUID in `content` text, after `sessionId` | UUID | id |
| 196 | NpmToken | S17 | 1739 | UUID in `content` text, after `sessionId` | UUID | id |
| 197 | NpmToken | S17 | 1739 | UUID in `content` text, after `sessionId` | UUID | id |
| 198 | NpmToken | S17 | 1739 | UUID in `content` text, after `sessionId` | UUID | id |
| 199 | NpmToken | S17 | 1739 | UUID in `content` text, after `sessionId` | UUID | id |
| 200 | NpmToken | S19 | 1685 | the record field `uuid` Claude Code writes | UUID | id |
| 201 | Shortcut | S2 | 63 | a session log's file name in a printed table of earlier hits, after `NpmToken` | UUID | id |
| 202 | Shortcut | S2 | 63 | a session log's file name in a printed table of earlier hits, after `NpmToken` | UUID | id |
| 203 | Shortcut | S2 | 63 | a session log's file name in a printed table of earlier hits, after `Dockerhub` | UUID | id |
| 204 | Shortcut | S2 | 74 | a session log's file name in a printed table of earlier hits, after `NpmToken` | UUID | id |
| 205 | Shortcut | S2 | 74 | a session log's file name in a printed table of earlier hits, after `NpmToken` | UUID | id |
| 206 | Shortcut | S2 | 2706 | UUID in `lines` text, after `` | UUID | id |
| 207 | Shortcut | S2 | 2706 | UUID in `lines` text, after `` | UUID | id |
| 208 | Shortcut | S2 | 2706 | UUID in `lines` text, after `` | UUID | id |
| 209 | Shortcut | S11 | 614 | UUID in `lines` text, after `false` | UUID | id |
| 210 | Shortcut | S11 | 708 | UUID in `commands` text, after `policies` | UUID | id |
| 211 | Shortcut | S11 | 738 | UUID in `lines` text, after `false` | UUID | id |
| 212 | Shortcut | S11 | 1145 | the record field `uuid` Claude Code writes | UUID | id |
| 213 | Shortcut | S12 | 1411 | the record field `uuid` Claude Code writes | UUID | id |
| 214 | Shortcut | S14 | 377 | the record field `uuid` Claude Code writes | UUID | id |
| 215 | SumoLogicKey | S10 | 501 | inside the base64 `data` of an image block (an image the Read tool returned) | 64 chars, base64 or id | image blob |
| 216 | SumoLogicKey | S10 | 503 | inside the base64 `data` of an image block (an image the Read tool returned) | 64 chars, base64 or id | image blob |
| 217 | TLy | S9 | 757 | the `signature` of a thinking block, an opaque blob the API returns | 60 chars, base64 or id | signature blob |
| 218 | TLy | S16 | 2432 | the `signature` of a thinking block, an opaque blob the API returns | 60 chars, base64 or id | signature blob |
| 219 | TLy | S16 | 2445 | the `signature` of a thinking block, an opaque blob the API returns | 60 chars, base64 or id | signature blob |
| 220 | TLy | S16 | 2758 | the `signature` of a thinking block, an opaque blob the API returns | 60 chars, base64 or id | signature blob |
| 221 | TLy | S16 | 3114 | the `signature` of a thinking block, an opaque blob the API returns | 60 chars, base64 or id | signature blob |
