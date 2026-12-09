# trufflehog hits on the redacted session logs

`trufflehog filesystem trajectories --json --no-update` (3.100.1, verification on) over the redacted copy of 2026-12-09T01:44:47Z: 0 verified, 147 unverified. Every hit, never its value: the detector, the file, the line, where the matched text sits, and its shape. 114 are ids (the record ids Claude Code writes, session ids in tool output, and session log names in tables of earlier hits), 21 are thinking-block signatures (opaque blobs the API returns) and 12 are 40-character git object ids. None is a secret.

| # | Detector | File | Line | Where the matched text sits | Matched text | Verdict |
|---|---|---|---|---|---|---|
| 1 | Box | `2847fc0e-dfde-4a01-993a-a5c57df267ea.jsonl` | 2139 | the `signature` of a thinking block, an opaque blob the API returns | 32 chars, base64 or id | signature blob |
| 2 | Box | `2847fc0e-dfde-4a01-993a-a5c57df267ea.jsonl` | 2143 | the `signature` of a thinking block, an opaque blob the API returns | 32 chars, base64 or id | signature blob |
| 3 | Box | `2847fc0e-dfde-4a01-993a-a5c57df267ea.jsonl` | 2352 | the `signature` of a thinking block, an opaque blob the API returns | 32 chars, base64 or id | signature blob |
| 4 | Box | `2b8c3fd0-cad5-4143-8724-2ad74f6a52c8.jsonl` | 1209 | the `signature` of a thinking block, an opaque blob the API returns | 32 chars, base64 or id | signature blob |
| 5 | Box | `2b8c3fd0-cad5-4143-8724-2ad74f6a52c8.jsonl` | 1213 | the `signature` of a thinking block, an opaque blob the API returns | 32 chars, base64 or id | signature blob |
| 6 | Box | `2b8c3fd0-cad5-4143-8724-2ad74f6a52c8.jsonl` | 1400 | the `signature` of a thinking block, an opaque blob the API returns | 32 chars, base64 or id | signature blob |
| 7 | Box | `2b8c3fd0-cad5-4143-8724-2ad74f6a52c8.jsonl` | 3042 | the `signature` of a thinking block, an opaque blob the API returns | 32 chars, base64 or id | signature blob |
| 8 | Box | `2b8c3fd0-cad5-4143-8724-2ad74f6a52c8.jsonl` | 3045 | the `signature` of a thinking block, an opaque blob the API returns | 32 chars, base64 or id | signature blob |
| 9 | Box | `2b8c3fd0-cad5-4143-8724-2ad74f6a52c8.jsonl` | 3350 | the `signature` of a thinking block, an opaque blob the API returns | 32 chars, base64 or id | signature blob |
| 10 | Box | `2b8c3fd0-cad5-4143-8724-2ad74f6a52c8.jsonl` | 3999 | the `signature` of a thinking block, an opaque blob the API returns | 32 chars, base64 or id | signature blob |
| 11 | Box | `2b8c3fd0-cad5-4143-8724-2ad74f6a52c8.jsonl` | 4008 | the `signature` of a thinking block, an opaque blob the API returns | 32 chars, base64 or id | signature blob |
| 12 | Box | `6a0a0aa1-a6de-4886-81c7-1946cad59806.jsonl` | 4050 | the `signature` of a thinking block, an opaque blob the API returns | 32 chars, base64 or id | signature blob |
| 13 | Box | `6a0a0aa1-a6de-4886-81c7-1946cad59806.jsonl` | 4053 | the `signature` of a thinking block, an opaque blob the API returns | 32 chars, base64 or id | signature blob |
| 14 | Box | `ca92cac2-eb78-411e-997f-1183d4eb9c4a.jsonl` | 1052 | the `signature` of a thinking block, an opaque blob the API returns | 32 chars, base64 or id | signature blob |
| 15 | Circle | `0d3ade59-c3aa-4659-8f55-9010e0ea300f.jsonl` | 111 | a 40-character hex id in `content` text, after `base_commit` | 40 hex | hash |
| 16 | Circle | `21c568c8-8bf0-4760-83ba-4311607e8fec.jsonl` | 85 | a 40-character hex id in `content` text, after `base_commit` | 40 hex | hash |
| 17 | Circle | `2d4a2415-03dc-4416-923a-515a9ccdcbc3.jsonl` | 1078 | a 40-character hex id in `command` text, after `halo` | 40 hex | hash |
| 18 | Circle | `2d4a2415-03dc-4416-923a-515a9ccdcbc3.jsonl` | 1079 | a 40-character hex id in `content` text, after `halo` | 40 hex | hash |
| 19 | Circle | `2d4a2415-03dc-4416-923a-515a9ccdcbc3.jsonl` | 1136 | a 40-character hex id in `command` text, after `blob` | 40 hex | hash |
| 20 | Circle | `2d4a2415-03dc-4416-923a-515a9ccdcbc3.jsonl` | 1437 | a 40-character hex id in `content` text, after `blob` | 40 hex | hash |
| 21 | Circle | `2d4a2415-03dc-4416-923a-515a9ccdcbc3.jsonl` | 1499 | a 40-character hex id in `text` text, after `blob` | 40 hex | hash |
| 22 | Circle | `2d4a2415-03dc-4416-923a-515a9ccdcbc3.jsonl` | 3624 | a 40-character hex id in `content` text, after `blob` | 40 hex | hash |
| 23 | Circle | `6a0a0aa1-a6de-4886-81c7-1946cad59806.jsonl` | 2620 | a 40-character hex id in `content` text, after `whitecircle` | 40 hex | hash |
| 24 | Circle | `eb669695-fea9-4019-a46d-33c73758d720.jsonl` | 55 | a 40-character hex id in `content` text, after `blob` | 40 hex | hash |
| 25 | Circle | `eb669695-fea9-4019-a46d-33c73758d720.jsonl` | 113 | a 40-character hex id in `content` text, after `base_ok` | 40 hex | hash |
| 26 | Circle | `fc6c3c30-56d5-49f1-85da-176165b4b050.jsonl` | 428 | a 40-character hex id in `content` text, after `base` | 40 hex | hash |
| 27 | Dockerhub | `21c568c8-8bf0-4760-83ba-4311607e8fec.jsonl` | 63 | a session log's file name in a printed table of earlier hits, after `Circle` | UUID | id |
| 28 | Dockerhub | `21c568c8-8bf0-4760-83ba-4311607e8fec.jsonl` | 63 | a session log's file name in a printed table of earlier hits, after `Dockerhub` | UUID | id |
| 29 | Dockerhub | `21c568c8-8bf0-4760-83ba-4311607e8fec.jsonl` | 63 | a session log's file name in a printed table of earlier hits, after `Dockerhub` | UUID | id |
| 30 | Dockerhub | `21c568c8-8bf0-4760-83ba-4311607e8fec.jsonl` | 63 | a session log's file name in a printed table of earlier hits, after `Dockerhub` | UUID | id |
| 31 | Dockerhub | `21c568c8-8bf0-4760-83ba-4311607e8fec.jsonl` | 74 | a session log's file name in a printed table of earlier hits, after `Circle` | UUID | id |
| 32 | Dockerhub | `21c568c8-8bf0-4760-83ba-4311607e8fec.jsonl` | 74 | a session log's file name in a printed table of earlier hits, after `Circle` | UUID | id |
| 33 | Dockerhub | `21c568c8-8bf0-4760-83ba-4311607e8fec.jsonl` | 74 | a session log's file name in a printed table of earlier hits, after `Dockerhub` | UUID | id |
| 34 | Dockerhub | `21c568c8-8bf0-4760-83ba-4311607e8fec.jsonl` | 74 | a session log's file name in a printed table of earlier hits, after `Dockerhub` | UUID | id |
| 35 | Dockerhub | `21c568c8-8bf0-4760-83ba-4311607e8fec.jsonl` | 74 | a session log's file name in a printed table of earlier hits, after `Dockerhub` | UUID | id |
| 36 | Dockerhub | `2d4a2415-03dc-4416-923a-515a9ccdcbc3.jsonl` | 394 | the record field `uuid` Claude Code writes | UUID | id |
| 37 | Dockerhub | `2d4a2415-03dc-4416-923a-515a9ccdcbc3.jsonl` | 968 | the record field `uuid` Claude Code writes | UUID | id |
| 38 | Dockerhub | `2d4a2415-03dc-4416-923a-515a9ccdcbc3.jsonl` | 4942 | the record field `uuid` Claude Code writes | UUID | id |
| 39 | Dockerhub | `2e0acc79-fbfb-421f-89bf-722a3832de9f.jsonl` | 1766 | the record field `uuid` Claude Code writes | UUID | id |
| 40 | Dockerhub | `3e7c85b9-42d2-45bb-889b-3115c24cc041.jsonl` | 645 | the record field `uuid` Claude Code writes | UUID | id |
| 41 | Dockerhub | `3e7c85b9-42d2-45bb-889b-3115c24cc041.jsonl` | 646 | the record field `parentUuid` Claude Code writes | UUID | id |
| 42 | Dockerhub | `3e7c85b9-42d2-45bb-889b-3115c24cc041.jsonl` | 651 | the record field `uuid` Claude Code writes | UUID | id |
| 43 | Dockerhub | `3e7c85b9-42d2-45bb-889b-3115c24cc041.jsonl` | 653 | the record field `leafUuid` Claude Code writes | UUID | id |
| 44 | Dockerhub | `3e7c85b9-42d2-45bb-889b-3115c24cc041.jsonl` | 1642 | the record field `sessionId` Claude Code writes | UUID | id |
| 45 | Dockerhub | `3e7c85b9-42d2-45bb-889b-3115c24cc041.jsonl` | 1647 | the record field `sessionId` Claude Code writes | UUID | id |
| 46 | Dockerhub | `3e7c85b9-42d2-45bb-889b-3115c24cc041.jsonl` | 1658 | the record field `sessionId` Claude Code writes | UUID | id |
| 47 | Dockerhub | `3e7c85b9-42d2-45bb-889b-3115c24cc041.jsonl` | 1658 | the record field `sessionId` Claude Code writes | UUID | id |
| 48 | Dockerhub | `3e7c85b9-42d2-45bb-889b-3115c24cc041.jsonl` | 1662 | the record field `sessionId` Claude Code writes | UUID | id |
| 49 | Dockerhub | `3e7c85b9-42d2-45bb-889b-3115c24cc041.jsonl` | 1667 | the record field `sessionId` Claude Code writes | UUID | id |
| 50 | Dockerhub | `3e7c85b9-42d2-45bb-889b-3115c24cc041.jsonl` | 1667 | the record field `sessionId` Claude Code writes | UUID | id |
| 51 | Dockerhub | `3e7c85b9-42d2-45bb-889b-3115c24cc041.jsonl` | 1739 | the record field `sessionId` Claude Code writes | UUID | id |
| 52 | Dockerhub | `3e7c85b9-42d2-45bb-889b-3115c24cc041.jsonl` | 1744 | the record field `sessionId` Claude Code writes | UUID | id |
| 53 | Dockerhub | `ab9eda7d-7ca0-4921-a107-cecd9d07874c.jsonl` | 1219 | the record field `uuid` Claude Code writes | UUID | id |
| 54 | Dockerhub | `eb669695-fea9-4019-a46d-33c73758d720.jsonl` | 703 | the record field `uuid` Claude Code writes | UUID | id |
| 55 | Dockerhub | `eb669695-fea9-4019-a46d-33c73758d720.jsonl` | 939 | the record field `uuid` Claude Code writes | UUID | id |
| 56 | Dockerhub | `eb669695-fea9-4019-a46d-33c73758d720.jsonl` | 939 | the record field `uuid` Claude Code writes | UUID | id |
| 57 | Dockerhub | `eb669695-fea9-4019-a46d-33c73758d720.jsonl` | 1083 | the record field `uuid` Claude Code writes | UUID | id |
| 58 | Dockerhub | `eb669695-fea9-4019-a46d-33c73758d720.jsonl` | 1429 | the record field `uuid` Claude Code writes | UUID | id |
| 59 | Dockerhub | `eb669695-fea9-4019-a46d-33c73758d720.jsonl` | 1429 | the record field `uuid` Claude Code writes | UUID | id |
| 60 | Dockerhub | `eb669695-fea9-4019-a46d-33c73758d720.jsonl` | 1429 | the record field `uuid` Claude Code writes | UUID | id |
| 61 | Dockerhub | `eb669695-fea9-4019-a46d-33c73758d720.jsonl` | 1429 | the record field `uuid` Claude Code writes | UUID | id |
| 62 | Dockerhub | `eb669695-fea9-4019-a46d-33c73758d720.jsonl` | 1430 | the record field `parentUuid` Claude Code writes | UUID | id |
| 63 | Dockerhub | `eb669695-fea9-4019-a46d-33c73758d720.jsonl` | 1430 | the record field `parentUuid` Claude Code writes | UUID | id |
| 64 | Dockerhub | `eb669695-fea9-4019-a46d-33c73758d720.jsonl` | 1479 | the record field `uuid` Claude Code writes | UUID | id |
| 65 | Dockerhub | `eb669695-fea9-4019-a46d-33c73758d720.jsonl` | 1479 | the record field `uuid` Claude Code writes | UUID | id |
| 66 | Dockerhub | `eb669695-fea9-4019-a46d-33c73758d720.jsonl` | 1480 | the record field `parentUuid` Claude Code writes | UUID | id |
| 67 | Dockerhub | `eb669695-fea9-4019-a46d-33c73758d720.jsonl` | 1480 | the record field `parentUuid` Claude Code writes | UUID | id |
| 68 | Dockerhub | `eb669695-fea9-4019-a46d-33c73758d720.jsonl` | 1911 | the record field `session_id` Claude Code writes | UUID | id |
| 69 | Dockerhub | `eb669695-fea9-4019-a46d-33c73758d720.jsonl` | 1923 | the record field `sessionId` Claude Code writes | UUID | id |
| 70 | Dockerhub | `eb669695-fea9-4019-a46d-33c73758d720.jsonl` | 1927 | the record field `session_id` Claude Code writes | UUID | id |
| 71 | Dockerhub | `eb669695-fea9-4019-a46d-33c73758d720.jsonl` | 1934 | the record field `session_id` Claude Code writes | UUID | id |
| 72 | Dockerhub | `eb669695-fea9-4019-a46d-33c73758d720.jsonl` | 2277 | the record field `uuid` Claude Code writes | UUID | id |
| 73 | Miro | `6a0a0aa1-a6de-4886-81c7-1946cad59806.jsonl` | 683 | the `signature` of a thinking block, an opaque blob the API returns | 27 chars, base64 or id | signature blob |
| 74 | Miro | `6a0a0aa1-a6de-4886-81c7-1946cad59806.jsonl` | 692 | the `signature` of a thinking block, an opaque blob the API returns | 27 chars, base64 or id | signature blob |
| 75 | NexmoApiKey | `21c568c8-8bf0-4760-83ba-4311607e8fec.jsonl` | 63 | a session log's file name in a printed table of earlier hits, after `Box` | 8 hex | id |
| 76 | NexmoApiKey | `21c568c8-8bf0-4760-83ba-4311607e8fec.jsonl` | 74 | a session log's file name in a printed table of earlier hits, after `Box` | 8 hex | id |
| 77 | NexmoApiKey | `6a0a0aa1-a6de-4886-81c7-1946cad59806.jsonl` | 1573 | the record field `id` Claude Code writes | 8 hex | id |
| 78 | NexmoApiKey | `6a0a0aa1-a6de-4886-81c7-1946cad59806.jsonl` | 1580 | the record field `requestRef` Claude Code writes | 8 hex | id |
| 79 | NpmToken | `21c568c8-8bf0-4760-83ba-4311607e8fec.jsonl` | 63 | a session log's file name in a printed table of earlier hits, after `NpmToken` | UUID | id |
| 80 | NpmToken | `21c568c8-8bf0-4760-83ba-4311607e8fec.jsonl` | 63 | a session log's file name in a printed table of earlier hits, after `NpmToken` | UUID | id |
| 81 | NpmToken | `21c568c8-8bf0-4760-83ba-4311607e8fec.jsonl` | 63 | a session log's file name in a printed table of earlier hits, after `NpmToken` | UUID | id |
| 82 | NpmToken | `21c568c8-8bf0-4760-83ba-4311607e8fec.jsonl` | 63 | a session log's file name in a printed table of earlier hits, after `NpmToken` | UUID | id |
| 83 | NpmToken | `21c568c8-8bf0-4760-83ba-4311607e8fec.jsonl` | 63 | a session log's file name in a printed table of earlier hits, after `Box` | UUID | id |
| 84 | NpmToken | `21c568c8-8bf0-4760-83ba-4311607e8fec.jsonl` | 63 | a session log's file name in a printed table of earlier hits, after `Box` | UUID | id |
| 85 | NpmToken | `21c568c8-8bf0-4760-83ba-4311607e8fec.jsonl` | 63 | a session log's file name in a printed table of earlier hits, after `Circle` | UUID | id |
| 86 | NpmToken | `21c568c8-8bf0-4760-83ba-4311607e8fec.jsonl` | 63 | a session log's file name in a printed table of earlier hits, after `Dockerhub` | UUID | id |
| 87 | NpmToken | `21c568c8-8bf0-4760-83ba-4311607e8fec.jsonl` | 63 | a session log's file name in a printed table of earlier hits, after `Dockerhub` | UUID | id |
| 88 | NpmToken | `21c568c8-8bf0-4760-83ba-4311607e8fec.jsonl` | 63 | a session log's file name in a printed table of earlier hits, after `NpmToken` | UUID | id |
| 89 | NpmToken | `21c568c8-8bf0-4760-83ba-4311607e8fec.jsonl` | 63 | a session log's file name in a printed table of earlier hits, after `NpmToken` | UUID | id |
| 90 | NpmToken | `21c568c8-8bf0-4760-83ba-4311607e8fec.jsonl` | 74 | a session log's file name in a printed table of earlier hits, after `Box` | UUID | id |
| 91 | NpmToken | `21c568c8-8bf0-4760-83ba-4311607e8fec.jsonl` | 74 | a session log's file name in a printed table of earlier hits, after `Circle` | UUID | id |
| 92 | NpmToken | `21c568c8-8bf0-4760-83ba-4311607e8fec.jsonl` | 74 | a session log's file name in a printed table of earlier hits, after `Dockerhub` | UUID | id |
| 93 | NpmToken | `21c568c8-8bf0-4760-83ba-4311607e8fec.jsonl` | 74 | a session log's file name in a printed table of earlier hits, after `NpmToken` | UUID | id |
| 94 | NpmToken | `21c568c8-8bf0-4760-83ba-4311607e8fec.jsonl` | 74 | a session log's file name in a printed table of earlier hits, after `Dockerhub` | UUID | id |
| 95 | NpmToken | `21c568c8-8bf0-4760-83ba-4311607e8fec.jsonl` | 74 | a session log's file name in a printed table of earlier hits, after `NpmToken` | UUID | id |
| 96 | NpmToken | `21c568c8-8bf0-4760-83ba-4311607e8fec.jsonl` | 74 | a session log's file name in a printed table of earlier hits, after `NpmToken` | UUID | id |
| 97 | NpmToken | `21c568c8-8bf0-4760-83ba-4311607e8fec.jsonl` | 74 | a session log's file name in a printed table of earlier hits, after `NpmToken` | UUID | id |
| 98 | NpmToken | `21c568c8-8bf0-4760-83ba-4311607e8fec.jsonl` | 74 | a session log's file name in a printed table of earlier hits, after `NpmToken` | UUID | id |
| 99 | NpmToken | `21c568c8-8bf0-4760-83ba-4311607e8fec.jsonl` | 74 | a session log's file name in a printed table of earlier hits, after `Box` | UUID | id |
| 100 | NpmToken | `21c568c8-8bf0-4760-83ba-4311607e8fec.jsonl` | 74 | a session log's file name in a printed table of earlier hits, after `NpmToken` | UUID | id |
| 101 | NpmToken | `2847fc0e-dfde-4a01-993a-a5c57df267ea.jsonl` | 1920 | the record field `id` Claude Code writes | UUID | id |
| 102 | NpmToken | `2847fc0e-dfde-4a01-993a-a5c57df267ea.jsonl` | 1924 | the record field `uuid` Claude Code writes | UUID | id |
| 103 | NpmToken | `2847fc0e-dfde-4a01-993a-a5c57df267ea.jsonl` | 1925 | the record field `id` Claude Code writes | UUID | id |
| 104 | NpmToken | `2847fc0e-dfde-4a01-993a-a5c57df267ea.jsonl` | 1929 | the record field `requestRef` Claude Code writes | UUID | id |
| 105 | NpmToken | `2847fc0e-dfde-4a01-993a-a5c57df267ea.jsonl` | 1940 | the record field `parentUuid` Claude Code writes | UUID | id |
| 106 | NpmToken | `2847fc0e-dfde-4a01-993a-a5c57df267ea.jsonl` | 2729 | the record field `uuid` Claude Code writes | UUID | id |
| 107 | NpmToken | `2d4a2415-03dc-4416-923a-515a9ccdcbc3.jsonl` | 1003 | the record field `requestRef` Claude Code writes | UUID | id |
| 108 | NpmToken | `2d4a2415-03dc-4416-923a-515a9ccdcbc3.jsonl` | 1626 | the record field `requestRef` Claude Code writes | UUID | id |
| 109 | NpmToken | `2d4a2415-03dc-4416-923a-515a9ccdcbc3.jsonl` | 4714 | the record field `uuid` Claude Code writes | UUID | id |
| 110 | NpmToken | `2e0acc79-fbfb-421f-89bf-722a3832de9f.jsonl` | 165 | the record field `parentUuid` Claude Code writes | UUID | id |
| 111 | NpmToken | `2e0acc79-fbfb-421f-89bf-722a3832de9f.jsonl` | 388 | the record field `uuid` Claude Code writes | UUID | id |
| 112 | NpmToken | `3e7c85b9-42d2-45bb-889b-3115c24cc041.jsonl` | 2204 | the record field `uuid` Claude Code writes | UUID | id |
| 113 | NpmToken | `3e7c85b9-42d2-45bb-889b-3115c24cc041.jsonl` | 2207 | the record field `parentUuid` Claude Code writes | UUID | id |
| 114 | NpmToken | `3e7c85b9-42d2-45bb-889b-3115c24cc041.jsonl` | 2730 | the record field `uuid` Claude Code writes | UUID | id |
| 115 | NpmToken | `3e7c85b9-42d2-45bb-889b-3115c24cc041.jsonl` | 2733 | the record field `parentUuid` Claude Code writes | UUID | id |
| 116 | NpmToken | `41606728-9a58-48bf-8d6c-be586180c84f.jsonl` | 1375 | the record field `requestRef` Claude Code writes | UUID | id |
| 117 | NpmToken | `786aaf3c-15f4-48c4-87ab-4ed0919ac13c.jsonl` | 48 | the record field `id` Claude Code writes | UUID | id |
| 118 | NpmToken | `7d5088ce-d9c2-4222-976f-ee09585ea7f8.jsonl` | 4925 | the record field `requestRef` Claude Code writes | UUID | id |
| 119 | NpmToken | `7d5088ce-d9c2-4222-976f-ee09585ea7f8.jsonl` | 4926 | the record field `uuid` Claude Code writes | UUID | id |
| 120 | NpmToken | `86e7282e-09dd-43d0-a4fb-638c33099ed0.jsonl` | 91 | the record field `uuid` Claude Code writes | UUID | id |
| 121 | NpmToken | `ca92cac2-eb78-411e-997f-1183d4eb9c4a.jsonl` | 141 | the record field `uuid` Claude Code writes | UUID | id |
| 122 | NpmToken | `ca92cac2-eb78-411e-997f-1183d4eb9c4a.jsonl` | 145 | the record field `parentUuid` Claude Code writes | UUID | id |
| 123 | NpmToken | `d644b512-6b2e-4ffe-a665-f5146b1ae1b9.jsonl` | 1386 | UUID in `content` text, after `sessionId` | UUID | id |
| 124 | NpmToken | `d644b512-6b2e-4ffe-a665-f5146b1ae1b9.jsonl` | 1386 | UUID in `content` text, after `sessionId` | UUID | id |
| 125 | NpmToken | `d644b512-6b2e-4ffe-a665-f5146b1ae1b9.jsonl` | 1386 | UUID in `content` text, after `sessionId` | UUID | id |
| 126 | NpmToken | `d644b512-6b2e-4ffe-a665-f5146b1ae1b9.jsonl` | 1386 | UUID in `content` text, after `sessionId` | UUID | id |
| 127 | NpmToken | `d644b512-6b2e-4ffe-a665-f5146b1ae1b9.jsonl` | 1739 | UUID in `content` text, after `sessionId` | UUID | id |
| 128 | NpmToken | `d644b512-6b2e-4ffe-a665-f5146b1ae1b9.jsonl` | 1739 | UUID in `content` text, after `sessionId` | UUID | id |
| 129 | NpmToken | `d644b512-6b2e-4ffe-a665-f5146b1ae1b9.jsonl` | 1739 | UUID in `content` text, after `sessionId` | UUID | id |
| 130 | NpmToken | `d644b512-6b2e-4ffe-a665-f5146b1ae1b9.jsonl` | 1739 | UUID in `content` text, after `sessionId` | UUID | id |
| 131 | NpmToken | `fc0fdcea-8218-437b-b0b3-0bd0193eebe4.jsonl` | 1685 | the record field `uuid` Claude Code writes | UUID | id |
| 132 | Shortcut | `21c568c8-8bf0-4760-83ba-4311607e8fec.jsonl` | 63 | a session log's file name in a printed table of earlier hits, after `NpmToken` | UUID | id |
| 133 | Shortcut | `21c568c8-8bf0-4760-83ba-4311607e8fec.jsonl` | 63 | a session log's file name in a printed table of earlier hits, after `NpmToken` | UUID | id |
| 134 | Shortcut | `21c568c8-8bf0-4760-83ba-4311607e8fec.jsonl` | 63 | a session log's file name in a printed table of earlier hits, after `Dockerhub` | UUID | id |
| 135 | Shortcut | `21c568c8-8bf0-4760-83ba-4311607e8fec.jsonl` | 74 | a session log's file name in a printed table of earlier hits, after `NpmToken` | UUID | id |
| 136 | Shortcut | `21c568c8-8bf0-4760-83ba-4311607e8fec.jsonl` | 74 | a session log's file name in a printed table of earlier hits, after `NpmToken` | UUID | id |
| 137 | Shortcut | `786aaf3c-15f4-48c4-87ab-4ed0919ac13c.jsonl` | 614 | UUID in `lines` text, after `false` | UUID | id |
| 138 | Shortcut | `786aaf3c-15f4-48c4-87ab-4ed0919ac13c.jsonl` | 708 | UUID in `commands` text, after `policies` | UUID | id |
| 139 | Shortcut | `786aaf3c-15f4-48c4-87ab-4ed0919ac13c.jsonl` | 738 | UUID in `lines` text, after `false` | UUID | id |
| 140 | Shortcut | `786aaf3c-15f4-48c4-87ab-4ed0919ac13c.jsonl` | 1145 | the record field `uuid` Claude Code writes | UUID | id |
| 141 | Shortcut | `7d5088ce-d9c2-4222-976f-ee09585ea7f8.jsonl` | 1411 | the record field `uuid` Claude Code writes | UUID | id |
| 142 | Shortcut | `ab9eda7d-7ca0-4921-a107-cecd9d07874c.jsonl` | 377 | the record field `uuid` Claude Code writes | UUID | id |
| 143 | TLy | `6a0a0aa1-a6de-4886-81c7-1946cad59806.jsonl` | 757 | the `signature` of a thinking block, an opaque blob the API returns | 60 chars, base64 or id | signature blob |
| 144 | TLy | `d3e2a18e-04a6-4ef9-a065-51833044f8b5.jsonl` | 2432 | the `signature` of a thinking block, an opaque blob the API returns | 60 chars, base64 or id | signature blob |
| 145 | TLy | `d3e2a18e-04a6-4ef9-a065-51833044f8b5.jsonl` | 2445 | the `signature` of a thinking block, an opaque blob the API returns | 60 chars, base64 or id | signature blob |
| 146 | TLy | `d3e2a18e-04a6-4ef9-a065-51833044f8b5.jsonl` | 2758 | the `signature` of a thinking block, an opaque blob the API returns | 60 chars, base64 or id | signature blob |
| 147 | TLy | `d3e2a18e-04a6-4ef9-a065-51833044f8b5.jsonl` | 3114 | the `signature` of a thinking block, an opaque blob the API returns | 60 chars, base64 or id | signature blob |
