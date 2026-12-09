# trufflehog hits on the redacted session logs

`trufflehog filesystem trajectories --json --no-update` (3.100.1, verification on) over the redacted copy of 2026-12-09T06:36:22Z: 0 verified, 277 unverified. Every hit, never its value: the detector, the file, the line, where the matched text sits, and its shape. 241 are ids: 130 record ids Claude Code writes (`sessionId` 76, `uuid` 30, `parentUuid` 9, `requestRef` 6, `session_id` 4, `id` 4, `leafUuid` 1), 78 session log names or their first 8 characters in printed tables of earlier hits, 21 session log names or their first 8 characters as keys in a displayed diff of `redaction.json`, 8 session ids in tool output after the word `sessionId`, 3 UUIDs in diff lines of file edits, and 1 session log name in a file path inside a command. 21 are thinking-block signatures, 13 are 40-character git object ids, and 2 sit inside the base64 data of an image the Read tool returned. Session log names are UUIDs, and GitHub reads a UUID that follows the word for an npm detector as a legacy npm token, so the table names each file by an index (`S1`, `S2`, ...) and the index table comes first.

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
| S9 | `5e26afe8-6429-468e-a819-951391738077.jsonl` |
| S10 | `6a0a0aa1-a6de-4886-81c7-1946cad59806.jsonl` |
| S11 | `742f165b-d095-4a93-b2de-0c707e1030a8.jsonl` |
| S12 | `786aaf3c-15f4-48c4-87ab-4ed0919ac13c.jsonl` |
| S13 | `7d5088ce-d9c2-4222-976f-ee09585ea7f8.jsonl` |
| S14 | `86e7282e-09dd-43d0-a4fb-638c33099ed0.jsonl` |
| S15 | `ab9eda7d-7ca0-4921-a107-cecd9d07874c.jsonl` |
| S16 | `ca92cac2-eb78-411e-997f-1183d4eb9c4a.jsonl` |
| S17 | `d3e2a18e-04a6-4ef9-a065-51833044f8b5.jsonl` |
| S18 | `d644b512-6b2e-4ffe-a665-f5146b1ae1b9.jsonl` |
| S19 | `eb669695-fea9-4019-a46d-33c73758d720.jsonl` |
| S20 | `fc0fdcea-8218-437b-b0b3-0bd0193eebe4.jsonl` |
| S21 | `fc6c3c30-56d5-49f1-85da-176165b4b050.jsonl` |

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
| 12 | Box | S10 | 4050 | the `signature` of a thinking block, an opaque blob the API returns | 32 chars, base64 or id | signature blob |
| 13 | Box | S10 | 4053 | the `signature` of a thinking block, an opaque blob the API returns | 32 chars, base64 or id | signature blob |
| 14 | Box | S16 | 1052 | the `signature` of a thinking block, an opaque blob the API returns | 32 chars, base64 or id | signature blob |
| 15 | Circle | S1 | 111 | a 40-character hex id in `content` text, after `base_commit` | 40 hex | hash |
| 16 | Circle | S2 | 85 | a 40-character hex id in `content` text, after `base_commit` | 40 hex | hash |
| 17 | Circle | S5 | 1078 | a 40-character hex id in `command` text, after `halo` | 40 hex | hash |
| 18 | Circle | S5 | 1079 | a 40-character hex id in `content` text, after `halo` | 40 hex | hash |
| 19 | Circle | S5 | 1136 | a 40-character hex id in `command` text, after `blob` | 40 hex | hash |
| 20 | Circle | S5 | 1437 | a 40-character hex id in `content` text, after `blob` | 40 hex | hash |
| 21 | Circle | S5 | 1499 | a 40-character hex id in `text` text, after `blob` | 40 hex | hash |
| 22 | Circle | S5 | 3624 | a 40-character hex id in `content` text, after `blob` | 40 hex | hash |
| 23 | Circle | S9 | 97 | a 40-character hex id in `content` text, after `base_commit` | 40 hex | hash |
| 24 | Circle | S10 | 2620 | a 40-character hex id in `content` text, after `whitecircle` | 40 hex | hash |
| 25 | Circle | S19 | 55 | a 40-character hex id in `content` text, after `blob` | 40 hex | hash |
| 26 | Circle | S19 | 113 | a 40-character hex id in `content` text, after `base_ok` | 40 hex | hash |
| 27 | Circle | S21 | 428 | a 40-character hex id in `content` text, after `base` | 40 hex | hash |
| 28 | Dockerhub | S2 | 63 | a session log's file name in a printed table of earlier hits, after `Dockerhub` | UUID | id |
| 29 | Dockerhub | S2 | 63 | a session log's file name in a printed table of earlier hits, after `Circle` | UUID | id |
| 30 | Dockerhub | S2 | 63 | a session log's file name in a printed table of earlier hits, after `Dockerhub` | UUID | id |
| 31 | Dockerhub | S2 | 63 | a session log's file name in a printed table of earlier hits, after `Dockerhub` | UUID | id |
| 32 | Dockerhub | S2 | 74 | a session log's file name in a printed table of earlier hits, after `Circle` | UUID | id |
| 33 | Dockerhub | S2 | 74 | a session log's file name in a printed table of earlier hits, after `Dockerhub` | UUID | id |
| 34 | Dockerhub | S2 | 74 | a session log's file name in a printed table of earlier hits, after `Dockerhub` | UUID | id |
| 35 | Dockerhub | S2 | 74 | a session log's file name in a printed table of earlier hits, after `Dockerhub` | UUID | id |
| 36 | Dockerhub | S2 | 74 | a session log's file name in a printed table of earlier hits, after `Circle` | UUID | id |
| 37 | Dockerhub | S2 | 2706 | UUID in `lines` text, after `` | UUID | id |
| 38 | Dockerhub | S5 | 394 | the record field `uuid` Claude Code writes | UUID | id |
| 39 | Dockerhub | S5 | 968 | the record field `uuid` Claude Code writes | UUID | id |
| 40 | Dockerhub | S5 | 4942 | the record field `uuid` Claude Code writes | UUID | id |
| 41 | Dockerhub | S6 | 1766 | the record field `uuid` Claude Code writes | UUID | id |
| 42 | Dockerhub | S7 | 645 | the record field `uuid` Claude Code writes | UUID | id |
| 43 | Dockerhub | S7 | 646 | the record field `parentUuid` Claude Code writes | UUID | id |
| 44 | Dockerhub | S7 | 651 | the record field `uuid` Claude Code writes | UUID | id |
| 45 | Dockerhub | S7 | 653 | the record field `leafUuid` Claude Code writes | UUID | id |
| 46 | Dockerhub | S7 | 1642 | the record field `sessionId` Claude Code writes | UUID | id |
| 47 | Dockerhub | S7 | 1647 | the record field `sessionId` Claude Code writes | UUID | id |
| 48 | Dockerhub | S7 | 1658 | the record field `sessionId` Claude Code writes | UUID | id |
| 49 | Dockerhub | S7 | 1658 | the record field `sessionId` Claude Code writes | UUID | id |
| 50 | Dockerhub | S7 | 1662 | the record field `sessionId` Claude Code writes | UUID | id |
| 51 | Dockerhub | S7 | 1667 | the record field `sessionId` Claude Code writes | UUID | id |
| 52 | Dockerhub | S7 | 1667 | the record field `sessionId` Claude Code writes | UUID | id |
| 53 | Dockerhub | S7 | 1739 | the record field `sessionId` Claude Code writes | UUID | id |
| 54 | Dockerhub | S7 | 1744 | the record field `sessionId` Claude Code writes | UUID | id |
| 55 | Dockerhub | S9 | 84 | a session log's file name in a printed table of earlier hits, after `Dockerhub` | UUID | id |
| 56 | Dockerhub | S9 | 84 | a session log's file name in a printed table of earlier hits, after `Circle` | UUID | id |
| 57 | Dockerhub | S9 | 84 | a session log's file name in a printed table of earlier hits, after `Dockerhub` | UUID | id |
| 58 | Dockerhub | S9 | 84 | a session log's file name in a printed table of earlier hits, after `Circle` | UUID | id |
| 59 | Dockerhub | S9 | 84 | a session log's file name in a printed table of earlier hits, after `Circle` | UUID | id |
| 60 | Dockerhub | S15 | 1219 | the record field `uuid` Claude Code writes | UUID | id |
| 61 | Dockerhub | S19 | 703 | the record field `uuid` Claude Code writes | UUID | id |
| 62 | Dockerhub | S19 | 939 | the record field `uuid` Claude Code writes | UUID | id |
| 63 | Dockerhub | S19 | 939 | the record field `uuid` Claude Code writes | UUID | id |
| 64 | Dockerhub | S19 | 1083 | the record field `uuid` Claude Code writes | UUID | id |
| 65 | Dockerhub | S19 | 1429 | the record field `uuid` Claude Code writes | UUID | id |
| 66 | Dockerhub | S19 | 1429 | the record field `uuid` Claude Code writes | UUID | id |
| 67 | Dockerhub | S19 | 1429 | the record field `uuid` Claude Code writes | UUID | id |
| 68 | Dockerhub | S19 | 1430 | the record field `parentUuid` Claude Code writes | UUID | id |
| 69 | Dockerhub | S19 | 1479 | the record field `uuid` Claude Code writes | UUID | id |
| 70 | Dockerhub | S19 | 1479 | the record field `uuid` Claude Code writes | UUID | id |
| 71 | Dockerhub | S19 | 1480 | the record field `parentUuid` Claude Code writes | UUID | id |
| 72 | Dockerhub | S19 | 1480 | the record field `parentUuid` Claude Code writes | UUID | id |
| 73 | Dockerhub | S19 | 1911 | the record field `session_id` Claude Code writes | UUID | id |
| 74 | Dockerhub | S19 | 1923 | the record field `sessionId` Claude Code writes | UUID | id |
| 75 | Dockerhub | S19 | 1927 | the record field `session_id` Claude Code writes | UUID | id |
| 76 | Dockerhub | S19 | 1934 | the record field `session_id` Claude Code writes | UUID | id |
| 77 | Dockerhub | S19 | 2277 | the record field `uuid` Claude Code writes | UUID | id |
| 78 | Miro | S10 | 683 | the `signature` of a thinking block, an opaque blob the API returns | 27 chars, base64 or id | signature blob |
| 79 | Miro | S10 | 692 | the `signature` of a thinking block, an opaque blob the API returns | 27 chars, base64 or id | signature blob |
| 80 | NexmoApiKey | S2 | 63 | a session log's file name in a printed table of earlier hits, after `Box` | 8 hex | id |
| 81 | NexmoApiKey | S2 | 74 | a session log's file name in a printed table of earlier hits, after `Box` | 8 hex | id |
| 82 | NexmoApiKey | S2 | 2706 | 8 hex in `lines` text, after `` | 8 hex | id |
| 83 | NexmoApiKey | S2 | 2706 | 8 hex in `lines` text, after `` | 8 hex | id |
| 84 | NexmoApiKey | S2 | 2706 | 8 hex in `lines` text, after `` | 8 hex | id |
| 85 | NexmoApiKey | S2 | 2706 | 8 hex in `lines` text, after `` | 8 hex | id |
| 86 | NexmoApiKey | S9 | 84 | a session log's file name in a printed table of earlier hits, after `Box` | 8 hex | id |
| 87 | NexmoApiKey | S9 | 84 | a session log's file name in a printed table of earlier hits, after `Circle` | 8 hex | id |
| 88 | NexmoApiKey | S9 | 84 | a session log's file name in a printed table of earlier hits, after `Circle` | 8 hex | id |
| 89 | NexmoApiKey | S9 | 84 | a session log's file name in a printed table of earlier hits, after `Box` | 8 hex | id |
| 90 | NexmoApiKey | S10 | 1573 | the record field `id` Claude Code writes | 8 hex | id |
| 91 | NexmoApiKey | S10 | 1580 | the record field `requestRef` Claude Code writes | 8 hex | id |
| 92 | NpmToken | S2 | 63 | a session log's file name in a printed table of earlier hits, after `NpmToken` | UUID | id |
| 93 | NpmToken | S2 | 63 | a session log's file name in a printed table of earlier hits, after `NpmToken` | UUID | id |
| 94 | NpmToken | S2 | 63 | a session log's file name in a printed table of earlier hits, after `NpmToken` | UUID | id |
| 95 | NpmToken | S2 | 63 | a session log's file name in a printed table of earlier hits, after `Circle` | UUID | id |
| 96 | NpmToken | S2 | 63 | a session log's file name in a printed table of earlier hits, after `Box` | UUID | id |
| 97 | NpmToken | S2 | 63 | a session log's file name in a printed table of earlier hits, after `NpmToken` | UUID | id |
| 98 | NpmToken | S2 | 63 | a session log's file name in a printed table of earlier hits, after `Box` | UUID | id |
| 99 | NpmToken | S2 | 63 | a session log's file name in a printed table of earlier hits, after `Dockerhub` | UUID | id |
| 100 | NpmToken | S2 | 63 | a session log's file name in a printed table of earlier hits, after `Dockerhub` | UUID | id |
| 101 | NpmToken | S2 | 63 | a session log's file name in a printed table of earlier hits, after `NpmToken` | UUID | id |
| 102 | NpmToken | S2 | 63 | a session log's file name in a printed table of earlier hits, after `NpmToken` | UUID | id |
| 103 | NpmToken | S2 | 74 | a session log's file name in a printed table of earlier hits, after `Box` | UUID | id |
| 104 | NpmToken | S2 | 74 | a session log's file name in a printed table of earlier hits, after `NpmToken` | UUID | id |
| 105 | NpmToken | S2 | 74 | a session log's file name in a printed table of earlier hits, after `NpmToken` | UUID | id |
| 106 | NpmToken | S2 | 74 | a session log's file name in a printed table of earlier hits, after `Box` | UUID | id |
| 107 | NpmToken | S2 | 74 | a session log's file name in a printed table of earlier hits, after `NpmToken` | UUID | id |
| 108 | NpmToken | S2 | 74 | a session log's file name in a printed table of earlier hits, after `NpmToken` | UUID | id |
| 109 | NpmToken | S2 | 74 | a session log's file name in a printed table of earlier hits, after `Circle` | UUID | id |
| 110 | NpmToken | S2 | 74 | a session log's file name in a printed table of earlier hits, after `Dockerhub` | UUID | id |
| 111 | NpmToken | S2 | 74 | a session log's file name in a printed table of earlier hits, after `Dockerhub` | UUID | id |
| 112 | NpmToken | S2 | 74 | a session log's file name in a printed table of earlier hits, after `NpmToken` | UUID | id |
| 113 | NpmToken | S2 | 74 | a session log's file name in a printed table of earlier hits, after `NpmToken` | UUID | id |
| 114 | NpmToken | S2 | 2706 | UUID in `lines` text, after `` | UUID | id |
| 115 | NpmToken | S2 | 2706 | UUID in `lines` text, after `` | UUID | id |
| 116 | NpmToken | S2 | 2706 | UUID in `lines` text, after `` | UUID | id |
| 117 | NpmToken | S2 | 2706 | UUID in `lines` text, after `` | UUID | id |
| 118 | NpmToken | S2 | 2706 | UUID in `lines` text, after `` | UUID | id |
| 119 | NpmToken | S2 | 2706 | UUID in `lines` text, after `` | UUID | id |
| 120 | NpmToken | S2 | 2706 | UUID in `lines` text, after `` | UUID | id |
| 121 | NpmToken | S2 | 2706 | UUID in `lines` text, after `` | UUID | id |
| 122 | NpmToken | S2 | 2706 | UUID in `lines` text, after `` | UUID | id |
| 123 | NpmToken | S2 | 2706 | UUID in `lines` text, after `` | UUID | id |
| 124 | NpmToken | S2 | 2706 | UUID in `lines` text, after `` | UUID | id |
| 125 | NpmToken | S2 | 2706 | UUID in `lines` text, after `` | UUID | id |
| 126 | NpmToken | S2 | 2898 | a session log's file name in a printed table of earlier hits, after `NpmToken` | UUID | id |
| 127 | NpmToken | S3 | 1920 | the record field `id` Claude Code writes | UUID | id |
| 128 | NpmToken | S3 | 1924 | the record field `uuid` Claude Code writes | UUID | id |
| 129 | NpmToken | S3 | 1925 | the record field `id` Claude Code writes | UUID | id |
| 130 | NpmToken | S3 | 1929 | the record field `requestRef` Claude Code writes | UUID | id |
| 131 | NpmToken | S3 | 1940 | the record field `parentUuid` Claude Code writes | UUID | id |
| 132 | NpmToken | S3 | 2729 | the record field `uuid` Claude Code writes | UUID | id |
| 133 | NpmToken | S5 | 1003 | the record field `requestRef` Claude Code writes | UUID | id |
| 134 | NpmToken | S5 | 1626 | the record field `requestRef` Claude Code writes | UUID | id |
| 135 | NpmToken | S5 | 4714 | the record field `uuid` Claude Code writes | UUID | id |
| 136 | NpmToken | S6 | 165 | the record field `parentUuid` Claude Code writes | UUID | id |
| 137 | NpmToken | S6 | 388 | the record field `uuid` Claude Code writes | UUID | id |
| 138 | NpmToken | S7 | 2204 | the record field `uuid` Claude Code writes | UUID | id |
| 139 | NpmToken | S7 | 2207 | the record field `parentUuid` Claude Code writes | UUID | id |
| 140 | NpmToken | S7 | 2730 | the record field `uuid` Claude Code writes | UUID | id |
| 141 | NpmToken | S7 | 2733 | the record field `parentUuid` Claude Code writes | UUID | id |
| 142 | NpmToken | S8 | 1375 | the record field `requestRef` Claude Code writes | UUID | id |
| 143 | NpmToken | S9 | 84 | a session log's file name in a printed table of earlier hits, after `NpmToken` | UUID | id |
| 144 | NpmToken | S9 | 84 | a session log's file name in a printed table of earlier hits, after `Circle` | UUID | id |
| 145 | NpmToken | S9 | 84 | a session log's file name in a printed table of earlier hits, after `Box` | UUID | id |
| 146 | NpmToken | S9 | 84 | a session log's file name in a printed table of earlier hits, after `Circle` | UUID | id |
| 147 | NpmToken | S9 | 84 | a session log's file name in a printed table of earlier hits, after `Dockerhub` | UUID | id |
| 148 | NpmToken | S9 | 84 | a session log's file name in a printed table of earlier hits, after `Dockerhub` | UUID | id |
| 149 | NpmToken | S9 | 84 | a session log's file name in a printed table of earlier hits, after `NpmToken` | UUID | id |
| 150 | NpmToken | S9 | 84 | a session log's file name in a printed table of earlier hits, after `NpmToken` | UUID | id |
| 151 | NpmToken | S9 | 84 | a session log's file name in a printed table of earlier hits, after `NpmToken` | UUID | id |
| 152 | NpmToken | S9 | 84 | a session log's file name in a printed table of earlier hits, after `NpmToken` | UUID | id |
| 153 | NpmToken | S9 | 84 | a session log's file name in a printed table of earlier hits, after `Box` | UUID | id |
| 154 | NpmToken | S9 | 84 | a session log's file name in a printed table of earlier hits, after `NpmToken` | UUID | id |
| 155 | NpmToken | S11 | 28 | the record field `sessionId` Claude Code writes | UUID | id |
| 156 | NpmToken | S11 | 40 | the record field `sessionId` Claude Code writes | UUID | id |
| 157 | NpmToken | S11 | 52 | the record field `session_id` Claude Code writes | UUID | id |
| 158 | NpmToken | S11 | 53 | a session log's file name in a printed table of earlier hits, after `NpmToken` | UUID | id |
| 159 | NpmToken | S11 | 53 | a session log's file name in a printed table of earlier hits, after `NpmToken` | UUID | id |
| 160 | NpmToken | S11 | 53 | a session log's file name in a printed table of earlier hits, after `NpmToken` | UUID | id |
| 161 | NpmToken | S11 | 53 | a session log's file name in a printed table of earlier hits, after `NpmToken` | UUID | id |
| 162 | NpmToken | S11 | 53 | a session log's file name in a printed table of earlier hits, after `NpmToken` | UUID | id |
| 163 | NpmToken | S11 | 53 | a session log's file name in a printed table of earlier hits, after `NpmToken` | UUID | id |
| 164 | NpmToken | S11 | 53 | a session log's file name in a printed table of earlier hits, after `NpmToken` | UUID | id |
| 165 | NpmToken | S11 | 53 | a session log's file name in a printed table of earlier hits, after `NpmToken` | UUID | id |
| 166 | NpmToken | S11 | 53 | a session log's file name in a printed table of earlier hits, after `NpmToken` | UUID | id |
| 167 | NpmToken | S11 | 53 | a session log's file name in a printed table of earlier hits, after `NpmToken` | UUID | id |
| 168 | NpmToken | S11 | 53 | a session log's file name in a printed table of earlier hits, after `NpmToken` | UUID | id |
| 169 | NpmToken | S11 | 53 | the record field `sessionId` Claude Code writes | UUID | id |
| 170 | NpmToken | S11 | 73 | the record field `sessionId` Claude Code writes | UUID | id |
| 171 | NpmToken | S11 | 98 | the record field `sessionId` Claude Code writes | UUID | id |
| 172 | NpmToken | S11 | 103 | the record field `sessionId` Claude Code writes | UUID | id |
| 173 | NpmToken | S11 | 120 | the record field `sessionId` Claude Code writes | UUID | id |
| 174 | NpmToken | S11 | 137 | the record field `sessionId` Claude Code writes | UUID | id |
| 175 | NpmToken | S11 | 166 | the record field `sessionId` Claude Code writes | UUID | id |
| 176 | NpmToken | S11 | 184 | a session log's file name in a printed table of earlier hits, after `NpmToken` | UUID | id |
| 177 | NpmToken | S11 | 184 | a session log's file name in a printed table of earlier hits, after `NpmToken` | UUID | id |
| 178 | NpmToken | S11 | 184 | a session log's file name in a printed table of earlier hits, after `NpmToken` | UUID | id |
| 179 | NpmToken | S11 | 187 | the record field `sessionId` Claude Code writes | UUID | id |
| 180 | NpmToken | S11 | 190 | the record field `sessionId` Claude Code writes | UUID | id |
| 181 | NpmToken | S11 | 210 | the record field `sessionId` Claude Code writes | UUID | id |
| 182 | NpmToken | S11 | 217 | the record field `sessionId` Claude Code writes | UUID | id |
| 183 | NpmToken | S11 | 241 | the record field `sessionId` Claude Code writes | UUID | id |
| 184 | NpmToken | S11 | 273 | the record field `sessionId` Claude Code writes | UUID | id |
| 185 | NpmToken | S11 | 300 | the record field `sessionId` Claude Code writes | UUID | id |
| 186 | NpmToken | S11 | 304 | the record field `sessionId` Claude Code writes | UUID | id |
| 187 | NpmToken | S11 | 330 | the record field `sessionId` Claude Code writes | UUID | id |
| 188 | NpmToken | S11 | 357 | the record field `sessionId` Claude Code writes | UUID | id |
| 189 | NpmToken | S11 | 376 | the record field `sessionId` Claude Code writes | UUID | id |
| 190 | NpmToken | S11 | 379 | the record field `sessionId` Claude Code writes | UUID | id |
| 191 | NpmToken | S11 | 400 | the record field `sessionId` Claude Code writes | UUID | id |
| 192 | NpmToken | S11 | 422 | the record field `sessionId` Claude Code writes | UUID | id |
| 193 | NpmToken | S11 | 449 | the record field `sessionId` Claude Code writes | UUID | id |
| 194 | NpmToken | S11 | 453 | the record field `sessionId` Claude Code writes | UUID | id |
| 195 | NpmToken | S11 | 467 | the record field `sessionId` Claude Code writes | UUID | id |
| 196 | NpmToken | S11 | 482 | the record field `sessionId` Claude Code writes | UUID | id |
| 197 | NpmToken | S11 | 504 | the record field `sessionId` Claude Code writes | UUID | id |
| 198 | NpmToken | S11 | 522 | the record field `sessionId` Claude Code writes | UUID | id |
| 199 | NpmToken | S11 | 527 | the record field `sessionId` Claude Code writes | UUID | id |
| 200 | NpmToken | S11 | 557 | the record field `sessionId` Claude Code writes | UUID | id |
| 201 | NpmToken | S11 | 580 | the record field `sessionId` Claude Code writes | UUID | id |
| 202 | NpmToken | S11 | 585 | the record field `sessionId` Claude Code writes | UUID | id |
| 203 | NpmToken | S11 | 609 | the record field `sessionId` Claude Code writes | UUID | id |
| 204 | NpmToken | S11 | 627 | the record field `sessionId` Claude Code writes | UUID | id |
| 205 | NpmToken | S11 | 646 | the record field `sessionId` Claude Code writes | UUID | id |
| 206 | NpmToken | S11 | 671 | the record field `sessionId` Claude Code writes | UUID | id |
| 207 | NpmToken | S11 | 675 | the record field `sessionId` Claude Code writes | UUID | id |
| 208 | NpmToken | S11 | 697 | the record field `sessionId` Claude Code writes | UUID | id |
| 209 | NpmToken | S11 | 716 | the record field `sessionId` Claude Code writes | UUID | id |
| 210 | NpmToken | S11 | 721 | the record field `sessionId` Claude Code writes | UUID | id |
| 211 | NpmToken | S11 | 746 | the record field `sessionId` Claude Code writes | UUID | id |
| 212 | NpmToken | S11 | 764 | UUID in `command` text, after `trajectories` | UUID | id |
| 213 | NpmToken | S11 | 767 | the record field `sessionId` Claude Code writes | UUID | id |
| 214 | NpmToken | S11 | 787 | the record field `sessionId` Claude Code writes | UUID | id |
| 215 | NpmToken | S11 | 813 | the record field `sessionId` Claude Code writes | UUID | id |
| 216 | NpmToken | S11 | 835 | UUID in `lines` text, after `` | UUID | id |
| 217 | NpmToken | S11 | 838 | the record field `sessionId` Claude Code writes | UUID | id |
| 218 | NpmToken | S11 | 859 | the record field `sessionId` Claude Code writes | UUID | id |
| 219 | NpmToken | S11 | 879 | the record field `sessionId` Claude Code writes | UUID | id |
| 220 | NpmToken | S11 | 898 | the record field `sessionId` Claude Code writes | UUID | id |
| 221 | NpmToken | S11 | 928 | the record field `sessionId` Claude Code writes | UUID | id |
| 222 | NpmToken | S11 | 951 | the record field `sessionId` Claude Code writes | UUID | id |
| 223 | NpmToken | S11 | 977 | the record field `sessionId` Claude Code writes | UUID | id |
| 224 | NpmToken | S11 | 1003 | the record field `sessionId` Claude Code writes | UUID | id |
| 225 | NpmToken | S11 | 1009 | the record field `sessionId` Claude Code writes | UUID | id |
| 226 | NpmToken | S11 | 1032 | the record field `sessionId` Claude Code writes | UUID | id |
| 227 | NpmToken | S11 | 1056 | the record field `sessionId` Claude Code writes | UUID | id |
| 228 | NpmToken | S11 | 1090 | the record field `sessionId` Claude Code writes | UUID | id |
| 229 | NpmToken | S11 | 1113 | the record field `sessionId` Claude Code writes | UUID | id |
| 230 | NpmToken | S11 | 1128 | the record field `sessionId` Claude Code writes | UUID | id |
| 231 | NpmToken | S11 | 1149 | the record field `sessionId` Claude Code writes | UUID | id |
| 232 | NpmToken | S11 | 1154 | the record field `sessionId` Claude Code writes | UUID | id |
| 233 | NpmToken | S11 | 1174 | the record field `sessionId` Claude Code writes | UUID | id |
| 234 | NpmToken | S11 | 1201 | the record field `sessionId` Claude Code writes | UUID | id |
| 235 | NpmToken | S11 | 1204 | the record field `sessionId` Claude Code writes | UUID | id |
| 236 | NpmToken | S11 | 1236 | the record field `sessionId` Claude Code writes | UUID | id |
| 237 | NpmToken | S11 | 1238 | the record field `sessionId` Claude Code writes | UUID | id |
| 238 | NpmToken | S12 | 48 | the record field `id` Claude Code writes | UUID | id |
| 239 | NpmToken | S13 | 4925 | the record field `requestRef` Claude Code writes | UUID | id |
| 240 | NpmToken | S13 | 4926 | the record field `uuid` Claude Code writes | UUID | id |
| 241 | NpmToken | S14 | 91 | the record field `uuid` Claude Code writes | UUID | id |
| 242 | NpmToken | S16 | 141 | the record field `uuid` Claude Code writes | UUID | id |
| 243 | NpmToken | S16 | 145 | the record field `parentUuid` Claude Code writes | UUID | id |
| 244 | NpmToken | S18 | 1386 | UUID in `content` text, after `sessionId` | UUID | id |
| 245 | NpmToken | S18 | 1386 | UUID in `content` text, after `sessionId` | UUID | id |
| 246 | NpmToken | S18 | 1386 | UUID in `content` text, after `sessionId` | UUID | id |
| 247 | NpmToken | S18 | 1386 | UUID in `content` text, after `sessionId` | UUID | id |
| 248 | NpmToken | S18 | 1739 | UUID in `content` text, after `sessionId` | UUID | id |
| 249 | NpmToken | S18 | 1739 | UUID in `content` text, after `sessionId` | UUID | id |
| 250 | NpmToken | S18 | 1739 | UUID in `content` text, after `sessionId` | UUID | id |
| 251 | NpmToken | S18 | 1739 | UUID in `content` text, after `sessionId` | UUID | id |
| 252 | NpmToken | S20 | 1685 | the record field `uuid` Claude Code writes | UUID | id |
| 253 | Shortcut | S2 | 63 | a session log's file name in a printed table of earlier hits, after `NpmToken` | UUID | id |
| 254 | Shortcut | S2 | 63 | a session log's file name in a printed table of earlier hits, after `NpmToken` | UUID | id |
| 255 | Shortcut | S2 | 63 | a session log's file name in a printed table of earlier hits, after `Dockerhub` | UUID | id |
| 256 | Shortcut | S2 | 74 | a session log's file name in a printed table of earlier hits, after `NpmToken` | UUID | id |
| 257 | Shortcut | S2 | 74 | a session log's file name in a printed table of earlier hits, after `NpmToken` | UUID | id |
| 258 | Shortcut | S2 | 2706 | UUID in `lines` text, after `` | UUID | id |
| 259 | Shortcut | S2 | 2706 | UUID in `lines` text, after `` | UUID | id |
| 260 | Shortcut | S2 | 2706 | UUID in `lines` text, after `` | UUID | id |
| 261 | Shortcut | S9 | 84 | a session log's file name in a printed table of earlier hits, after `NpmToken` | UUID | id |
| 262 | Shortcut | S9 | 84 | a session log's file name in a printed table of earlier hits, after `Circle` | UUID | id |
| 263 | Shortcut | S9 | 84 | a session log's file name in a printed table of earlier hits, after `NpmToken` | UUID | id |
| 264 | Shortcut | S9 | 84 | a session log's file name in a printed table of earlier hits, after `Dockerhub` | UUID | id |
| 265 | Shortcut | S12 | 614 | UUID in `lines` text, after `false` | UUID | id |
| 266 | Shortcut | S12 | 708 | UUID in `commands` text, after `policies` | UUID | id |
| 267 | Shortcut | S12 | 738 | UUID in `lines` text, after `false` | UUID | id |
| 268 | Shortcut | S12 | 1145 | the record field `uuid` Claude Code writes | UUID | id |
| 269 | Shortcut | S13 | 1411 | the record field `uuid` Claude Code writes | UUID | id |
| 270 | Shortcut | S15 | 377 | the record field `uuid` Claude Code writes | UUID | id |
| 271 | SumoLogicKey | S11 | 501 | inside the base64 `data` of an image block (an image the Read tool returned) | 64 chars, base64 or id | image blob |
| 272 | SumoLogicKey | S11 | 503 | inside the base64 `data` of an image block (an image the Read tool returned) | 64 chars, base64 or id | image blob |
| 273 | TLy | S10 | 757 | the `signature` of a thinking block, an opaque blob the API returns | 60 chars, base64 or id | signature blob |
| 274 | TLy | S17 | 2432 | the `signature` of a thinking block, an opaque blob the API returns | 60 chars, base64 or id | signature blob |
| 275 | TLy | S17 | 2445 | the `signature` of a thinking block, an opaque blob the API returns | 60 chars, base64 or id | signature blob |
| 276 | TLy | S17 | 2758 | the `signature` of a thinking block, an opaque blob the API returns | 60 chars, base64 or id | signature blob |
| 277 | TLy | S17 | 3114 | the `signature` of a thinking block, an opaque blob the API returns | 60 chars, base64 or id | signature blob |
